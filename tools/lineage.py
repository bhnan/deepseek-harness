"""Idea → Signal → Strategy → Composition 关联链路：派生 + 一致性校验。

设计原则：各生命周期文件的原生键（signal.idea_id、strategy.idea_id/signal_id/
composition_id、composition.definition.strategy_id）是唯一事实来源；本模块只做
派生（聚合出每个 idea 的完整链路）与校验（孤儿节点/断链/注册表漂移），不引入
第二份需要手工维护的关联表。
"""
from __future__ import annotations

import json
from pathlib import Path

LAB_ROOT = Path(__file__).resolve().parent.parent / "lab"
DATA_ROOT = Path(__file__).resolve().parent.parent / "data"


def _read_json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def _latest_signal(signal_dir: Path) -> dict | None:
    """取某 signal 的最新版本文件（vNNN.json 取最大版本号）。"""
    if not signal_dir.is_dir():
        return None
    versions = sorted(
        (f for f in signal_dir.glob("v*.json") if f.is_file()),
        key=lambda p: p.name,
    )
    for p in reversed(versions):
        d = _read_json(p)
        if d:
            return d
    return None


def _collect() -> dict:
    ideas = {}
    for p in sorted((LAB_ROOT / "ideas").glob("idea_*.json")):
        d = _read_json(p)
        if d:
            ideas[d["id"]] = d
    signals = {}
    sdir = LAB_ROOT / "signals"
    if sdir.is_dir():
        for entry in sorted(sdir.iterdir()):
            if entry.is_dir() and entry.name.startswith("signal_"):
                d = _latest_signal(entry)
                if d:
                    signals[d["id"]] = d
    strategies = {}
    stroot = LAB_ROOT / "strategies"
    registered = []
    idx = _read_json(stroot / "index.json") or {}
    registered = idx.get("strategies", [])
    if stroot.is_dir():
        for entry in sorted(stroot.iterdir()):
            if not entry.is_dir() or entry.name.startswith("strategy_"):
                continue
            vdir = entry / "versions"
            if vdir.is_dir():
                versions = sorted(d.name for d in vdir.iterdir() if d.is_dir())
                p = vdir / versions[-1] / "strategy.json" if versions else None
            else:
                p = entry / "v001" / "strategy.json"
            d = _read_json(p) if p else None
            if d:
                d = dict(d)
                d["_registered"] = entry.name in registered
                d["_dir"] = entry.name
                strategies[entry.name] = d
    compositions = {}
    cdir = DATA_ROOT / "portfolio" / "compositions"
    if cdir.is_dir():
        for p in sorted(cdir.glob("*.json")):
            d = _read_json(p)
            if d:
                compositions[d.get("definition", {}).get("id", p.stem)] = d
    return {"ideas": ideas, "signals": signals, "strategies": strategies,
            "compositions": compositions, "registered": registered}


def derive(idea_id: str | None = None) -> dict:
    """派生全链路；idea_id 给定时只输出该 idea 的链路。"""
    c = _collect()
    strategies_by_signal: dict[str, list[str]] = {}
    strategies_by_idea: dict[str, list[str]] = {}
    for sid, s in c["strategies"].items():
        if s.get("signal_id"):
            strategies_by_signal.setdefault(s["signal_id"], []).append(sid)
        if s.get("idea_id"):
            strategies_by_idea.setdefault(s["idea_id"], []).append(sid)
    signals_by_idea: dict[str, list[str]] = {}
    for sig_id, sig in c["signals"].items():
        if sig.get("idea_id"):
            signals_by_idea.setdefault(sig["idea_id"], []).append(sig_id)
    compositions_by_strategy: dict[str, list[str]] = {}
    for cid, comp in c["compositions"].items():
        sid = comp.get("definition", {}).get("strategy_id")
        if sid:
            compositions_by_strategy.setdefault(sid, []).append(cid)

    ids = [idea_id] if idea_id else sorted(c["ideas"])
    lineage = {}
    for iid in ids:
        idea = c["ideas"].get(iid)
        chain_signals = []
        for sig_id in sorted(signals_by_idea.get(iid, [])):
            sig = c["signals"][sig_id]
            chain_strategies = []
            for st_id in sorted(set(strategies_by_signal.get(sig_id, [])
                                    + strategies_by_idea.get(iid, []))):
                st = c["strategies"][st_id]
                chain_strategies.append({
                    "strategy_id": st_id,
                    "registered": st["_registered"],
                    "status": ("deregistered" if not st["_registered"]
                               else ("disabled" if not (st.get("scan_config") or {}).get("enabled", True)
                                     else "active")),
                    "compositions": [
                        {"composition_id": cid,
                         "status": c["compositions"][cid].get("status")}
                        for cid in sorted(compositions_by_strategy.get(st_id, []))
                    ],
                })
            chain_signals.append({
                "signal_id": sig_id,
                "name": sig.get("name"),
                "frequency": sig.get("frequency"),
                "strategies": chain_strategies,
            })
        lineage[iid] = {
            "title": (idea or {}).get("title"),
            "status": (idea or {}).get("status"),
            "signals": chain_signals,
        }
    return {"lineage": lineage}


def validate() -> dict:
    """一致性校验：孤儿节点、断链、反向索引漂移、注册表漂移。"""
    c = _collect()
    issues = []
    for sig_id, sig in c["signals"].items():
        if sig.get("idea_id") and sig["idea_id"] not in c["ideas"]:
            issues.append({"type": "orphan_signal", "id": sig_id,
                           "detail": f"idea_id={sig['idea_id']} 不存在"})
    for st_id, st in c["strategies"].items():
        if st.get("idea_id") and st["idea_id"] not in c["ideas"]:
            issues.append({"type": "orphan_strategy", "id": st_id,
                           "detail": f"idea_id={st['idea_id']} 不存在"})
        if st.get("signal_id") and st["signal_id"] not in c["signals"]:
            issues.append({"type": "broken_strategy_signal", "id": st_id,
                           "detail": f"signal_id={st['signal_id']} 不存在"})
        if st["_registered"] and not (st.get("scan_config") or {}).get("enabled", True):
            issues.append({"type": "registered_but_disabled", "id": st_id,
                           "detail": "注册表中存在但 enabled=false"})
        if not st["_registered"] and (st.get("scan_config") or {}).get("enabled", True):
            issues.append({"type": "unregistered_but_enabled", "id": st_id,
                           "detail": "enabled=true 但未注册（不会被扫描）"})
    for cid, comp in c["compositions"].items():
        sid = comp.get("definition", {}).get("strategy_id")
        if sid and sid not in c["strategies"]:
            issues.append({"type": "orphan_composition", "id": cid,
                           "detail": f"strategy_id={sid} 不存在"})
    # 反向索引漂移：idea.linked_* 与派生结果对照
    strategies_by_signal: dict[str, list[str]] = {}
    for sid, s in c["strategies"].items():
        if s.get("signal_id"):
            strategies_by_signal.setdefault(s["signal_id"], []).append(sid)
    for iid, idea in c["ideas"].items():
        linked = {e["id"] for e in (idea.get("linked_signals") or []) if isinstance(e, dict) and e.get("id")}
        derived = {sid for sid, sig in c["signals"].items() if sig.get("idea_id") == iid}
        if linked != derived:
            issues.append({"type": "drift_idea_linked_signals", "id": iid,
                           "detail": f"linked={sorted(linked)} vs derived={sorted(derived)}"})
    return {"ok": not issues, "issues": issues}


def run(idea_id: str | None = None, check: bool = False) -> dict:
    out: dict = {}
    if check or not idea_id:
        out["validation"] = validate()
    out.update(derive(idea_id))
    return out
