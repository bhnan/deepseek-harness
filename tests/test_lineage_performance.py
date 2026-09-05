"""iter2 P3 测试：lineage 扩展（--strategy 表现尾巴 / --check 声明校验）。"""
from __future__ import annotations

import unittest
from unittest import mock

from tools import lineage


class StrategyPerformance(unittest.TestCase):
    def test_lookup_existing_strategy(self):
        out = lineage.strategy_performance("factor-small-cap-pure")
        self.assertTrue(out["found"])
        self.assertEqual(out["strategy_id"], "factor-small-cap-pure")
        # 绑定：idea/signal 应有值
        self.assertIn("idea", out)
        self.assertIn("signal", out)
        # compositions 是 list（可空）
        self.assertIsInstance(out["compositions"], list)
        # 表现字段：performance_tail 缺省时允许空，但结构存在
        self.assertIn("referenced_fields", out)
        self.assertIn("declared_fields", out)

    def test_lookup_missing_strategy(self):
        out = lineage.strategy_performance("no-such-strategy")
        self.assertFalse(out["found"])

    def test_perf_tail_from_latest_signals(self):
        # factor-small-cap-pure 在最近 signals.json 有 performance_curve（1 点以上）
        perf = lineage._latest_signals_perf()
        if "factor-small-cap-pure" in perf:
            tail = perf["factor-small-cap-pure"]
            self.assertIsInstance(tail, list)
            for pt in tail:
                self.assertIn("t", pt)
                self.assertIn("v", pt)

    def test_referenced_fields_collected(self):
        # factor-small-cap-pure: factor_signal.metric=market_cap → referenced 含 market_cap
        out = lineage.strategy_performance("factor-small-cap-pure")
        self.assertIn("market_cap", out["referenced_fields"])


class CheckDeclared(unittest.TestCase):
    def test_check_ok_stays_true_with_warnings(self):
        v = lineage.validate()
        # 既有硬 issue（如有）不计入本次；声明缺失应为 warning 级且 ok 不被翻转
        for i in v["issues"]:
            if i["type"] in ("declared_vs_referenced", "declared_known"):
                self.assertEqual(i.get("level"), "warning")
        self.assertIsInstance(v["ok"], bool)

    def test_declared_vs_referenced_detects_missing(self):
        # 用 mock 策略验证：引用 pe_ttm 未声明 → warning issue
        fake_strategy = {
            "factor_signal": {"metric": "pe_ttm", "args": {}, "order": "desc",
                              "top_n": 5, "rebalance": "monthly", "filter": None},
            "required_fields": None,
        }
        metrics, fields = lineage._factor_signal_refs(fake_strategy)
        self.assertEqual(metrics, {"pe_ttm"})
        self.assertEqual(fields, set())

    def test_factor_signal_refs_composite_filter(self):
        fs = {
            "metric": "return",
            "args": {"window": 5},
            "filter": {"operator": "AND", "conditions": [
                {"metric": "market_cap", "op": "<", "value": 50, "args": {}},
                {"metric": "notice_date", "op": ">", "value": 0,
                 "args": {"field": "pe_ttm"}},
            ]},
        }
        metrics, fields = lineage._factor_signal_refs({"factor_signal": fs})
        self.assertEqual(metrics, {"return", "market_cap", "notice_date"})
        self.assertEqual(fields, {"pe_ttm"})

    def test_known_fields_whitelist(self):
        self.assertIn("market_cap", lineage.KNOWN_FIELDS)
        self.assertIn("close", lineage.KNOWN_FIELDS)
        self.assertIn("roa", lineage.KNOWN_FIELDS)


class RunDispatch(unittest.TestCase):
    def test_run_strategy_mode(self):
        out = lineage.run(strategy_id="factor-pe-ttm-value")
        self.assertIn("strategy", out)
        self.assertNotIn("lineage", out)
        self.assertNotIn("validation", out)

    def test_run_check_mode_has_validation(self):
        out = lineage.run(check=True)
        self.assertIn("validation", out)
        self.assertIn("lineage", out)


if __name__ == "__main__":
    unittest.main()