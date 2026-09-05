"""Controlled composition creation adapters for the trading-tools CLI."""
from __future__ import annotations

import json
from pathlib import Path

from pipeline.portfolio_book import PortfolioBook, PortfolioError
from pipeline.portfolio_market import SnapshotMarket

from . import _util
from ._util import DataError, ParamError
from .normalize import normalize

LAB_ROOT = Path(__file__).resolve().parent.parent / "lab"


def _link_strategy_to_idea(strategy_id: str, composition_id: str) -> dict | None:
    """策略侧绑定（iter2 需求六）：组合创建后反向更新 idea.linked_strategies。

    strategy.json 是唯一事实来源（idea_id/signal_id），linked_strategies 仅为
    看板/检索展示维护。返回更新的 idea 摘要；找不到 strategy/idea 时静默 None。
    """
    st_dir = LAB_ROOT / "strategies" / strategy_id
    st = None
    if st_dir.is_dir():
        vdir = st_dir / "versions"
        versions = sorted(d.name for d in vdir.iterdir() if d.is_dir()) if vdir.is_dir() else []
        p = vdir / versions[-1] / "strategy.json" if versions else st_dir / "v001" / "strategy.json"
        if p.exists():
            try:
                st = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                st = None
    if not st:
        return None
    idea_id = st.get("idea_id")
    if not idea_id:
        return None
    idea_path = LAB_ROOT / "ideas" / f"{idea_id}.json"
    if not idea_path.exists():
        return None
    try:
        idea = json.loads(idea_path.read_text(encoding="utf-8"))
    except Exception:
        return None
    linked = idea.setdefault("linked_strategies", [])
    entry = {"id": strategy_id, "status": "active", "composition_id": composition_id}
    found = False
    for e in linked:
        if isinstance(e, dict) and e.get("id") == strategy_id:
            e.update(entry)          # 更新 composition_id/status
            found = True
            break
    if not found:
        linked.append(entry)
    try:
        idea_path.write_text(json.dumps(idea, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        return None
    return {"idea_id": idea_id, "strategy_id": strategy_id, "composition_id": composition_id}


def create_manual(request_text: str) -> dict:
    """Create a manual composition from an explicit, auditable JSON request."""
    request = _request(request_text)
    _allowed_keys(request, {"id", "name", "cost_date", "positions"}, "portfolio-create request")
    try:
        composition_id = request["id"]
        name = request["name"]
        cost_date = request["cost_date"]
        positions = request["positions"]
    except KeyError as error:
        raise ParamError(f"portfolio-create request misses {error.args[0]}") from error
    if not isinstance(name, str) or not name:
        raise ParamError("portfolio-create name is required")
    if not isinstance(cost_date, str) or not cost_date:
        raise ParamError("portfolio-create cost_date is required")
    if not isinstance(positions, list):
        raise ParamError("portfolio-create positions must be a list")
    normalized_positions = []
    for position in positions:
        if not isinstance(position, dict):
            raise ParamError("portfolio-create position must be an object")
        _allowed_keys(position, {"symbol", "name", "quantity"}, "portfolio-create position")
        if "symbol" not in position or "quantity" not in position:
            raise ParamError("portfolio-create position needs symbol and quantity")
        normalized = dict(position)
        normalized["symbol"] = normalize(str(position["symbol"]), date=cost_date)
        normalized_positions.append(normalized)
    try:
        state = _book().create_manual(
            composition_id=composition_id,
            name=name,
            positions=normalized_positions,
            cost_date=cost_date,
        )
    except PortfolioError as error:
        raise DataError(str(error)) from error
    return _response(state)


def create_from_strategy(*, strategy_id: str, signal_date: str) -> dict:
    """Queue the archived candidates of one strategy for next-open simulation execution."""
    if not strategy_id:
        raise ParamError("strategy_id is required")
    if not signal_date:
        raise ParamError("signal_date is required")
    strategy_name, candidates = _archived_candidates(strategy_id, signal_date)
    try:
        state = _book().queue_strategy(
            strategy_id=strategy_id,
            strategy_name=strategy_name,
            signal_date=signal_date,
            candidates=candidates,
        )
    except PortfolioError as error:
        raise DataError(str(error)) from error
    response = _response(state)
    pending = state["pending_order"]
    # iter2 需求六：策略侧绑定反向更新（idea.linked_strategies 补 composition_id）
    comp_id = state.get("id") or state.get("composition_id")
    if comp_id:
        _link_strategy_to_idea(strategy_id, comp_id)
    response.update(
        {
            "signal_date": pending["signal_date"],
            "execution_date": pending["execution_date"],
        }
    )
    return response


def close_composition(*, composition_id: str, reason: str = "") -> dict:
    """Close (freeze) a composition: keep it on the ledger, stop NAV/valuation updates."""
    if not composition_id:
        raise ParamError("composition_id is required")
    try:
        state = _book().close(composition_id, reason=reason)
    except PortfolioError as error:
        raise DataError(str(error)) from error
    response = _response(state)
    response["closed_at"] = state.get("closed_at")
    return response


def remove_composition(*, composition_id: str) -> dict:
    """Archive (to portfolio/backups/) then delete a composition from the ledger."""
    if not composition_id:
        raise ParamError("composition_id is required")
    try:
        return _book().remove(composition_id)
    except PortfolioError as error:
        raise DataError(str(error)) from error


def _book() -> PortfolioBook:
    """Create a book bound to the same data root used by the tools CLI."""
    return PortfolioBook(data_root=_util.DATA_ROOT, market=SnapshotMarket(_util.DATA_ROOT))


def _archived_candidates(strategy_id: str, signal_date: str) -> tuple[str, list[dict]]:
    """Load one strategy's persisted candidates instead of accepting caller selections."""
    path = _util.DATA_ROOT / "signals" / signal_date / "signals.json"
    try:
        envelope = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise DataError(f"not_found: signals/{signal_date}/signals.json") from error
    except json.JSONDecodeError as error:
        raise DataError(f"corrupted: signals/{signal_date}/signals.json") from error
    strategies = envelope.get("data", {}).get("strategies")
    if not isinstance(strategies, list):
        raise DataError(f"invalid strategy signal archive: {signal_date}")
    strategy = next((item for item in strategies if item.get("strategy_id") == strategy_id), None)
    if not strategy:
        raise DataError(f"strategy {strategy_id} is absent from signal archive {signal_date}")
    strategy_name = strategy.get("strategy_name")
    if not isinstance(strategy_name, str) or not strategy_name:
        strategy_name = strategy_id
    constituents = strategy.get("derived", {}).get("constituents")
    if not isinstance(constituents, list) or not constituents:
        raise DataError(f"strategy {strategy_id} has no stock candidates on {signal_date}")
    candidates = []
    for row in constituents:
        if not isinstance(row, dict) or not row.get("symbol"):
            raise DataError(f"strategy {strategy_id} has an invalid archived candidate")
        candidates.append(
            {
                "symbol": normalize(str(row["symbol"]), date=signal_date),
                "name": row.get("name"),
                "factor_score": row.get("weight"),
            }
        )
    return strategy_name, candidates


def _response(state: dict) -> dict:
    """Project one state into the compact, tool-facing creation response."""
    return {
        "composition_id": state["definition"]["id"],
        "status": state["status"],
        "position_count": len(
            state["pending_order"]["candidates"] if state.get("pending_order") else state["positions"]
        ),
        "cash": state["cash"],
    }


def _request(request_text: str) -> dict:
    """Parse the one JSON request accepted by the explicit manual creation command."""
    try:
        request = json.loads(request_text)
    except json.JSONDecodeError as error:
        raise ParamError("portfolio-create request must be valid JSON") from error
    if not isinstance(request, dict):
        raise ParamError("portfolio-create request must be an object")
    return request


def _allowed_keys(value: dict, allowed: set[str], context: str) -> None:
    """Reject unmodeled write fields so tooling cannot become a generic data editor."""
    unexpected = sorted(set(value) - allowed)
    if unexpected:
        raise ParamError(f"{context} has unsupported fields: {', '.join(unexpected)}")
