"""M3 测试：T1 因子模板（构造小池 golden + 落盘校验 + 真实数据集成冒烟）。"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from backtest.data import MarketData
from tools._util import DataError, ParamError
from tools.backtest_factor import _run_template, _save, run_backtest

DAYS = 30
IDX = pd.bdate_range("2026-06-01", periods=DAYS)


def build_data():
    """3 只股票构造池：A 每日 +1%（强势）、B 持平、C 每日 -1%（弱势）；基准平盘。"""
    closes = pd.DataFrame({
        "A": [10.0 * (1.01 ** i) for i in range(DAYS)],
        "B": [10.0] * DAYS,
        "C": [10.0 * (0.99 ** i) for i in range(DAYS)],
    }, index=IDX)
    volumes = pd.DataFrame({"A": [1e6] * DAYS, "B": [1e6] * DAYS, "C": [1e6] * DAYS}, index=IDX)
    mkt = pd.DataFrame({"sh000905": [10.0] * DAYS}, index=IDX)
    return MarketData(closes, closes.copy(), volumes=volumes, market_closes=mkt)


FACTOR = {"metric": "return", "args": {"window": 10}}
START, END = str(IDX[0].date()), str(IDX[-1].date())


class TemplateGolden(unittest.TestCase):
    def test_momentum_picks_winner(self):
        payload, _ = _run_template(build_data(), ["A", "B", "C"], START, END, FACTOR,
                                   "weekly", 1, "desc", False, None, "sh000905", None)
        self.assertEqual(payload["latest_holdings"], ["A"])   # 动量：持最强
        self.assertTrue(payload["guardrails"]["leak_check"])
        self.assertTrue(payload["guardrails"]["as_of"])
        self.assertGreater(payload["metrics"]["excess_return"], 0)   # 强势股跑赢平盘基准

    def test_reversal_picks_loser(self):
        payload, _ = _run_template(build_data(), ["A", "B", "C"], START, END, FACTOR,
                                   "weekly", 1, "asc", False, None, "sh000905", None)
        self.assertEqual(payload["latest_holdings"], ["C"])   # 反转：持最弱

    def test_top3_order(self):
        payload, _ = _run_template(build_data(), ["A", "B", "C"], START, END, FACTOR,
                                   "weekly", 3, "desc", False, None, "sh000905", None)
        self.assertEqual(payload["latest_holdings"], ["A", "B", "C"])

    def test_pos_filter_excludes_negative(self):
        # pos_filter = 严格 >0：desc Top2 中 C（负）与 B（恰为 0）都被剔除
        payload, _ = _run_template(build_data(), ["A", "B", "C"], START, END, FACTOR,
                                   "weekly", 2, "desc", True, None, "sh000905", None)
        self.assertEqual(payload["latest_holdings"], ["A"])
        # asc（反转）+ pos_filter（严格>0）：C/B（≤0）被滤，A（唯一正值）仍被选中
        payload2, _ = _run_template(build_data(), ["A", "B", "C"], START, END, FACTOR,
                                    "weekly", 1, "asc", True, None, "sh000905", None)
        self.assertEqual(payload2["latest_holdings"], ["A"])

    def test_monthly_fewer_trades_than_weekly(self):
        data = build_data()
        _, r_m = _run_template(data, ["A", "B", "C"], START, END, FACTOR,
                               "monthly", 1, "desc", False, None, "sh000905", None)
        _, r_w = _run_template(build_data(), ["A", "B", "C"], START, END, FACTOR,
                               "weekly", 1, "desc", False, None, "sh000905", None)
        self.assertLessEqual(len(r_m.trades), len(r_w.trades))

    def test_insufficient_period(self):
        with self.assertRaises(DataError):
            _run_template(build_data(), ["A", "B", "C"], "2026-06-01", "2026-06-02",
                          FACTOR, "weekly", 1, "desc", False, None, "sh000905", None)


class SaveTest(unittest.TestCase):
    def test_save_and_immutable(self):
        import lifecycle.store as store

        with tempfile.TemporaryDirectory() as tmp:
            old_root = store.LAB_ROOT
            store.LAB_ROOT = Path(tmp)
            try:
                payload, result = _run_template(build_data(), ["A", "B", "C"], START, END,
                                                FACTOR, "weekly", 1, "desc", False, None,
                                                "sh000905", None)
                saved = _save(payload, result, "adhoc_test")
                run_path = Path(saved["paths"][0])
                self.assertTrue(run_path.exists())
                run = json.loads(run_path.read_text(encoding="utf-8"))
                self.assertEqual(run["experiment_id"], "adhoc_test")
                self.assertTrue(run["guardrails"]["leak_check"])
                ev = json.loads(Path(saved["paths"][1]).read_text(encoding="utf-8"))
                self.assertEqual(ev["run_id"], saved["run_id"])
                self.assertIn("annual_return", ev["metrics"])
                # 不可变：同 id 重写被拒
                with self.assertRaises(FileExistsError):
                    store.save_exec("backtest_run", run)
            finally:
                store.LAB_ROOT = old_root


class IntegrationReal(unittest.TestCase):
    def test_real_small(self):
        # 真实数据冒烟：B1 池两只、日线覆盖期（至 08-18）
        try:
            out = run_backtest({"metric": "return", "args": {"window": 10}},
                               rebalance="weekly", top_n=1,
                               universe="sz002074,sh601398",
                               start="2026-06-01", end="2026-08-18")
        except DataError as e:
            self.skipTest(f"真实数据不可用: {e}")
        self.assertIn("metrics", out)
        self.assertIn("excess_return", out["metrics"])


class ParamGuards(unittest.TestCase):
    def test_bad_rebalance(self):
        with self.assertRaises(ParamError):
            run_backtest(FACTOR, rebalance="hourly", universe="sz002074")

    def test_bad_factor(self):
        with self.assertRaises(ParamError):
            run_backtest({"operator": "AND", "conditions": []}, universe="sz002074")


if __name__ == "__main__":
    unittest.main()
