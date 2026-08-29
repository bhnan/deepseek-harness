"""T1 新因子原语已知答案测试（volatility/high_gap/pos_ratio/volume_ratio/beta/resid_momentum）。

构造序列手算断言；同时验证 factor_value 的叶子校验与 NaN 语义。
"""
import unittest

import pandas as pd

from backtest.data import MarketData
from backtest.dsl import DSLValidationError, factor_value

D = [pd.Timestamp(f"2026-04-{d:02d}") for d in range(1, 13)]  # 12 个交易日


def closes_frame(values, col="X"):
    return pd.DataFrame({col: values}, index=D[:len(values)])


class VolatilityTest(unittest.TestCase):
    def test_constant_returns_zero_std(self):
        # 每日 +10% → 收益标准差 = 0
        data = MarketData(closes_frame([100.0, 110.0, 121.0, 133.1]))
        v = factor_value({"metric": "volatility", "args": {"window": 3}},
                         data.as_of(D[3]), "X")
        self.assertAlmostEqual(v, 0.0, places=10)

    def test_mixed(self):
        # 收益: +10%, -10%, +10% → 总体标准差 ddof=0
        data = MarketData(closes_frame([100.0, 110.0, 99.0, 108.9]))
        v = factor_value({"metric": "volatility", "args": {"window": 3}},
                         data.as_of(D[3]), "X")
        import statistics
        expected = statistics.pstdev([0.10, -0.10, 0.10])
        self.assertAlmostEqual(v, expected, places=10)


class HighGapTest(unittest.TestCase):
    def test_at_high(self):
        data = MarketData(closes_frame([100.0, 110.0, 121.0, 133.1]))
        v = factor_value({"metric": "high_gap", "args": {"window": 4}},
                         data.as_of(D[3]), "X")
        self.assertAlmostEqual(v, 0.0, places=10)

    def test_below_high(self):
        # [100, 90, 80]: 高点 100 → gap = 80/100 - 1 = -0.2
        data = MarketData(closes_frame([100.0, 90.0, 80.0]))
        v = factor_value({"metric": "high_gap", "args": {"window": 3}},
                         data.as_of(D[2]), "X")
        self.assertAlmostEqual(v, -0.2, places=10)


class PosRatioTest(unittest.TestCase):
    def test_two_thirds(self):
        # 收益: +10%, -10%, +10% → 正收益 2/3
        data = MarketData(closes_frame([100.0, 110.0, 99.0, 108.9]))
        v = factor_value({"metric": "pos_ratio", "args": {"window": 3}},
                         data.as_of(D[3]), "X")
        self.assertAlmostEqual(v, 2 / 3, places=10)

    def test_all_up(self):
        data = MarketData(closes_frame([100.0, 110.0, 121.0, 133.1]))
        v = factor_value({"metric": "pos_ratio", "args": {"window": 3}},
                         data.as_of(D[3]), "X")
        self.assertAlmostEqual(v, 1.0, places=10)


class VolumeRatioTest(unittest.TestCase):
    def test_double_volume(self):
        # 8 日量: 6×100 + 200 + 400 → 近2日均 300 / 全8日均 150 = 2.0
        vols = pd.DataFrame({"X": [100, 100, 100, 100, 100, 100, 200, 400]}, index=D[:8])
        closes = pd.DataFrame({"X": [10.0] * 8}, index=D[:8])
        data = MarketData(closes, volumes=vols)
        v = factor_value({"metric": "volume_ratio", "args": {"window": 2}},
                         data.as_of(D[7]), "X")
        self.assertAlmostEqual(v, 2.0, places=10)

    def test_no_volumes_loaded(self):
        data = MarketData(closes_frame([10.0] * 8))
        v = factor_value({"metric": "volume_ratio", "args": {"window": 2}},
                         data.as_of(D[7]), "X")
        self.assertTrue(v != v)  # NaN


class BetaResidualTest(unittest.TestCase):
    def setUp(self):
        # 市场日收益: +10%, -10%, +10%；个股 = 2×市场 → beta=2，残差动量=0
        self.mkt = pd.DataFrame({"sh000905": [100.0, 110.0, 99.0, 108.9]}, index=D[:4])
        self.data = MarketData(closes_frame([100.0, 120.0, 96.0, 115.2]),
                               market_closes=self.mkt)

    def test_beta_exact(self):
        v = factor_value({"metric": "beta", "args": {"window": 3}},
                         self.data.as_of(D[3]), "X")
        self.assertAlmostEqual(v, 2.0, places=8)

    def test_resid_momentum_zero_when_pure_beta(self):
        v = factor_value({"metric": "resid_momentum", "args": {"window": 3}},
                          self.data.as_of(D[3]), "X")
        self.assertAlmostEqual(v, 0.0, places=8)

    def test_no_market_loaded(self):
        data = MarketData(closes_frame([100.0, 120.0, 96.0, 115.2]))
        v = factor_value({"metric": "beta", "args": {"window": 3}},
                         data.as_of(D[3]), "X")
        self.assertTrue(v != v)  # NaN


class FactorValueGuards(unittest.TestCase):
    def test_rejects_combined_expression(self):
        data = MarketData(closes_frame([10.0, 11.0]))
        with self.assertRaises(DSLValidationError):
            factor_value({"operator": "AND", "conditions": []}, data.as_of(D[1]), "X")

    def test_rejects_unknown_metric(self):
        data = MarketData(closes_frame([10.0, 11.0]))
        with self.assertRaises(DSLValidationError):
            factor_value({"metric": "nope", "args": {}}, data.as_of(D[1]), "X")

    def test_rejects_negative_window(self):
        data = MarketData(closes_frame([10.0, 11.0]))
        with self.assertRaises(DSLValidationError):
            factor_value({"metric": "return", "args": {"window": -5}}, data.as_of(D[1]), "X")

    def test_insufficient_history_nan(self):
        data = MarketData(closes_frame([10.0, 11.0]))
        v = factor_value({"metric": "volatility", "args": {"window": 5}},
                         data.as_of(D[1]), "X")
        self.assertTrue(v != v)  # NaN


if __name__ == "__main__":
    unittest.main()
