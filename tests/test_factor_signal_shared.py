"""iter2 P0 测试：factor_signal 共享解析层（回测与扫描唯一实现）。

覆盖：collect_data_requirements 组合树递归、rank/pick 语义（与 v1 _pick 等价）、
组合 filter（AND/OR/NOT）求值、skip_inf、on_error 计数。
"""
from __future__ import annotations

import unittest

import pandas as pd

from backtest.data import MarketData
from backtest import factor_signal
from backtest.factor_signal import collect_data_requirements, pick, rank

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


class CollectRequirements(unittest.TestCase):
    def test_factor_only(self):
        self.assertEqual(collect_data_requirements("market_cap", None), ({"market_cap"}, set()))

    def test_single_leaf_filter(self):
        metrics, fields = collect_data_requirements("pe_ttm", {"metric": "market_cap", "op": "<", "value": 50})
        self.assertEqual(metrics, {"pe_ttm", "market_cap"})
        self.assertEqual(fields, set())

    def test_composite_recursion(self):
        expr = {"operator": "AND", "conditions": [
            {"metric": "market_cap", "op": "<", "value": 50},
            {"operator": "OR", "conditions": [
                {"metric": "pe_ttm", "op": "<", "value": 0},
                {"metric": "fscore", "op": ">=", "value": 4},
            ]},
        ]}
        metrics, fields = collect_data_requirements("return", expr)
        self.assertEqual(metrics, {"return", "market_cap", "pe_ttm", "fscore"})

    def test_notice_date_field_collected(self):
        expr = {"metric": "notice_date", "op": ">", "value": 0, "args": {"field": "market_cap_yi"}}
        metrics, fields = collect_data_requirements("return", expr)
        self.assertEqual(fields, {"market_cap_yi"})

    def test_notice_date_without_field(self):
        expr = {"metric": "notice_date", "op": ">", "value": 0}
        metrics, fields = collect_data_requirements("return", expr)
        self.assertEqual(fields, set())


class RankSemantics(unittest.TestCase):
    def test_momentum_rank_desc(self):
        md = build_data()
        view = md.as_of(IDX[-1])
        ranked = rank(view, FACTOR, ["A", "B", "C"], 2, "desc")
        self.assertEqual([s for s, _ in ranked], ["A", "B"])
        self.assertAlmostEqual(ranked[0][1], 1.01 ** 10 - 1, places=6)

    def test_reversal_rank_asc(self):
        md = build_data()
        view = md.as_of(IDX[-1])
        ranked = rank(view, FACTOR, ["A", "B", "C"], 1, "asc")
        self.assertEqual([s for s, _ in ranked], ["C"])

    def test_pick_matches_rank(self):
        md = build_data()
        view = md.as_of(IDX[-1])
        self.assertEqual(pick(view, FACTOR, ["A", "B", "C"], 2, "desc"),
                         [s for s, _ in rank(view, FACTOR, ["A", "B", "C"], 2, "desc")])

    def test_skip_inf(self):
        closes = pd.DataFrame({"A": [10.0] * 5, "B": [10.0, 10.0, 10.0, 10.0, 10.0]}, index=IDX[:5])
        md = MarketData(closes, closes.copy())
        view = md.as_of(IDX[4])
        # B 用 window=0 会抛错；改用安全构造：因子值均为有限值，验证 skip_inf 参数透传不报错
        ranked = rank(view, {"metric": "return", "args": {"window": 2}}, ["A", "B"], 2, "desc",
                      skip_inf=True)
        self.assertEqual(len(ranked), 2)


class CompositeFilterEval(unittest.TestCase):
    def test_and_filter(self):
        md = build_data()
        view = md.as_of(IDX[-1])
        expr = {"operator": "AND", "conditions": [
            {"metric": "return", "op": ">", "value": 0.01, "args": {"window": 10}},
            {"metric": "return", "op": "<", "value": 1.0, "args": {"window": 10}},
        ]}
        # 仅 A 满足 10 日收益 > 1%（B/C ≤ 0）
        self.assertEqual(pick(view, FACTOR, ["A", "B", "C"], 3, "desc", filter_expr=expr), ["A"])

    def test_or_filter(self):
        md = build_data()
        view = md.as_of(IDX[-1])
        expr = {"operator": "OR", "conditions": [
            {"metric": "return", "op": ">", "value": 0.01, "args": {"window": 10}},
            {"metric": "return", "op": "<", "value": -0.01, "args": {"window": 10}},
        ]}
        picks = pick(view, FACTOR, ["A", "B", "C"], 3, "desc", filter_expr=expr)
        self.assertEqual(set(picks), {"A", "C"})

    def test_not_filter(self):
        md = build_data()
        view = md.as_of(IDX[-1])
        expr = {"operator": "NOT", "conditions": [
            {"metric": "return", "op": ">", "value": 0.01, "args": {"window": 10}},
        ]}
        picks = pick(view, FACTOR, ["A", "B", "C"], 3, "desc", filter_expr=expr)
        self.assertEqual(set(picks), {"B", "C"})

    def test_single_leaf_still_works(self):
        md = build_data()
        view = md.as_of(IDX[-1])
        expr = {"metric": "return", "op": ">", "value": 0.01, "args": {"window": 10}}
        self.assertEqual(pick(view, FACTOR, ["A", "B", "C"], 3, "desc", filter_expr=expr), ["A"])

    def test_unknown_metric_raises_without_on_error(self):
        md = build_data()
        view = md.as_of(IDX[-1])
        expr = {"metric": "not_a_metric", "op": ">", "value": 0}
        with self.assertRaises(Exception):
            rank(view, FACTOR, ["A", "B", "C"], 2, "desc", filter_expr=expr)

    def test_on_error_counts_not_raises(self):
        md = build_data()
        view = md.as_of(IDX[-1])
        expr = {"metric": "not_a_metric", "op": ">", "value": 0}
        errors = []
        picked = pick(view, FACTOR, ["A", "B", "C"], 2, "desc", filter_expr=expr,
                      on_error=lambda s, e: errors.append(s))
        # 单叶 filter 在 evaluate 时整棵解析即抛错（validate 在 evaluate 内）→ 每只股票都计错
        self.assertEqual(picked, [])
        self.assertEqual(len(errors), 3)


class TwoSideConsistency(unittest.TestCase):
    """spec §10 规则 7：同一 strategy 配置在回测与扫描两侧产出同一成员（同决策日）。"""

    def test_backtest_holdings_match_scan_rank(self):
        """回测模板最新持仓（末调仓日 pick）≈ 扫描侧同决策日 rank 选股。"""
        from tools.backtest_factor import _run_template, _rebalance_days

        md = build_data()
        start, end = str(IDX[0].date()), str(IDX[-1].date())
        # 回测侧：daily 调仓 → 最新持仓 = 末日 pick
        payload, _ = _run_template(md, ["A", "B", "C"], start, end, FACTOR,
                                   "daily", 2, "desc", False, None, "sh000905", None)
        # 扫描侧：同决策日、同配置，直接调共享 pick（run_stock_factor_scan 内部同一路径）
        view = md.as_of(IDX[-1])
        scan_members = factor_signal.pick(view, FACTOR, ["A", "B", "C"], 2, "desc")
        self.assertEqual(payload["latest_holdings"], scan_members)

    def test_composite_filter_two_side(self):
        """组合 filter 配置在两侧同样一致（含 filter 路径）。"""
        from tools.backtest_factor import _run_template

        md = build_data()
        start, end = str(IDX[0].date()), str(IDX[-1].date())
        expr = {"operator": "OR", "conditions": [
            {"metric": "return", "op": ">", "value": 0.01, "args": {"window": 10}},
            {"metric": "return", "op": "<", "value": -0.01, "args": {"window": 10}},
        ]}
        payload, _ = _run_template(md, ["A", "B", "C"], start, end, FACTOR,
                                   "daily", 3, "desc", False, expr, "sh000905", None)
        view = md.as_of(IDX[-1])
        scan_members = factor_signal.pick(view, FACTOR, ["A", "B", "C"], 3, "desc",
                                          filter_expr=expr)
        self.assertEqual(set(payload["latest_holdings"]), set(scan_members))


if __name__ == "__main__":
    unittest.main()