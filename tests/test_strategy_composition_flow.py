"""Signals queue simulations once; the daily pipeline settles and values them."""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from pipeline import collect_market as cm
from pipeline import collect_signals as cs
from pipeline import io
from pipeline.portfolio_book import PortfolioBook
from pipeline.portfolio_market import SnapshotMarket
from scripts.run_daily_pipeline import settle_compositions


class StrategyCompositionFlowTest(unittest.TestCase):
    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp())
        self._write_calendar(["2026-08-27", "2026-08-28", "2026-08-31"])
        self._write_market("2026-08-27", 9.8, 9.9, 25.2, 25.5)
        self._write_market("2026-08-28", 10.0, 10.5, 25.0, 24.0)
        self._write_market("2026-08-31", 10.4, 11.0, 24.1, 23.0)
        self._old_io_root = io.DATA_ROOT
        self._old_signal_root = cs.DATA_ROOT
        self._old_market_root = cm.DATA_ROOT
        self._old_market_lab = cm.LAB_ROOT
        io.DATA_ROOT = self._tmp
        cs.DATA_ROOT = self._tmp
        cm.DATA_ROOT = self._tmp
        cm.LAB_ROOT = self._tmp / "lab"

    def tearDown(self):
        io.DATA_ROOT = self._old_io_root
        cs.DATA_ROOT = self._old_signal_root
        cm.DATA_ROOT = self._old_market_root
        cm.LAB_ROOT = self._old_market_lab
        shutil.rmtree(self._tmp, ignore_errors=True)

    def test_factor_signal_queues_once_then_daily_settlement_uses_open_and_close(self):
        strategy = {
            "strategy_id": "factor-test",
            "strategy_name": "因子测试",
            "has_dsl": True,
            "signal_type": "factor_ranking",
            "definition": {
                "factor_signal": {"rebalance": "weekly"},
                "scan_config": {"frequency": "weekly"},
            },
        }
        derived = {
            "signal_note": "测试选股",
            "dsl_status": "executed",
            "dsl_rules": {"fatigue": "", "repair": "", "pairing": "调仓频率: weekly"},
            "constituents": [
                {"symbol": "sh600001", "name": "浦发银行", "weight": 7.0},
                {"symbol": "sz000002", "name": "万科A", "weight": 4.0},
            ],
        }
        calendar = [pd.Timestamp(day) for day in ["2026-08-27", "2026-08-28", "2026-08-31"]]
        with (
            patch.object(cs, "list_strategies", return_value=[strategy]),
            patch.object(cs, "run_stock_factor_scan", return_value=derived),
            patch.object(cs, "trading_calendar", return_value=calendar),
        ):
            cs.collect_signals("2026-08-27")
            cs.collect_signals("2026-08-27")

        book = PortfolioBook(data_root=self._tmp, market=SnapshotMarket(self._tmp))
        pending = book.read("strategy:factor-test")
        self.assertEqual(pending["status"], "pending")
        self.assertEqual(pending["pending_order"]["execution_date"], "2026-08-28")
        self.assertEqual(pending["transactions"], [])

        first = settle_compositions("2026-08-28", data_root=self._tmp)
        active = book.read("strategy:factor-test")
        self.assertEqual(first["settled"], ["strategy:factor-test"])
        self.assertEqual(first["marked"], ["strategy:factor-test"])
        self.assertEqual(active["status"], "active")
        self.assertEqual([position["quantity"] for position in active["positions"]], [50000, 20000])
        self.assertEqual([position["cost_price"] for position in active["positions"]], [10.0, 25.0])
        self.assertEqual(
            active["nav_history"],
            [{"date": "2026-08-28", "open": 1.0, "nav": 1.005, "close": 1.005}],
        )

        self.assertEqual(settle_compositions("2026-08-28", data_root=self._tmp), {"settled": [], "marked": []})
        self.assertEqual(settle_compositions("2026-08-31", data_root=self._tmp)["marked"], ["strategy:factor-test"])
        final = book.read("strategy:factor-test")
        self.assertEqual(len(final["transactions"]), 2)
        self.assertEqual(
            final["nav_history"],
            [
                {"date": "2026-08-28", "open": 1.0, "nav": 1.005, "close": 1.005},
                {"date": "2026-08-31", "open": 1.002, "nav": 1.01, "close": 1.01},
            ],
        )

    def test_stale_pending_order_recovers_on_next_scan_day(self):
        """僵尸订单（settle 未命中）不再冻结策略：下个扫描日重新扫描排队，旧单归档。"""
        self._write_calendar(["2026-08-27", "2026-08-28", "2026-08-31", "2026-09-01"])
        self._write_market("2026-09-01", 10.2, 10.6, 24.0, 23.5)
        book = PortfolioBook(data_root=self._tmp, market=SnapshotMarket(self._tmp))
        # 测试期遗留：08-27 排队（exec 08-28），当日开盘价缺失未成交 → 僵尸订单
        book.queue_strategy(
            strategy_id="factor-test",
            signal_date="2026-08-27",
            candidates=[{"symbol": "sh600001", "name": "浦发银行", "weight": 7.0}],
        )

        strategy = {
            "strategy_id": "factor-test",
            "strategy_name": "因子测试",
            "has_dsl": True,
            "signal_type": "factor_ranking",
            "definition": {
                "factor_signal": {"rebalance": "weekly"},
                "scan_config": {"frequency": "weekly"},
            },
        }
        derived = {
            "signal_note": "测试选股",
            "dsl_status": "executed",
            "dsl_rules": {"fatigue": "", "repair": "", "pairing": "调仓频率: weekly"},
            "constituents": [
                {"symbol": "sz000002", "name": "万科A", "weight": 4.0},
            ],
        }
        calendar = [
            pd.Timestamp(day)
            for day in ["2026-08-27", "2026-08-28", "2026-08-31", "2026-09-01"]
        ]
        with (
            patch.object(cs, "list_strategies", return_value=[strategy]),
            patch.object(cs, "run_stock_factor_scan", return_value=derived),
            patch.object(cs, "trading_calendar", return_value=calendar),
        ):
            cs.collect_signals("2026-08-31")

        state = book.read("strategy:factor-test")
        self.assertEqual(state["pending_order"]["signal_date"], "2026-08-31")
        self.assertEqual(state["pending_order"]["execution_date"], "2026-09-01")
        self.assertEqual(len(state["cancelled_orders"]), 1)
        self.assertEqual(state["cancelled_orders"][0]["order"]["signal_date"], "2026-08-27")

        archived = json.loads(
            (self._tmp / "signals" / "2026-08-31" / "signals.json").read_text(encoding="utf-8")
        )
        note = archived["data"]["strategies"][0]["derived"]["signal_note"]
        self.assertIn("已排队 2026-09-01", note)

        result = settle_compositions("2026-09-01", data_root=self._tmp)
        self.assertEqual(result["settled"], ["strategy:factor-test"])
        settled = book.read("strategy:factor-test")
        self.assertEqual([row["symbol"] for row in settled["positions"]], ["sz000002"])
        self.assertEqual(settled["pending_order"], None)

    def _write_calendar(self, days: list[str]):
        self._write(self._tmp / "calendar" / "trade_dates.json", days)

    def _write_market(self, trading_date: str, bank_open: float, bank_close: float,
                      vanke_open: float, vanke_close: float):
        self._write(
            self._tmp / "market" / trading_date / "a_spot.json",
            {
                "schema_version": "1.0",
                "data": {
                    "stocks": [
                        {
                            "代码": "sh600001",
                            "名称": "浦发银行",
                            "今开": bank_open,
                            "最新价": bank_close,
                            "涨跌幅": 0.0,
                        },
                        {
                            "代码": "sz000002",
                            "名称": "万科A",
                            "今开": vanke_open,
                            "最新价": vanke_close,
                            "涨跌幅": 0.0,
                        },
                    ]
                },
            },
        )

    @staticmethod
    def _write(path: Path, data: dict | list):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
