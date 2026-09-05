"""iter2 P4 测试：策略侧绑定（组合创建 → idea.linked_strategies 反向更新）。

用临时 LAB_ROOT 构造 strategy/idea 文件，验证绑定写入逻辑，不污染真实 lab。
"""
from __future__ import annotations

import json
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from tools import portfolio


def _make_lab(tmp: Path, strategy_id="st_test_1", idea_id="idea_test_1") -> None:
    st_dir = tmp / "strategies" / strategy_id / "versions" / "v001"
    st_dir.mkdir(parents=True)
    (st_dir / "strategy.json").write_text(json.dumps({
        "id": strategy_id, "idea_id": idea_id, "signal_id": "signal_test_1",
        "factor_signal": {"metric": "pe_ttm", "args": {}},
    }, ensure_ascii=False), encoding="utf-8")
    (tmp / "ideas").mkdir()
    (tmp / "ideas" / f"{idea_id}.json").write_text(json.dumps({
        "id": idea_id, "title": "T", "status": "testing",
        "linked_strategies": [],
    }, ensure_ascii=False), encoding="utf-8")


class LinkStrategyToIdea(unittest.TestCase):
    def test_links_and_appends(self):
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            _make_lab(tmp)
            with mock.patch.object(portfolio, "LAB_ROOT", tmp):
                out = portfolio._link_strategy_to_idea("st_test_1", "comp_1")
            self.assertEqual(out, {"idea_id": "idea_test_1",
                                   "strategy_id": "st_test_1",
                                   "composition_id": "comp_1"})
            idea = json.loads((tmp / "ideas" / "idea_test_1.json").read_text(encoding="utf-8"))
            self.assertEqual(idea["linked_strategies"],
                             [{"id": "st_test_1", "status": "active", "composition_id": "comp_1"}])

    def test_updates_existing_entry(self):
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            _make_lab(tmp)
            idea_path = tmp / "ideas" / "idea_test_1.json"
            idea = json.loads(idea_path.read_text(encoding="utf-8"))
            idea["linked_strategies"] = [{"id": "st_test_1", "status": "active",
                                          "composition_id": "old_comp"}]
            idea_path.write_text(json.dumps(idea, ensure_ascii=False), encoding="utf-8")
            with mock.patch.object(portfolio, "LAB_ROOT", tmp):
                portfolio._link_strategy_to_idea("st_test_1", "new_comp")
            idea = json.loads(idea_path.read_text(encoding="utf-8"))
            # 条目被更新而非重复追加
            self.assertEqual(len(idea["linked_strategies"]), 1)
            self.assertEqual(idea["linked_strategies"][0]["composition_id"], "new_comp")

    def test_missing_strategy_returns_none(self):
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            _make_lab(tmp)
            with mock.patch.object(portfolio, "LAB_ROOT", tmp):
                self.assertIsNone(portfolio._link_strategy_to_idea("no-such", "x"))

    def test_missing_idea_returns_none(self):
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            # strategy 指向不存在的 idea（不创建 idea 文件）
            st_dir = tmp / "strategies" / "st_test_1" / "versions" / "v001"
            st_dir.mkdir(parents=True)
            (st_dir / "strategy.json").write_text(json.dumps({
                "id": "st_test_1", "idea_id": "idea_ghost",
            }), encoding="utf-8")
            with mock.patch.object(portfolio, "LAB_ROOT", tmp):
                self.assertIsNone(portfolio._link_strategy_to_idea("st_test_1", "x"))

    def test_no_idea_id_returns_none(self):
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            st_dir = tmp / "strategies" / "st_noidea" / "versions" / "v001"
            st_dir.mkdir(parents=True)
            (st_dir / "strategy.json").write_text(json.dumps({"id": "st_noidea"}),
                                                  encoding="utf-8")
            with mock.patch.object(portfolio, "LAB_ROOT", tmp):
                self.assertIsNone(portfolio._link_strategy_to_idea("st_noidea", "x"))


if __name__ == "__main__":
    unittest.main()