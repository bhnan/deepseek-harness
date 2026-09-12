"""Composition-book lifecycle tests using persisted data and market snapshots."""
import shutil
import tempfile
import unittest
from pathlib import Path

from pipeline.portfolio_book import PortfolioBook, PortfolioError


class FakeMarket:
    """Deterministic market adapter used to exercise real composition persistence."""

    def __init__(self, quotes: dict[tuple[str, str], dict], calendar: list[str]):
        self._quotes = quotes
        self._calendar = calendar

    def quote(self, trading_date: str, symbol: str) -> dict | None:
        quote = self._quotes.get((trading_date, symbol))
        return dict(quote) if quote else None

    def next_trading_day(self, trading_date: str) -> str:
        position = self._calendar.index(trading_date)
        return self._calendar[position + 1]


class PortfolioBookTest(unittest.TestCase):
    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp())
        self.market = FakeMarket(
            {
                ("2026-08-28", "sh601398"): {
                    "name": "工商银行", "open": 7.79, "close": 7.86,
                },
                ("2026-08-28", "sz002074"): {
                    "name": "国轩高科", "open": 27.50, "close": 27.24,
                },
                ("2026-08-28", "sz002261"): {
                    "name": "拓维信息", "open": 25.66, "close": 25.50,
                },
                ("2026-08-28", "sh600001"): {
                    "name": "浦发银行", "open": 10.0, "close": 10.5,
                },
                ("2026-08-28", "sz000002"): {
                    "name": "万科A", "open": 25.0, "close": 24.0,
                },
                ("2026-08-28", "sz000003"): {
                    "name": "缺失开盘价", "close": 12.0,
                },
                ("2026-08-31", "sh600001"): {
                    "name": "浦发银行", "open": 10.4, "close": 11.0,
                },
                ("2026-08-31", "sz000002"): {
                    "name": "万科A", "open": 24.1, "close": 23.0,
                },
            },
            ["2026-08-27", "2026-08-28", "2026-08-31"],
        )
        self.book = PortfolioBook(data_root=self._tmp, market=self.market)

    def tearDown(self):
        shutil.rmtree(self._tmp, ignore_errors=True)

    def test_manual_positions_use_last_friday_close_as_cost(self):
        self.book.create_manual(
            composition_id="holdings",
            name="持仓股",
            positions=[
                {"symbol": "sh601398", "quantity": 300},
                {"symbol": "sz002074", "quantity": 100},
                {"symbol": "sz002261", "quantity": 100},
            ],
            cost_date="2026-08-28",
        )

        state = self.book.read("holdings")

        self.assertEqual(state["status"], "active")
        self.assertEqual(state["definition"]["kind"], "holding")
        self.assertEqual(state["positions"][0]["quantity"], 300)
        self.assertEqual(state["positions"][0]["cost_price"], 7.86)
        self.assertEqual(state["positions"][1]["cost_price"], 27.24)
        self.assertEqual(state["positions"][2]["name"], "拓维信息")
        self.assertEqual([row["weight"] for row in state["positions"]], [0.308962, 0.356918, 0.334119])
        self.assertEqual(state["nav_history"], [{"date": "2026-08-28", "nav": 1.0}])

    def test_strategy_order_uses_next_open_equal_lots_and_residual_cash(self):
        pending = self.book.queue_strategy(
            strategy_id="factor-fscore-reversal",
            signal_date="2026-08-27",
            candidates=[
                {"symbol": "sh600001", "name": "浦发银行", "factor_score": 9.1},
                {"symbol": "sz000002", "name": "万科A", "factor_score": 8.4},
            ],
        )

        self.assertEqual(pending["status"], "pending")
        self.assertEqual(pending["pending_order"]["execution_date"], "2026-08-28")
        self.assertEqual(pending["cash"], 1_000_000)

        self.book.settle("2026-08-28")
        state = self.book.read("strategy:factor-fscore-reversal")

        self.assertEqual(state["status"], "active")
        self.assertEqual([row["quantity"] for row in state["positions"]], [50000, 20000])
        self.assertEqual([row["cost_price"] for row in state["positions"]], [10.0, 25.0])
        self.assertEqual([row["weight"] for row in state["positions"]], [0.5, 0.5])
        self.assertEqual(state["cash"], 0.0)
        self.assertEqual(len(state["transactions"]), 2)

    def test_settlement_does_not_force_a_lot_above_allocated_capital(self):
        self.book.queue_strategy(
            strategy_id="small-capital",
            signal_date="2026-08-27",
            candidates=[{"symbol": "sh600001", "name": "浦发银行"}],
            capital=99,
        )

        self.book.settle("2026-08-28")
        state = self.book.read("strategy:small-capital")

        self.assertEqual(state["positions"][0]["quantity"], 0)
        self.assertEqual(state["cash"], 99.0)

    def test_missing_open_leaves_pending_order_unchanged(self):
        self.book.queue_strategy(
            strategy_id="missing-open",
            signal_date="2026-08-27",
            candidates=[{"symbol": "sz000003", "name": "缺失开盘价"}],
        )
        path = self._tmp / "portfolio" / "compositions" / "strategy:missing-open.json"
        before = path.read_text(encoding="utf-8")

        with self.assertRaisesRegex(PortfolioError, "opening price"):
            self.book.settle("2026-08-28")

        self.assertEqual(path.read_text(encoding="utf-8"), before)
        self.assertEqual(self.book.read("strategy:missing-open")["status"], "pending")

    def test_repeated_queue_settlement_and_marking_are_idempotent(self):
        first = self.book.queue_strategy(
            strategy_id="stable",
            signal_date="2026-08-27",
            candidates=[{"symbol": "sh600001", "name": "浦发银行"}],
        )
        second = self.book.queue_strategy(
            strategy_id="stable",
            signal_date="2026-08-27",
            candidates=[{"symbol": "sh600001", "name": "浦发银行"}],
        )

        self.assertEqual(second, first)

        self.book.settle("2026-08-28")
        settled = self.book.read("strategy:stable")
        self.book.settle("2026-08-28")
        self.assertEqual(self.book.read("strategy:stable"), settled)

        self.book.mark_to_market("2026-08-28")
        self.book.mark_to_market("2026-08-28")
        self.book.mark_to_market("2026-08-31")
        state = self.book.read("strategy:stable")

        self.assertEqual(len(state["transactions"]), 1)
        self.assertEqual(
            state["nav_history"],
            [
                {"date": "2026-08-28", "open": 1.0, "nav": 1.05, "close": 1.05},
                {"date": "2026-08-31", "open": 1.04, "nav": 1.1, "close": 1.1},
            ],
        )
        self.assertEqual(state["positions"][0]["current_price"], 11.0)

    def test_stale_pending_order_is_superseded_instead_of_blocking(self):
        """僵尸订单自愈：execution_date 已过的新信号排队时归档旧单并放行，不再永久阻塞。"""
        market = FakeMarket(
            {
                ("2026-08-28", "sh600001"): {"name": "浦发银行", "open": 10.0, "close": 10.5},
                ("2026-09-01", "sz000002"): {"name": "万科A", "open": 24.0, "close": 23.5},
            },
            ["2026-08-27", "2026-08-28", "2026-08-31", "2026-09-01"],
        )
        book = PortfolioBook(data_root=self._tmp, market=market)
        stale = book.queue_strategy(
            strategy_id="recovery",
            signal_date="2026-08-27",
            candidates=[{"symbol": "sh600001", "name": "浦发银行"}],
        )
        # execution 日过去却未成交（如当日开盘价缺失）→ 僵尸订单；下一个信号日照常排队
        fresh = book.queue_strategy(
            strategy_id="recovery",
            signal_date="2026-08-31",
            candidates=[{"symbol": "sz000002", "name": "万科A"}],
        )

        state = book.read("strategy:recovery")
        self.assertEqual(state["pending_order"]["signal_date"], "2026-08-31")
        self.assertEqual(state["pending_order"]["execution_date"], "2026-09-01")
        self.assertEqual(len(state["cancelled_orders"]), 1)
        self.assertEqual(state["cancelled_orders"][0]["order"], stale["pending_order"])
        self.assertIn("superseded", state["cancelled_orders"][0]["reason"])
        self.assertEqual(state["transactions"], [])
        self.assertEqual(
            fresh["pending_order"]["execution_date"],
            state["pending_order"]["execution_date"],
        )

        book.settle("2026-09-01")
        book.mark_to_market("2026-09-01")
        settled = book.read("strategy:recovery")
        self.assertEqual(settled["status"], "active")
        self.assertEqual([row["symbol"] for row in settled["positions"]], ["sz000002"])
        self.assertEqual(
            settled["nav_history"],
            [{"date": "2026-09-01", "open": 1.0, "nav": 0.9792, "close": 0.9792}],
        )

    def test_marked_nav_points_record_open_and_close_only(self):
        """净值点记录 开盘/收盘 净值；即使快照带最高/最低也不入库（不记盘中极值）。"""
        market = FakeMarket(
            {
                ("2026-08-28", "sh600001"): {
                    "name": "浦发银行", "open": 10.0, "high": 10.9, "low": 9.8, "close": 10.5,
                },
            },
            ["2026-08-27", "2026-08-28"],
        )
        book = PortfolioBook(data_root=self._tmp, market=market)
        book.queue_strategy(
            strategy_id="ohlc",
            signal_date="2026-08-27",
            candidates=[{"symbol": "sh600001", "name": "浦发银行"}],
        )
        book.settle("2026-08-28")
        book.mark_to_market("2026-08-28")

        point = book.read("strategy:ohlc")["nav_history"][0]
        # 100000 股：开 10.0→1.0，收 10.5→1.05；high/low 不落存储
        self.assertEqual(
            point,
            {"date": "2026-08-28", "open": 1.0, "nav": 1.05, "close": 1.05},
        )

    def test_marked_nav_point_omits_open_absent_from_snapshot(self):
        """快照缺今开时 open 字段整体省略（close 恒有），绝不编造。

        settle 强制要求开盘价，因此用次日快照（仅收盘价）检验标记端的省略。
        """
        market = FakeMarket(
            {
                ("2026-08-28", "sh600001"): {"name": "浦发银行", "open": 10.0, "close": 10.5},
                ("2026-08-31", "sh600001"): {"name": "浦发银行", "close": 11.0},
            },
            ["2026-08-27", "2026-08-28", "2026-08-31"],
        )
        book = PortfolioBook(data_root=self._tmp, market=market)
        book.queue_strategy(
            strategy_id="partial-ohlc",
            signal_date="2026-08-27",
            candidates=[{"symbol": "sh600001", "name": "浦发银行"}],
        )
        book.settle("2026-08-28")
        book.mark_to_market("2026-08-28")
        book.mark_to_market("2026-08-31")

        history = book.read("strategy:partial-ohlc")["nav_history"]
        self.assertEqual(history[0], {"date": "2026-08-28", "open": 1.0, "nav": 1.05, "close": 1.05})
        self.assertEqual(history[1], {"date": "2026-08-31", "nav": 1.1, "close": 1.1})

    def test_mark_to_market_backfills_late_benchmark_data(self):
        """指数收盘迟到自愈：当日基准缺席，数据到位后历史点自动回填 benchmark_nav。"""
        import pandas as pd

        market = FakeMarket(
            {
                ("2026-08-28", "sh600001"): {"name": "浦发银行", "open": 10.0, "close": 10.5},
                ("2026-08-31", "sh600001"): {"name": "浦发银行", "open": 10.4, "close": 11.0},
            },
            ["2026-08-27", "2026-08-28", "2026-08-31"],
        )
        book = PortfolioBook(data_root=self._tmp, market=market)
        book.queue_strategy(
            strategy_id="bench",
            signal_date="2026-08-27",
            candidates=[{"symbol": "sh600001", "name": "浦发银行"}],
        )
        # 当日指数 parquet 缺 08-28 收盘 → 基准缺席（绝不编造）
        book.settle("2026-08-28")
        book.mark_to_market("2026-08-28")
        self.assertNotIn("benchmark_nav", book.read("strategy:bench")["nav_history"][0])

        # 次日指数数据到位（含 08-28/08-31 收盘）→ 新点有基准，旧点自愈回填
        parquet_dir = self._tmp / "market"
        parquet_dir.mkdir(parents=True, exist_ok=True)
        pd.DataFrame([
            {"code": "sh000905", "date": "2026-08-28", "close": 4000.0},
            {"code": "sh000905", "date": "2026-08-31", "close": 4040.0},
        ]).to_parquet(parquet_dir / "index_daily.parquet", index=False)
        PortfolioBook(data_root=self._tmp, market=market).mark_to_market("2026-08-31")

        history = book.read("strategy:bench")["nav_history"]
        self.assertEqual(history[0]["benchmark_nav"], 1.0)
        self.assertEqual(history[1]["benchmark_nav"], 1.01)

    def test_live_conflicting_pending_order_still_raises(self):
        """未到期的在途订单冲突仍然拒绝（防同日互相覆盖），自愈仅针对过期订单。"""
        market = FakeMarket(
            {
                ("2026-08-28", "sh600001"): {"name": "浦发银行", "open": 10.0, "close": 10.5},
                ("2026-08-28", "sz000002"): {"name": "万科A", "open": 25.0, "close": 24.0},
            },
            ["2026-08-27", "2026-08-28", "2026-08-31", "2026-09-01"],
        )
        book = PortfolioBook(data_root=self._tmp, market=market)
        book.queue_strategy(
            strategy_id="conflict",
            signal_date="2026-08-27",
            candidates=[{"symbol": "sh600001", "name": "浦发银行"}],
        )
        with self.assertRaisesRegex(PortfolioError, "already has a pending order"):
            book.queue_strategy(
                strategy_id="conflict",
                signal_date="2026-08-27",
                candidates=[{"symbol": "sz000002", "name": "万科A"}],
            )
        state = book.read("strategy:conflict")
        self.assertEqual(state["pending_order"]["candidates"][0]["symbol"], "sh600001")
        self.assertNotIn("cancelled_orders", state)


if __name__ == "__main__":
    unittest.main()
