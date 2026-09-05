"""Idea → Signal → Strategy → Composition 关联链路：派生 + 一致性校验。

设计原则：各生命周期文件的原生键（signal.idea_id、strategy.idea_id/signal_id/
composition_id、composition.definition.strategy_id）是唯一事实来源；本模块只做
派生（聚合出每个 idea 的完整链路）与校验（孤儿节点/断链/注册表漂移），不引入
第二份需要手工维护的关联表。

iter2 P3 扩展：
  - strategy_performance(strategy_id)：横向检索 + 两侧表现尾巴
  - derive 输出链路附近期表现（data/signals/<最近数据日>/signals.json）
  - validate 新增 declared_vs_referenced / declared_known
"""
from __future__ import annotations

import json
from pathlib import Path

LAB_ROOT = Path(__file__).resolve().parent.parent / "lab"
DATA_ROOT = Path(__file__).resolve().parent.parent / "data"

# 可声明的数据字段白名单（declared_known 值域检查；含面板 metric 与价格/量字段）
KNOWN_FIELDS = {
    "close", "open", "volume", "amount", "high", "low",
    "pe_ttm", "pb", "market_cap", "fscore", "roa", "gross_margin", "leverage",
    "asset_growth", "notice_date",
}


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


def _latest_signals_perf() -> dict[str, list[dict]]:
    """最近数据日 signals.json 的各策略 performance_curve（尾部），缺省返回 {}。

    结构：{strategy_id: [{t, v}, ...]}（最近 10 点）。
    """
    sdir = DATA_ROOT / "signals"
    if not sdir.is_dir():
        return {}
    days = sorted(d.name for d in sdir.iterdir() if d.is_dir())
    if not days:
        return {}
    p = sdir / days[-1] / "signals.json"
    d = _read_json(p)
    if not d:
        return {}
    strategies = (d.get("data") or {}).get("strategies") or d.get("strategies") or []
    out: dict[str, list[dict]] = {}
    for s in strategies:
        sid = s.get("strategy_id")
        if not sid:
            continue
        pc = ((s.get("derived") or {}).get("performance_curve") or [])[-10:]
        if pc:
            out[sid] = pc
    return out


def _factor_signal_refs(strategy: dict) -> tuple[set[str], set[str]]:
    """策略 factor/filter 引用的字段集（迭代2：声明校验用）。

    返回 (metrics, notice_fields)：从 strategy.factor_signal 递归收集
    factor.metric + filter 叶子 metric（含 notice_date 的 args.field）。
    """
    fs = strategy.get("factor_signal") or {}
    metrics: set[str] = set()
    fields: set[str] = set()

    def _collect_leaf(e: dict) -> None:
        if not isinstance(e, dict):
            return
        if "operator" in e:
            for c in (e.get("conditions") or []):
                _collect_leaf(c)
        elif isinstance(e.get("metric"), str):
            metrics.add(e["metric"])
            if e["metric"] == "notice_date":
                f = (e.get("args") or {}).get("field")
                if isinstance(f, str):
                    fields.add(f)

    m = fs.get("metric")
    if isinstance(m, str):
        metrics.add(m)
    _collect_leaf(fs.get("filter"))
    return metrics, fields


def strategy_performance(strategy_id: str) -> dict:
    """横向检索单个策略：绑定（idea/signal/compositions）+ 两侧近期表现。

    表现来源（只读，不伪造）：
      signal 侧：data/signals/<最近数据日>/signals.json derived.performance_curve 尾部
      composition 侧：data/portfolio/compositions/<id>.json nav_history 尾部 + status
    """
    c = _collect()
    st = c["strategies"].get(strategy_id)
    if not st:
        return {"strategy_id": strategy_id, "found": False}
    out: dict = {
        "strategy_id": strategy_id,
        "found": True,
        "registered": st["_registered"],
        "status": ("deregistered" if not st["_registered"]
                   else ("disabled" if not (st.get("scan_config") or {}).get("enabled", True)
                         else "active")),
    }
    idea_id = st.get("idea_id")
    signal_id = st.get("signal_id")
    if idea_id:
        idea = c["ideas"].get(idea_id)
        if idea:
            out["idea"] = {"idea_id": idea_id, "title": idea.get("title"),
                           "status": idea.get("status")}
    if signal_id:
        sig = c["signals"].get(signal_id)
        if sig:
            out["signal"] = {"signal_id": signal_id, "name": sig.get("name"),
                             "frequency": sig.get("frequency"),
                             "expression": sig.get("expression") or sig.get("dsl")}
    comps = []
    for cid, comp in c["compositions"].items():
        if comp.get("definition", {}).get("strategy_id") == strategy_id:
            nav = (comp.get("nav_history") or [])[-10:]
            comps.append({
                "composition_id": cid,
                "status": comp.get("status"),
                "nav_tail": nav,
                "nav_last": (nav[-1].get("nav") if nav else None),
            })
    out["compositions"] = comps
    # 近期表现：signal 侧 performance_curve 尾部
    perf = _latest_signals_perf().get(strategy_id)
    if perf:
        out["performance_tail"] = perf
    # 数据需求声明（declared_vs_referenced 校验依据）
    metrics, fields = _factor_signal_refs(st)
    out["referenced_fields"] = sorted(metrics | fields)
    out["declared_fields"] = sorted(st.get("required_fields") or [])
    return out


def derive(idea_id: str | None = None) -> dict:
    """派生全链路；idea_id 给定时只输出该 idea 的链路。"""
    c = _collect()
    perf_by_signal: dict[str, list[dict]] = {}
    # 最近 signals.json 的表现按 signal_id 关联（strategies 里带 signal_id）
    sp = _latest_signals_perf()
    st_by_signal: dict[str, str] = {}
    for sid, s in c["strategies"].items():
        if s.get("signal_id") and sid in sp:
            perf_by_signal.setdefault(s["signal_id"], []).extend(sp[sid])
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
                "performance_tail": perf_by_signal.get(sig_id, []),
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
    # iter2 P3：数据需求声明校验（declared_vs_referenced / declared_known）
    for st_id, st in c["strategies"].items():
        declared = set(st.get("required_fields") or [])
        metrics, fields = _factor_signal_refs(st)
        referenced = metrics | fields
        # 引用但未声明（仅对"声明缺失即可能漏装载"的字段报；close/volume 等价格字段
        # 不在 PANEL_REQUIREMENTS，由 load_universe 常备，不强制声明）
        panel_metrics = {"pe_ttm", "pb", "market_cap", "fscore", "roa",
                         "gross_margin", "leverage", "asset_growth"}
        missing = sorted(m for m in referenced if m in panel_metrics and m not in declared)
        if missing:
            # 声明缺失：缺省按 factor∪filter 自动推导即可跑，属提示项（warning 级，
            # 不翻转 --check ok；见 iter2-intent 数据需求声明机制）
            issues.append({"type": "declared_vs_referenced", "level": "warning",
                           "id": st_id,
                           "detail": f"factor/filter 引用 {missing} 未在 required_fields 声明（缺省自动推导，建议补声明）"})
        # 声明的字段值域检查
        unknown = sorted(f for f in declared if f not in KNOWN_FIELDS)
        if unknown:
            issues.append({"type": "declared_known", "level": "warning",
                           "id": st_id,
                           "detail": f"required_fields 含未知字段 {unknown}"})
    hard = [i for i in issues if i.get("level") != "warning"]
    return {"ok": not hard, "issues": issues}


def run(idea_id: str | None = None, check: bool = False,
        strategy_id: str | None = None) -> dict:
    out: dict = {}
    if strategy_id:
        out["strategy"] = strategy_performance(strategy_id)
        return out
    if check or not idea_id:
        out["validation"] = validate()
    out.update(derive(idea_id))
    return out
