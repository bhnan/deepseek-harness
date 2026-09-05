"""iter2 P2 测试：因子诊断（rank-IC / 因子相关 / 行业中性化 ×2 / NA 计数）。

构造小池：4 只股票，其中 A/B 强动量、C/D 弱 → rank-IC(5) 应为正；相关矩阵对角线 1、
可输出；industry_rank/industry_neutral 均跑通且 NA 组计数正确。
"""
from __future__ import annotations

import unittest

import pandas as pd

from backtest.data import MarketData
from tools.diagnostics import factor_corr, industry_adjust, rank_ic, run_diagnostics
from tools.backtest_factor import _rebalance_days

DAYS = 80
IDX = pd.bdate_range("2026-06-01", periods=DAYS)


def build_data():
    """4 只：A +1.5%/日、B +0.8%、C 平盘、D -1%；基准平盘。"""
    closes = pd.DataFrame({
        "A": [10.0 * (1.015 ** i) for i in range(DAYS)],
        "B": [10.0 * (1.008 ** i) for i in range(DAYS)],
        "C": [10.0] * DAYS,
        "D": [10.0 * (0.99 ** i) for i in range(DAYS)],
    }, index=IDX)
    volumes = pd.DataFrame({s: [1e6] * DAYS for s in ("A", "B", "C", "D")}, index=IDX)
    mkt = pd.DataFrame({"sh000905": [10.0] * DAYS}, index=IDX)
    return MarketData(closes, closes.copy(), volumes=volumes, market_closes=mkt)


FACTOR = {"metric": "return", "args": {"window": 10}}
START, END = str(IDX[0].date()), str(IDX[-1].date())


class RankIc(unittest.TestCase):
    def test_momentum_factor_positive_ic(self):
        data = build_data()
        days = data.closes.index
        reb = _rebalance_days(days, "monthly")
        out = rank_ic(data, ["A", "B", "C", "D"], days, reb, FACTOR, horizons=[5])
        h5 = out["h5"]
        self.assertIn("mean", h5)
        self.assertIsNotNone(h5["mean"])
        self.assertGreater(h5["mean"], 0)          # 动量因子：IC 应为正
        self.assertGreaterEqual(h5["pos_ratio"], 0.5)
        self.assertGreaterEqual(h5["n_periods"], 2)
        # scipy 显著性字段（用户批准依赖后新增）
        self.assertIn("mean_p", h5)
        self.assertIn("sig_ratio", h5)

    def test_short_horizon_insufficient_notes(self):
        data = build_data()
        days = data.closes.index
        reb = _rebalance_days(days, "monthly")
        out = rank_ic(data, ["A", "B", "C", "D"], days, reb, FACTOR, horizons=[200])
        self.assertIn("note", out["h200"])


class FactorCorr(unittest.TestCase):
    def test_matrix_shape_and_diagonal(self):
        data = build_data()
        view = data.as_of(IDX[-1])
        corr = factor_corr(view, FACTOR,
                           [{"metric": "volatility", "args": {"window": 20}}],
                           ["A", "B", "C", "D"])
        self.assertEqual(corr["names"], ["return(10)", "volatility(20)"])
        self.assertEqual(len(corr["matrix"]), 2)
        self.assertEqual(corr["matrix"][0][0], 1.0)
        self.assertEqual(corr["matrix"][1][1], 1.0)
        # 强动量 → 高收益低波动；相关矩阵上下三角对称
        self.assertEqual(corr["matrix"][0][1], corr["matrix"][1][0])


class IndustryAdjust(unittest.TestCase):
    def test_rank_mode(self):
        values = {"A": 0.1, "B": 0.2, "C": -0.1, "D": 0.05}
        ind = {"A": "食品饮料", "B": "食品饮料", "C": "银行", "D": "银行"}
        out = industry_adjust(values, ind, "industry_rank")
        self.assertEqual(out["na_count"], 0)
        # 组内排名：食品饮料组 B(0.2) > A(0.1)，银行组 C(-0.1) < D(0.05)
        self.assertGreater(out["values"]["B"], out["values"]["A"])
        self.assertGreater(out["values"]["D"], out["values"]["C"])

    def test_neutralize_mode(self):
        values = {"A": 0.1, "B": 0.2, "C": -0.1, "D": 0.05}
        ind = {"A": "食品饮料", "B": "食品饮料", "C": "银行", "D": "银行"}
        out = industry_adjust(values, ind, "industry_neutral")
        # 组内去均值：组均值 0.15 与 -0.025
        self.assertAlmostEqual(out["values"]["A"], -0.05, places=6)
        self.assertAlmostEqual(out["values"]["B"], 0.05, places=6)
        self.assertAlmostEqual(out["values"]["C"], -0.075, places=6)
        self.assertAlmostEqual(out["values"]["D"], 0.075, places=6)

    def test_na_count(self):
        values = {"A": 0.1, "B": 0.2, "C": -0.1, "D": 0.05}
        ind = {"A": "食品饮料", "B": "食品饮料"}   # C/D 无行业
        out = industry_adjust(values, ind, "industry_rank")
        self.assertEqual(out["na_count"], 2)

    def test_none_mode_passthrough(self):
        values = {"A": 0.1, "B": 0.2}
        out = industry_adjust(values, {"A": "x", "B": "y"}, "none")
        self.assertEqual(out["values"], values)
        self.assertEqual(out["na_count"], 0)


class RunDiagnostics(unittest.TestCase):
    def test_full_package(self):
        data = build_data()
        days = data.closes.index
        reb = _rebalance_days(days, "monthly")
        ind = {"A": "食品饮料", "B": "食品饮料", "C": "银行", "D": "银行"}
        out = run_diagnostics(data, ["A", "B", "C", "D"], days, reb, FACTOR,
                              industry_map=ind, industry_mode="industry_neutral",
                              ic_horizons=[5])
        self.assertIn("rank_ic", out)
        self.assertIn("factor_corr", out)
        self.assertIn("industry_neutral", out)
        self.assertEqual(out["industry_neutral"]["na_count"], 0)

    def test_industry_rank_mode_in_package(self):
        data = build_data()
        days = data.closes.index
        reb = _rebalance_days(days, "monthly")
        ind = {"A": "食品饮料", "B": "食品饮料", "C": "银行", "D": "银行"}
        out = run_diagnostics(data, ["A", "B", "C", "D"], days, reb, FACTOR,
                              industry_map=ind, industry_mode="industry_rank",
                              ic_horizons=[5])
        self.assertIn("industry_rank", out)


if __name__ == "__main__":
    unittest.main()