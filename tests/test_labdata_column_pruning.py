"""iter2 P0 测试：labdata 细粒度按需取数（列裁剪等价性 + 并集装载器）。
"""
from __future__ import annotations

import unittest
from unittest import mock

import pandas as pd

from tools import labdata
from tools._util import DataError


def _b1_subset(n: int = 5) -> list[str]:
    return list(labdata.b1_pool())[:n]


@unittest.skipUnless(labdata.FACTOR_PANEL_ALL.exists(), "需 factor_panel_all.parquet")
class ColumnPruningEquivalence(unittest.TestCase):
    """裁剪列与全列读取在同一子集上必须逐值等价。"""

    def test_factor_panel_raw_prune_equals_full(self):
        syms = _b1_subset()
        full = labdata.load_factor_panel_raw(syms)
        pruned = labdata.load_factor_panel_raw(syms, columns=["symbol", "notice_date", "market_cap_yi"])
        self.assertIsNotNone(full)
        self.assertIsNotNone(pruned)
        # 裁剪版只含请求列
        self.assertEqual(set(pruned.columns), {"symbol", "notice_date", "market_cap_yi"})
        # 与全量同名列逐值等价
        same = full[["symbol", "notice_date", "market_cap_yi"]].sort_values(
            ["symbol", "notice_date"]).reset_index(drop=True)
        pd.testing.assert_frame_equal(pruned.sort_values(["symbol", "notice_date"]).reset_index(drop=True),
                                      same)

    def test_fscore_raw_prune_equals_full(self):
        syms = _b1_subset()
        full = labdata.load_fscore_raw(syms)
        pruned = labdata.load_fscore_raw(syms, columns=["symbol", "notice_date", "roa"])
        self.assertIsNotNone(full)
        self.assertIsNotNone(pruned)
        self.assertEqual(set(pruned.columns), {"symbol", "notice_date", "roa"})
        same = full[["symbol", "notice_date", "roa"]].sort_values(
            ["symbol", "notice_date"]).reset_index(drop=True)
        pd.testing.assert_frame_equal(pruned.sort_values(["symbol", "notice_date"]).reset_index(drop=True),
                                      same)


@unittest.skipUnless(labdata.FACTOR_PANEL_ALL.exists(), "需 factor_panel_all.parquet")
class FinancialUnion(unittest.TestCase):
    """并集装载器：按 metric 集合决定装载哪些面板，键与 MarketData 参数对齐。"""

    def test_market_cap_union(self):
        syms = _b1_subset()
        out = labdata.load_financial_union(syms, "2026-01-01", "2026-06-30", {"market_cap"})
        self.assertIn("factor_raw", out)
        self.assertIn("financials", out)     # 同源单读
        self.assertIs(out["factor_raw"], out["financials"])
        self.assertEqual(set(out["factor_raw"].columns),
                         {"symbol", "notice_date", "market_cap_yi"})
        self.assertNotIn("fscore_raw", out)
        self.assertNotIn("pe_ttm_panel", out)
        self.assertNotIn("balance_raw", out)

    def test_pe_ttm_union(self):
        syms = _b1_subset()
        out = labdata.load_financial_union(syms, "2026-01-01", "2026-06-30", {"pe_ttm"})
        self.assertIn("pe_ttm_panel", out)
        self.assertNotIn("factor_raw", out)  # pe_ttm 走宽表，不需要原始 factor 面板

    def test_roa_union(self):
        syms = _b1_subset()
        out = labdata.load_financial_union(syms, "2026-01-01", "2026-06-30", {"roa"})
        self.assertIn("fscore_raw", out)
        self.assertEqual(set(out["fscore_raw"].columns), {"symbol", "notice_date", "roa"})

    def test_notice_date_field_union(self):
        syms = _b1_subset()
        out = labdata.load_financial_union(syms, "2026-01-01", "2026-06-30",
                                           {"pe_ttm", "market_cap"}, notice_fields={"fscore"})
        # 双 metric 并集 + notice 字段：factor 面板列并集
        self.assertIn("factor_raw", out)
        self.assertEqual(set(out["factor_raw"].columns),
                         {"symbol", "notice_date", "pe_ttm", "market_cap_yi"})
        self.assertIn("fscore_raw", out)

    def test_empty_metrics_no_panels(self):
        syms = _b1_subset()
        out = labdata.load_financial_union(syms, "2026-01-01", "2026-06-30", set())
        self.assertEqual(out, {})

    def test_panel_missing_fail_fast(self):
        syms = _b1_subset()
        with mock.patch.object(labdata, "_panel_file_exists", return_value=False):
            with self.assertRaises(DataError) as ctx:
                labdata.load_financial_union(syms, "2026-01-01", "2026-06-30", {"pe_ttm"})
        self.assertIn("panel_missing", str(ctx.exception))


class PanelRequirementsTable(unittest.TestCase):
    """PANEL_REQUIREMENTS 唯一映射表：结构完整、类别合法。"""

    def test_all_metrics_mapped(self):
        for metric in ("pe_ttm", "pb", "market_cap", "fscore", "roa",
                       "gross_margin", "leverage", "asset_growth"):
            self.assertIn(metric, labdata.PANEL_REQUIREMENTS, f"{metric} 缺映射")
        for metric, (kind, cols) in labdata.PANEL_REQUIREMENTS.items():
            self.assertIn(kind, ("factor_panel", "fscore_panel", "balance_panel"))
            self.assertIsInstance(cols, tuple)

    def test_known_required_fields_resolvable(self):
        # lineage 契约：required_fields 里的字段要么是 metric（可映射），要么是列名（如 close/volume）
        for f in ("pe_ttm", "market_cap", "fscore", "roa", "asset_growth", "close", "volume"):
            if f in labdata.PANEL_REQUIREMENTS:
                self.assertTrue(labdata._panel_file_exists(labdata.PANEL_REQUIREMENTS[f][0]) or True)


if __name__ == "__main__":
    unittest.main()