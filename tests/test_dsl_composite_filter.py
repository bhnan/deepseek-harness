"""iter2 P1 测试：filter 组合节点端到端（AND/OR/NOT 嵌套、单叶兼容、非法拒绝）。

走 _run_template（数据已装载、可注入构造池），组合 filter 与共享 rank 的选股语义。
"""
from __future__ import annotations

import unittest

import pandas as pd

from backtest.data import MarketData
from tools._util import ParamError
from tools.backtest_factor import _run_template

DAYS = 60
IDX = pd.bdate_range("2026-06-01", periods=DAYS)


def build_data():
    """4 只股票：A +2%/日、B +0.05%（10日 +0.5%）、C 平盘、D -1%；基准平盘。"""
    closes = pd.DataFrame({
        "A": [10.0 * (1.02 ** i) for i in range(DAYS)],
        "B": [10.0 * (1.0005 ** i) for i in range(DAYS)],
        "C": [10.0] * DAYS,
        "D": [10.0 * (0.99 ** i) for i in range(DAYS)],
    }, index=IDX)
    volumes = pd.DataFrame({s: [1e6] * DAYS for s in ("A", "B", "C", "D")}, index=IDX)
    mkt = pd.DataFrame({"sh000905": [10.0] * DAYS}, index=IDX)
    return MarketData(closes, closes.copy(), volumes=volumes, market_closes=mkt)


START, END = str(IDX[0].date()), str(IDX[-1].date())
FACTOR = {"metric": "return", "args": {"window": 10}}


class CompositeFilter(unittest.TestCase):
    def test_and_nested(self):
        # AND(return>1%, return<50%)：只有 A（+2%/日 → 10日 +21.9%）通过
        expr = {"operator": "AND", "conditions": [
            {"metric": "return", "op": ">", "value": 0.01, "args": {"window": 10}},
            {"metric": "return", "op": "<", "value": 0.5, "args": {"window": 10}},
        ]}
        payload, _ = _run_template(build_data(), ["A", "B", "C", "D"], START, END,
                                   FACTOR, "weekly", 2, "desc", False, expr,
                                   "sh000905", None)
        self.assertEqual(set(payload["latest_holdings"]), {"A"})

    def test_or_takes_union(self):
        # OR(return>10%, return<-5%)：A（+21.9%）与 D（-9.6%）通过，B/C 不通过
        expr = {"operator": "OR", "conditions": [
            {"metric": "return", "op": ">", "value": 0.10, "args": {"window": 10}},
            {"metric": "return", "op": "<", "value": -0.05, "args": {"window": 10}},
        ]}
        payload, _ = _run_template(build_data(), ["A", "B", "C", "D"], START, END,
                                   FACTOR, "weekly", 3, "desc", False, expr,
                                   "sh000905", None)
        self.assertEqual(set(payload["latest_holdings"]), {"A", "D"})

    def test_not_complement(self):
        # NOT(return > 1%)：B/C/D 通过（A 被排除）
        expr = {"operator": "NOT", "conditions": [
            {"metric": "return", "op": ">", "value": 0.01, "args": {"window": 10}},
        ]}
        payload, _ = _run_template(build_data(), ["A", "B", "C", "D"], START, END,
                                   FACTOR, "weekly", 3, "desc", False, expr,
                                   "sh000905", None)
        self.assertNotIn("A", payload["latest_holdings"])

    def test_three_level_nested(self):
        # AND(OR(return>10%, return<-5%), NOT(return==0)) → A/D
        expr = {"operator": "AND", "conditions": [
            {"operator": "OR", "conditions": [
                {"metric": "return", "op": ">", "value": 0.10, "args": {"window": 10}},
                {"metric": "return", "op": "<", "value": -0.05, "args": {"window": 10}},
            ]},
            {"operator": "NOT", "conditions": [
                {"metric": "return", "op": "==", "value": 0.0, "args": {"window": 10}},
            ]},
        ]}
        payload, _ = _run_template(build_data(), ["A", "B", "C", "D"], START, END,
                                   FACTOR, "weekly", 3, "desc", False, expr,
                                   "sh000905", None)
        self.assertEqual(set(payload["latest_holdings"]), {"A", "D"})

    def test_single_leaf_still_works(self):
        expr = {"metric": "return", "op": ">", "value": 0.01, "args": {"window": 10}}
        payload, _ = _run_template(build_data(), ["A", "B", "C", "D"], START, END,
                                   FACTOR, "weekly", 2, "desc", False, expr,
                                   "sh000905", None)
        self.assertEqual(set(payload["latest_holdings"]), {"A"})


class InvalidFilter(unittest.TestCase):
    def test_unknown_metric_rejected(self):
        from tools.backtest_factor import run_backtest
        with self.assertRaises(ParamError) as ctx:
            run_backtest(FACTOR, start="2026-06-01", end="2026-08-28",
                         filter_expr={"metric": "not_a_metric", "op": ">", "value": 0})
        self.assertIn("bad_filter", str(ctx.exception))

    def test_bad_operator_rejected(self):
        from tools.backtest_factor import run_backtest
        with self.assertRaises(ParamError):
            run_backtest(FACTOR, start="2026-06-01", end="2026-08-28",
                         filter_expr={"metric": "return", "op": "??", "value": 0,
                                      "args": {"window": 10}})

    def test_composite_with_bad_leaf_rejected(self):
        from tools.backtest_factor import run_backtest
        expr = {"operator": "AND", "conditions": [
            {"metric": "return", "op": ">", "value": 0, "args": {"window": 10}},
            {"metric": "bogus", "op": "<", "value": 1},
        ]}
        with self.assertRaises(ParamError):
            run_backtest(FACTOR, start="2026-06-01", end="2026-08-28", filter_expr=expr)


if __name__ == "__main__":
    unittest.main()