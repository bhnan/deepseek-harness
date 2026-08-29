"""M2 单测：统计口径 golden（构造净值手算）+ 数据装载集成。"""
from __future__ import annotations

import unittest

import pandas as pd

from tools.stats import cagr, max_drawdown, monthly_excess_t, sharpe, summarize


def eq(values, start="2026-01-05"):
    idx = pd.bdate_range(start, periods=len(values))
    return pd.Series(values, index=idx)


class StatsGolden(unittest.TestCase):
    def test_cagr(self):
        # 3 个交易日内 +8.9% → (1.089)^(252/3) - 1
        e = eq([1.0, 1.05, 1.089])
        expected = (1.089 / 1.0) ** (252 / 2) - 1
        self.assertAlmostEqual(cagr(e), expected, places=6)

    def test_sharpe(self):
        r = [0.10, -0.10, 0.10]
        e = eq([1.0, 1.1, 0.99, 1.089])
        import statistics
        expected = statistics.mean(r) / statistics.pstdev(r) * 252 ** 0.5
        self.assertAlmostEqual(sharpe(e), expected, places=6)

    def test_max_drawdown(self):
        e = eq([1.0, 1.1, 0.99, 1.089])
        # 峰值 1.1 → 谷 0.99 → 回撤 0.1
        self.assertAlmostEqual(max_drawdown(e), 0.1, places=10)

    def test_monthly_excess_t(self):
        # 3 个月末点：策略月收益 +10%/-10%/+10%，基准 +5%/-5%/+5%
        # → 超额差 d=[5%,-5%,5%]，t = 0.05/(0.07071/√3) ≈ 1.2247
        idx = pd.to_datetime(["2026-01-30", "2026-02-27", "2026-03-31", "2026-04-29"])
        es = pd.Series([1.0, 1.1, 0.99, 1.089], index=idx)
        eb = pd.Series([1.0, 1.05, 0.9975, 1.047375], index=idx)
        r = monthly_excess_t(es, eb)
        self.assertIsNotNone(r)
        self.assertEqual(r["n"], 3)
        # d = [5%, -5%, 5%] → mean = 1.6667%，sd(ddof=1) = 0.07071 → t = 0.4082
        self.assertAlmostEqual(r["mean_monthly_excess"], 0.05 / 3, places=8)
        self.assertAlmostEqual(r["t"], 0.40825, places=3)


class SummarizeGolden(unittest.TestCase):
    def test_blocks_and_excess(self):
        es = eq([1.0, 1.05, 1.089])
        eb = eq([1.0, 1.02, 1.03])
        out = summarize(es, eb)
        self.assertIn("strategy", out)
        self.assertIn("benchmark", out)
        self.assertAlmostEqual(out["excess_return"],
                               out["strategy"]["annual_return"] - out["benchmark"]["annual_return"],
                               places=8)

    def test_in_sample_split(self):
        es = eq([1.0, 1.05, 1.089, 1.02])
        out = summarize(es, None, in_sample_end="2026-01-06")
        self.assertIn("in_sample", out)
        self.assertIn("out_sample", out)
        self.assertEqual(len(out), 3)  # strategy + in + out


class LabdataIntegration(unittest.TestCase):
    def test_b1_pool_and_market(self):
        from tools.labdata import b1_pool, load_market_closes, load_universe
        pool = b1_pool()
        self.assertGreater(len(pool), 400)
        mc = load_market_closes("sh000905")
        self.assertIn("close", mc.columns)
        c, o, v, covered = load_universe(pool[:5], start="2026-06-01", end="2026-08-25")
        self.assertGreater(len(c), 30)          # 预热窗口内交易日
        self.assertLessEqual(len(covered), 5)
        self.assertIsNotNone(v)


if __name__ == "__main__":
    unittest.main()
