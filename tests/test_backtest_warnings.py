"""iter2 P1 测试：空集 warning、panel_missing fail-fast、run JSON 落盘 schema 校验、旧 run 可读。"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

from backtest.data import MarketData
from tools._util import DataError
from tools.backtest_factor import _run_template, _save
import lifecycle.store as store

DAYS = 60
IDX = pd.bdate_range("2026-06-01", periods=DAYS)


def build_data():
    """4 只股票：A +2%/日、B +1%、C 平盘、D -1%；基准平盘。"""
    closes = pd.DataFrame({
        "A": [10.0 * (1.02 ** i) for i in range(DAYS)],
        "B": [10.0 * (1.01 ** i) for i in range(DAYS)],
        "C": [10.0] * DAYS,
        "D": [10.0 * (0.99 ** i) for i in range(DAYS)],
    }, index=IDX)
    volumes = pd.DataFrame({s: [1e6] * DAYS for s in ("A", "B", "C", "D")}, index=IDX)
    mkt = pd.DataFrame({"sh000905": [10.0] * DAYS}, index=IDX)
    return MarketData(closes, closes.copy(), volumes=volumes, market_closes=mkt)


START, END = str(IDX[0].date()), str(IDX[-1].date())
FACTOR = {"metric": "return", "args": {"window": 10}}


class EmptySetWarnings(unittest.TestCase):
    def test_filter_vacuous_warns_all_rebalance_days(self):
        # filter 恒假（收益 > 1e9）→ 每个调仓日空集 → warning 醒目
        payload, _ = _run_template(build_data(), ["A", "B", "C", "D"], START, END,
                                   FACTOR, "weekly", 2, "desc", False,
                                   {"metric": "return", "op": ">", "value": 1e9,
                                    "args": {"window": 10}},
                                   "sh000905", None)
        self.assertEqual(payload["latest_holdings"], [])
        self.assertTrue(any("filter 空集" in w for w in payload["warnings"]),
                        f"warnings={payload['warnings']}")

    def test_no_filter_no_warning(self):
        payload, _ = _run_template(build_data(), ["A", "B", "C", "D"], START, END,
                                   FACTOR, "weekly", 2, "desc", False, None,
                                   "sh000905", None)
        self.assertEqual(payload["warnings"], [])

    def test_partial_empty_warns(self):
        # 组合 filter：AND(收益>0, 收益<0.001) → 只有平盘 C 通过部分日？收益恒>0 的 A/B/D 中
        # 取 <0.001 才通过——用 return>0 AND return<0.5：A/B 通过（<0.5 恒真），非空
        payload, _ = _run_template(build_data(), ["A", "B", "C", "D"], START, END,
                                   FACTOR, "weekly", 2, "desc", False,
                                   {"operator": "AND", "conditions": [
                                       {"metric": "return", "op": ">", "value": 0.0,
                                        "args": {"window": 10}},
                                       {"metric": "return", "op": "<", "value": 0.5,
                                        "args": {"window": 10}},
                                   ]}, "sh000905", None)
        # window=10 前两周无值 → 可能个别调仓日空集，但整体不应全空
        self.assertGreater(len(payload["latest_holdings"]), 0)


class PanelMissingFailFast(unittest.TestCase):
    def test_panel_missing_raises(self):
        with mock.patch("tools.labdata._panel_file_exists", return_value=False):
            from tools.backtest_factor import run_backtest
            with self.assertRaises(DataError) as ctx:
                run_backtest({"metric": "pe_ttm", "args": {}},
                             start="2026-06-01", end="2026-08-28")
        self.assertIn("panel_missing", str(ctx.exception))

    def test_load_financial_union_raises_directly(self):
        from tools import labdata
        with mock.patch.object(labdata, "_panel_file_exists", return_value=False):
            with self.assertRaises(DataError):
                labdata.load_financial_union(["sh600519"], "2026-01-01", "2026-06-30",
                                             {"roa"})


class RunJsonSchema(unittest.TestCase):
    def test_saved_run_with_new_fields_passes_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            old_root = store.LAB_ROOT
            store.LAB_ROOT = Path(tmp)
            try:
                payload, result = _run_template(build_data(), ["A", "B", "C", "D"], START,
                                                END, FACTOR, "weekly", 2, "desc", False,
                                                None, "sh000905", None, quantiles=3)
                saved = _save(payload, result, "adhoc_schema")
                run_path = Path(saved["paths"][0])
                run = json.loads(run_path.read_text(encoding="utf-8"))
                # 新字段都在 run JSON 里且 schema 校验通过（store.save_exec 已校验）
                self.assertIn("holdings_history", run)
                self.assertIn("monthly_returns", run)
                self.assertIn("timings", run)
                self.assertIn("turnover", run)
                self.assertIn("quantile_groups", run)
                self.assertIn("warnings", run)
                self.assertIsInstance(run["holdings_history"], list)
                self.assertIsInstance(run["warnings"], list)
                # 再显式校验一次（防 save_exec 未来跳过）
                store.validate("backtest_run", run)
            finally:
                store.LAB_ROOT = old_root

    def test_old_run_still_readable(self):
        # 无新字段的 run（v1 结构）schema 校验仍通过（新字段全 optional）
        old_run = {
            "id": "run_old_001", "experiment_id": "exp_x", "status": "success",
            "started_at": "2026-01-01T00:00:00", "finished_at": "2026-01-01T00:00:01",
            "environment": {"engine": "pandas-backtester", "engine_version": "0.1.0",
                            "code_commit": "abc", "data_version": "cn_stock_20260101",
                            "config_hash": "deadbeef"},
            "resolved_config": {"factor": {"metric": "return", "args": {"window": 5}}},
            "guardrails": {"as_of": True, "t_plus_1_execution": True, "leak_check": True},
        }
        store.validate("backtest_run", old_run)  # 不抛异常即通过


if __name__ == "__main__":
    unittest.main()