"""Canonical, auditable state for manual and strategy-driven compositions.

The book separates a strategy's close-time decision from its next-trading-day
execution.  It persists complete position, cash, transaction, and NAV state so
every downstream consumer reads the same financial record.
"""
from __future__ import annotations

import copy
import json
import math
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Protocol
from zoneinfo import ZoneInfo


DEFAULT_INITIAL_CAPITAL = 1_000_000
LOT_SIZE = 100
DEFAULT_BENCHMARK = "sh000905"


class PortfolioError(ValueError):
    """Raised when a composition cannot be created, priced, or settled safely."""


class MarketPrices(Protocol):
    """Supplies the quotes and trading calendar required by a composition book."""

    def quote(self, trading_date: str, symbol: str) -> dict | None:
        """Return a normalized quote with optional ``open`` and ``close`` prices."""

    def next_trading_day(self, trading_date: str) -> str:
        """Return the first trading date strictly after ``trading_date``."""


class PortfolioBook:
    """Persist manual holdings and strategy simulations under one data directory."""

    def __init__(self, *, data_root: Path, market: MarketPrices):
        """Create a book that writes beneath ``data_root`` using ``market`` prices."""
        self._data_root = Path(data_root)
        self._market = market

    def create_manual(
        self,
        *,
        composition_id: str,
        name: str,
        positions: list[dict],
        cost_date: str,
    ) -> dict:
        """Create an idempotent manual holding composition priced at the close date."""
        self._validate_composition_id(composition_id)
        path = self._path(composition_id)
        if path.exists():
            return self.read(composition_id)
        if not positions:
            raise PortfolioError("manual composition requires at least one position")

        normalized = []
        seen_symbols: set[str] = set()
        for requested in positions:
            symbol = self._required_symbol(requested)
            if symbol in seen_symbols:
                raise PortfolioError(f"manual composition has duplicate symbol {symbol}")
            seen_symbols.add(symbol)
            quantity = requested.get("quantity")
            if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 0:
                raise PortfolioError(f"manual position {symbol} has invalid quantity")
            quote = self._required_quote(cost_date, symbol, "closing")
            cost_price = self._required_price(quote, "close", cost_date, symbol, "closing")
            item = self._position(
                symbol=symbol,
                name=str(requested.get("name") or quote.get("name") or symbol),
                quantity=quantity,
                price=cost_price,
                entry_date=cost_date,
            )
            normalized.append(item)

        initial_capital = self._money(sum(item["cost_total"] for item in normalized))
        if initial_capital <= 0:
            raise PortfolioError("manual composition requires a positive cost basis")
        for item in normalized:
            item["weight"] = round(item["cost_total"] / initial_capital, 6)
        state = {
            "schema_version": "1.0",
            "status": "active",
            "definition": {
                "id": composition_id,
                "name": name,
                "kind": "holding",
                "initial_capital": initial_capital,
                "pricing": "manual-close",
            },
            "pending_order": None,
            "positions": normalized,
            "cash": 0.0,
            "transactions": [
                self._transaction(cost_date, "buy", item, item["cost_price"], "manual-initialization")
                for item in normalized
                if item["quantity"]
            ],
            "nav_history": [{"date": cost_date, "nav": 1.0}],
        }
        self._write(composition_id, state)
        return state

    def queue_strategy(
        self,
        *,
        strategy_id: str,
        strategy_name: str | None = None,
        signal_date: str,
        candidates: list[dict],
        capital: float = DEFAULT_INITIAL_CAPITAL,
    ) -> dict:
        """Queue a strategy's close-time selection for the next trading day's open."""
        if not isinstance(strategy_id, str) or not strategy_id:
            raise PortfolioError("strategy_id is required")
        if not isinstance(capital, (int, float)) or isinstance(capital, bool) or capital <= 0:
            raise PortfolioError("capital must be positive")
        composition_name = strategy_name if isinstance(strategy_name, str) and strategy_name else strategy_id
        composition_id = f"strategy:{strategy_id}"
        self._validate_composition_id(composition_id)
        normalized = self._normalize_candidates(candidates)
        execution_date = self._market.next_trading_day(signal_date)
        order = {
            "strategy_id": strategy_id,
            "signal_date": signal_date,
            "execution_date": execution_date,
            "capital": self._money(float(capital)),
            "candidates": normalized,
        }
        path = self._path(composition_id)
        if path.exists():
            state = self.read(composition_id)
            state = self._supersede_stale_pending(state, order)
            if state.get("definition", {}).get("kind") != "simulation":
                raise PortfolioError(f"composition {composition_id} is not a simulation")
            state["pending_order"] = order
            self._write(composition_id, state)
            return state

        state = {
            "schema_version": "1.0",
            "status": "pending",
            "definition": {
                "id": composition_id,
                "name": composition_name,
                "kind": "simulation",
                "strategy_id": strategy_id,
                "initial_capital": self._money(float(capital)),
                "pricing": "next-open",
            },
            "pending_order": order,
            "positions": [],
            "cash": self._money(float(capital)),
            "transactions": [],
            "nav_history": [],
        }
        self._write(composition_id, state)
        return state

    def settle(self, trading_date: str) -> list[dict]:
        """Fill every due queued order at that day's open after validating the batch."""
        changes: list[tuple[str, dict]] = []
        for composition_id, state in self._all():
            pending = state.get("pending_order")
            if not pending or pending.get("execution_date") != trading_date:
                continue
            changes.append((composition_id, self._settled_state(state, trading_date)))
        self._write_many(changes)
        return [state for _, state in changes]

    def mark_to_market(self, trading_date: str) -> list[dict]:
        """Record one close-valued NAV point per active composition and trading day.

        当日指数收盘源滞后时新点会缺 benchmark_nav；数据在后续交易日到位后，
        由 _marked_state 的回填步骤自动补齐历史缺口（只补缺失字段，绝不改已有值）。
        """
        changes: list[tuple[str, dict]] = []
        for composition_id, state in self._all():
            if state.get("status") != "active":
                continue
            history = state.get("nav_history", [])
            if history and history[-1].get("date", "") >= trading_date:
                continue
            changes.append((composition_id, self._marked_state(state, trading_date)))
        self._write_many(changes)
        return [state for _, state in changes]

    def _supersede_stale_pending(self, state: dict, order: dict) -> dict:
        """Archive a pending order whose execution window has already passed.

        ``settle`` only fills orders whose ``execution_date`` equals the settling
        day, so a pending order left over from a failed/missed settlement can
        never be matched again — and would block every future queue attempt
        (the "zombie order").  When the new order's ``signal_date`` is at or
        after the stale order's ``execution_date``, archive the stale order to
        ``cancelled_orders`` (audit trail, positions untouched) and let the new
        order proceed: the strategy skips that one rebalance and re-enters on
        the next signal.  A genuinely competing live order still raises.
        """
        pending = state.get("pending_order")
        if not pending or pending == order:
            return state
        pending_execution = str(pending.get("execution_date", ""))
        signal_date = str(order.get("signal_date", ""))
        if pending_execution and signal_date and pending_execution > signal_date:
            raise PortfolioError(
                f"composition {state['definition']['id']} already has a pending order for "
                f"{pending_execution}"
            )
        result = copy.deepcopy(state)
        result["pending_order"] = None
        result.setdefault("cancelled_orders", []).append(
            {
                "cancelled_at": datetime.now(ZoneInfo("Asia/Shanghai")).strftime(
                    "%Y-%m-%dT%H:%M:%S+08:00"
                ),
                "reason": (
                    f"stale pending order (execution_date {pending_execution} at or before new "
                    f"signal_date {signal_date}) superseded by a new signal queue: it could "
                    "never be settled and would permanently block rebalancing"
                ),
                "order": pending,
            }
        )
        return result

    def cancel_pending(self, composition_id: str, reason: str = "") -> dict:
        """Cancel a stuck pending order without touching existing positions.

        供清理历史遗留的僵尸订单（execution_date 已远去、永远不会被 settle 命中）；
        取消记录写入 state.cancelled_orders 留痕，持仓与净值不动。
        """
        state = self.read(composition_id)
        pending = state.get("pending_order")
        if not pending:
            raise PortfolioError(f"composition {composition_id} has no pending order")
        result = copy.deepcopy(state)
        result["pending_order"] = None
        result.setdefault("cancelled_orders", []).append(
            {
                "cancelled_at": datetime.now(ZoneInfo("Asia/Shanghai")).strftime(
                    "%Y-%m-%dT%H:%M:%S+08:00"
                ),
                "reason": reason,
                "order": pending,
            }
        )
        self._write(composition_id, result)
        return result

    def read(self, composition_id: str) -> dict:
        """Read a persisted composition by its stable identifier."""
        self._validate_composition_id(composition_id)
        path = self._path(composition_id)
        if not path.exists():
            raise PortfolioError(f"composition {composition_id} does not exist")
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise PortfolioError(f"composition {composition_id} contains invalid JSON") from error

    def close(self, composition_id: str, reason: str = "") -> dict:
        """Close a composition: freeze it against settle/mark-to-market, keep history."""
        state = self.read(composition_id)
        if state.get("status") == "closed":
            return state
        if state.get("pending_order"):
            raise PortfolioError(
                f"composition {composition_id} has a pending order; settle it before closing"
            )
        result = copy.deepcopy(state)
        result["status"] = "closed"
        result["closed_at"] = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%dT%H:%M:%S+08:00")
        if reason:
            result["close_reason"] = reason
        self._write(composition_id, result)
        return result

    def remove(self, composition_id: str) -> dict:
        """Delete a composition, archiving its final state under portfolio/backups/."""
        state = self.read(composition_id)
        if state.get("pending_order"):
            raise PortfolioError(
                f"composition {composition_id} has a pending order; settle or close it before removal"
            )
        backup_dir = self._data_root / "portfolio" / "backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y%m%d-%H%M%S")
        backup = backup_dir / f"{stamp}-removed-{composition_id}.json"
        backup.write_text(self._serialized(state), encoding="utf-8")
        self._path(composition_id).unlink()
        return {
            "composition_id": composition_id,
            "status": "removed",
            "archived_to": str(backup.relative_to(self._data_root)),
        }

    def _settled_state(self, state: dict, trading_date: str) -> dict:
        """Return a fully priced state for an order due on ``trading_date``."""
        pending = state["pending_order"]
        candidates = pending.get("candidates", [])
        if not candidates:
            raise PortfolioError("pending strategy order has no candidates")
        priced_candidates = [
            (candidate, self._opening_quote(trading_date, candidate["symbol"]))
            for candidate in candidates
        ]
        previous_positions = state.get("positions", [])
        previous_values = [
            (
                position,
                self._required_price(
                    self._required_quote(trading_date, position["symbol"], "opening"),
                    "open",
                    trading_date,
                    position["symbol"],
                    "opening",
                ),
            )
            for position in previous_positions
            if position.get("quantity", 0)
        ]
        available_cash = float(state.get("cash", 0.0))
        execution_capital = available_cash + sum(
            float(position["quantity"]) * price for position, price in previous_values
        )
        if not previous_positions:
            execution_capital = float(pending["capital"])
        allocation = execution_capital / len(priced_candidates)
        positions = []
        for candidate, quote in priced_candidates:
            open_price = self._required_price(
                quote, "open", trading_date, candidate["symbol"], "opening"
            )
            quantity = math.floor(allocation / open_price / LOT_SIZE) * LOT_SIZE
            positions.append(
                self._position(
                    symbol=candidate["symbol"],
                    name=str(candidate.get("name") or quote.get("name") or candidate["symbol"]),
                    quantity=quantity,
                    price=open_price,
                    entry_date=trading_date,
                    signal_score=candidate.get("signal_score"),
                    weight=round(1 / len(priced_candidates), 6),
                )
            )
        spent = sum(position["cost_total"] for position in positions)
        result = copy.deepcopy(state)
        transactions = result.setdefault("transactions", [])
        transactions.extend(
            self._transaction(trading_date, "sell", position, price, "rebalance")
            for position, price in previous_values
        )
        transactions.extend(
            self._transaction(trading_date, "buy", position, position["cost_price"], "signal")
            for position in positions
            if position["quantity"]
        )
        result["status"] = "active"
        result["pending_order"] = None
        result["positions"] = positions
        result["cash"] = self._money(execution_capital - spent)
        return result

    def _marked_state(self, state: dict, trading_date: str) -> dict:
        """Return a close-valued state and append one daily open/close NAV entry.

        The entry records ``nav`` (close-valued, the ledger's canonical field
        read by cards/line charts) plus an explicit ``close`` (same value, the
        candlestick contract) and — when the day's snapshot provides opening
        prices — ``open``, so every composition accumulates its own daily
        open/close series.  No intraday high/low is recorded: daily bars cannot
        recover it exactly, and the candlestick renderer draws open→close bodies
        only.  ``open`` is exact: holdings × snapshot open + cash, and on
        settlement days the executed lots were bought at that same open, so it
        equals the pre-settle open value.  ``open`` is omitted (never
        fabricated) when any holding lacks the price.
        """
        result = copy.deepcopy(state)
        market_value = 0.0
        open_value = 0.0
        open_complete = True
        any_valued_position = False
        positions = []
        for original in result.get("positions", []):
            position = dict(original)
            quantity = int(position.get("quantity", 0))
            if quantity:
                quote = self._required_quote(trading_date, position["symbol"], "closing")
                price = self._required_price(
                    quote, "close", trading_date, position["symbol"], "closing"
                )
                value = self._money(quantity * price)
                cost_total = float(position["cost_total"])
                profit = self._money(value - cost_total)
                position.update(
                    {
                        "current_price": price,
                        "market_value": value,
                        "profit": profit,
                        "pnl_pct": self._percent(profit, cost_total),
                    }
                )
                market_value += value
                any_valued_position = True
                opening = quote.get("open")
                if (
                    isinstance(opening, (int, float))
                    and not isinstance(opening, bool)
                    and opening > 0
                ):
                    open_value += quantity * float(opening)
                else:
                    open_complete = False
            positions.append(position)
        initial_capital = float(result["definition"]["initial_capital"])
        if initial_capital <= 0:
            raise PortfolioError("composition has no positive initial capital")
        cash = float(result.get("cash", 0.0))
        nav = round((cash + market_value) / initial_capital, 6)
        result["positions"] = positions
        point: dict = {"date": trading_date, "nav": nav, "close": nav}
        if any_valued_position and open_complete:
            point["open"] = round((cash + open_value) / initial_capital, 6)
        history = result.setdefault("nav_history", [])
        self._backfill_benchmark(history)
        benchmark_nav = self._benchmark_nav(history, trading_date)
        if benchmark_nav is not None:
            point["benchmark_nav"] = benchmark_nav
        history.append(point)
        return result

    def _backfill_benchmark(self, history: list[dict]) -> bool:
        """自愈回填：指数收盘数据迟到时，为缺 benchmark_nav 的历史点补值。

        只补缺失字段，绝不改已有值；基准口径与 _benchmark_nav 一致
        （以首日收盘重定基）。返回是否发生了修改。
        """
        closes = self._benchmark_closes()
        if not closes:
            return False
        base = closes.get(str(history[0].get("date", ""))) if history else None
        if not base or base <= 0:
            return False
        changed = False
        for point in history:
            if point.get("benchmark_nav") is not None:
                continue
            current = closes.get(str(point.get("date", "")))
            if not current or current <= 0:
                continue
            point["benchmark_nav"] = round(current / base, 6)
            changed = True
        return changed

    def _benchmark_nav(self, history: list[dict], trading_date: str) -> float | None:
        """Benchmark NAV rebased to 1.0 at the composition's first NAV point.

        Reads sh000905 closes from the A3 index daily asset; returns None (field
        omitted, never fabricated) when the asset or the required dates are absent.
        """
        closes = self._benchmark_closes()
        if not closes:
            return None
        base_date = str(history[0].get("date", "")) if history else trading_date
        base = closes.get(base_date)
        current = closes.get(trading_date)
        if not base or not current or base <= 0:
            return None
        return round(current / base, 6)

    def _benchmark_closes(self) -> dict[str, float] | None:
        """sh000905 close series keyed by date, from data/market/index_daily.parquet."""
        cached = getattr(self, "_benchmark_closes_cache", None)
        if cached is not None:
            return cached or None
        asset = self._data_root / "market" / "index_daily.parquet"
        try:
            import pandas as pd

            frame = pd.read_parquet(asset, columns=["code", "date", "close"])
            rows = frame[frame["code"] == DEFAULT_BENCHMARK]
            closes = {str(d): float(c) for d, c in zip(rows["date"], rows["close"]) if c}
        except Exception:
            closes = {}
        self._benchmark_closes_cache = closes  # 空表也缓存，避免每个组合重复读盘
        return closes or None

    def _all(self) -> list[tuple[str, dict]]:
        """Read every composition in deterministic order."""
        directory = self._directory()
        if not directory.exists():
            return []
        return [
            (path.stem, json.loads(path.read_text(encoding="utf-8")))
            for path in sorted(directory.glob("*.json"))
        ]

    def _normalize_candidates(self, candidates: list[dict]) -> list[dict]:
        """Retain strategy selection order and reject ambiguous duplicate symbols."""
        if not candidates:
            raise PortfolioError("strategy order requires at least one candidate")
        normalized = []
        seen_symbols: set[str] = set()
        for candidate in candidates:
            symbol = self._required_symbol(candidate)
            if symbol in seen_symbols:
                raise PortfolioError(f"strategy order has duplicate symbol {symbol}")
            seen_symbols.add(symbol)
            item = {"symbol": symbol, "name": str(candidate.get("name") or symbol)}
            score = candidate.get("factor_score", candidate.get("score", candidate.get("weight")))
            if score is not None:
                if not isinstance(score, (int, float)) or isinstance(score, bool):
                    raise PortfolioError(f"strategy candidate {symbol} has invalid score")
                item["signal_score"] = float(score)
            normalized.append(item)
        return normalized

    @staticmethod
    def _required_symbol(row: dict) -> str:
        """Read a non-empty normalized ticker symbol from a position-like dictionary."""
        symbol = row.get("symbol")
        if not isinstance(symbol, str) or not symbol:
            raise PortfolioError("position symbol is required")
        return symbol

    def _opening_quote(self, trading_date: str, symbol: str) -> dict:
        """Read and validate a candidate's execution-day opening quote."""
        quote = self._required_quote(trading_date, symbol, "opening")
        self._required_price(quote, "open", trading_date, symbol, "opening")
        return quote

    def _required_quote(self, trading_date: str, symbol: str, price_kind: str) -> dict:
        """Return a market quote or identify the missing date and ticker."""
        quote = self._market.quote(trading_date, symbol)
        if not isinstance(quote, dict):
            raise PortfolioError(f"missing {price_kind} quote for {symbol} on {trading_date}")
        return quote

    @staticmethod
    def _required_price(quote: dict, field: str, trading_date: str, symbol: str, price_kind: str) -> float:
        """Return a positive quote field with a price-specific error message."""
        value = quote.get(field)
        if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
            raise PortfolioError(f"missing {price_kind} price for {symbol} on {trading_date}")
        return round(float(value), 4)

    @staticmethod
    def _position(
        *,
        symbol: str,
        name: str,
        quantity: int,
        price: float,
        entry_date: str,
        signal_score: float | None = None,
        weight: float | None = None,
    ) -> dict:
        """Build the normalized position fields shared by manual and simulated books."""
        cost_total = PortfolioBook._money(quantity * price)
        result = {
            "symbol": symbol,
            "name": name,
            "quantity": quantity,
            "entry_date": entry_date,
            "cost_price": price,
            "cost_total": cost_total,
            "current_price": price,
            "market_value": cost_total,
            "profit": 0.0,
            "pnl_pct": 0.0,
        }
        if weight is not None:
            result["weight"] = weight
        if signal_score is not None:
            result["signal_score"] = signal_score
        return result

    @staticmethod
    def _transaction(date: str, side: str, position: dict, price: float, reason: str) -> dict:
        """Build an auditable cash-changing transaction from a position and price."""
        quantity = int(position["quantity"])
        return {
            "date": date,
            "side": side,
            "symbol": position["symbol"],
            "name": position["name"],
            "quantity": quantity,
            "price": price,
            "amount": PortfolioBook._money(quantity * price),
            "reason": reason,
        }

    @staticmethod
    def _money(value: float) -> float:
        """Round persisted currency values to RMB cents."""
        return round(float(value), 2)

    @staticmethod
    def _percent(numerator: float, denominator: float) -> float:
        """Return a displayable percent without dividing a zero-cost position."""
        return round(numerator / denominator * 100, 4) if denominator else 0.0

    def _directory(self) -> Path:
        """Return the canonical on-disk composition directory."""
        return self._data_root / "portfolio" / "compositions"

    def _path(self, composition_id: str) -> Path:
        """Return the composition file path after keeping its identifier filesystem-safe."""
        return self._directory() / f"{composition_id}.json"

    @staticmethod
    def _validate_composition_id(composition_id: str) -> None:
        """Reject identifiers that could escape the canonical composition directory."""
        if (
            not isinstance(composition_id, str)
            or not composition_id
            or any(char not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789:-_" for char in composition_id)
        ):
            raise PortfolioError("composition_id contains unsupported characters")

    def _write_many(self, changes: list[tuple[str, dict]]) -> None:
        """Validate every computed state before replacing any composition file."""
        for _, state in changes:
            self._serialized(state)
        for composition_id, state in changes:
            self._write(composition_id, state)

    def _write(self, composition_id: str, state: dict) -> None:
        """Atomically persist a single validated composition state."""
        text = self._serialized(state)
        directory = self._directory()
        directory.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(dir=directory, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(text)
            os.replace(temporary, self._path(composition_id))
        except Exception:
            if os.path.exists(temporary):
                os.unlink(temporary)
            raise

    @staticmethod
    def _serialized(state: dict) -> str:
        """Serialize a state before replacement, rejecting NaN and non-JSON values."""
        try:
            return json.dumps(state, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
        except (TypeError, ValueError) as error:
            raise PortfolioError("composition state is not valid JSON") from error
