"""CLI adapters create only explicit manual or archived-strategy compositions."""
from __future__ import annotations

import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from tools import _util
from tools.cli import build_parser, dispatch


class PortfolioCliTest(unittest.TestCase):
    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp())
        self._old_data_root = _util.DATA_ROOT
        _util.DATA_ROOT = self._tmp
        self._write_market("2026-08-28")
        self._write_signal("2026-08-27")
        self.parser = build_parser()

    def tearDown(self):
        _util.DATA_ROOT = self._old_data_root
        shutil.rmtree(self._tmp, ignore_errors=True)

    def test_manual_command_normalizes_symbols_and_creates_active_holding(self):
        args = self.parser.parse_args(
            [
                "portfolio-create",
                "--request",
                json.dumps(
                    {
                        "id": "holdings",
                        "name": "持仓股",
                        "cost_date": "2026-08-28",
                        "positions": [{"symbol": "601398", "quantity": 300}],
                    }
                ),
            ]
        )

        result = dispatch(args)

        self.assertEqual(result["composition_id"], "holdings")
        self.assertEqual(result["status"], "active")
        self.assertEqual(result["position_count"], 1)
        stored = json.loads(
            (self._tmp / "portfolio" / "compositions" / "holdings.json").read_text(encoding="utf-8")
        )
        self.assertEqual(stored["positions"][0]["symbol"], "sh601398")

    def test_strategy_command_reads_archived_candidates_and_queues_next_open(self):
        args = self.parser.parse_args(
            [
                "portfolio-create-from-strategy",
                "--strategy-id",
                "factor-pe-ttm-value",
                "--signal-date",
                "2026-08-27",
            ]
        )

        result = dispatch(args)

        self.assertEqual(
            result,
            {
                "composition_id": "strategy:factor-pe-ttm-value",
                "status": "pending",
                "signal_date": "2026-08-27",
                "execution_date": "2026-08-28",
                "position_count": 2,
                "cash": 1_000_000.0,
            },
        )
        stored = json.loads(
            (
                self._tmp
                / "portfolio"
                / "compositions"
                / "strategy:factor-pe-ttm-value.json"
            ).read_text(encoding="utf-8")
        )
        self.assertEqual(
            [candidate["symbol"] for candidate in stored["pending_order"]["candidates"]],
            ["sh600001", "sz000002"],
        )
        self.assertEqual(stored["definition"]["name"], "PE TTM 估值因子")

    def test_strategy_command_rejects_caller_supplied_stock_list(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as error:
                self.parser.parse_args(
                    [
                        "portfolio-create-from-strategy",
                        "--strategy-id",
                        "factor-pe-ttm-value",
                        "--signal-date",
                        "2026-08-27",
                        "--symbols",
                        "sh600001,sz000002",
                    ]
                )

        self.assertEqual(error.exception.code, 2)

    def _write_market(self, trading_date: str):
        self._write(
            self._tmp / "market" / trading_date / "a_spot.json",
            {
                "schema_version": "1.0",
                "data": {
                    "stocks": [
                        {"代码": "sh601398", "名称": "工商银行", "今开": 7.79, "最新价": 7.86},
                        {"代码": "sh600001", "名称": "浦发银行", "今开": 10.0, "最新价": 10.5},
                        {"代码": "sz000002", "名称": "万科A", "今开": 25.0, "最新价": 24.0},
                    ]
                },
            },
        )

    def _write_signal(self, trading_date: str):
        self._write(
            self._tmp / "signals" / trading_date / "signals.json",
            {
                "schema_version": "1.0",
                "data": {
                    "strategies": [
                        {
                            "strategy_id": "factor-pe-ttm-value",
                            "strategy_name": "PE TTM 估值因子",
                            "derived": {
                                "constituents": [
                                    {"symbol": "sh600001", "name": "浦发银行", "weight": 7.0},
                                    {"symbol": "sz000002", "name": "万科A", "weight": 4.0},
                                ]
                            },
                        }
                    ]
                },
            },
        )

    @staticmethod
    def _write(path: Path, data: dict):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
