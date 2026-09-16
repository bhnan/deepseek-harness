"""A13 策略信号：DSL 策略执行 + legacy 策略列示。

v1（DSL 接入）：
- 读 lab/strategies 注册表；有顶层 expression 的策略视为 DSL 策略
- 板块轮动策略：加载板块日线（data/sector/sw_daily.parquet）→ as_of 视图 →
  对 31 板块评估疲劳/修复 DSL → 疲劳榜 × 修复榜配对（打分 + 冷却）→ 写入
  derived.constituents（配对候选板块）/ change_pct（候选当日等权涨跌）/ performance_curve
- 冷却：data/signals/cooldown.json，同对 5 个交易日内不重复发出（v002 pairing.cooldown_days）
"""
import json
import math
from pathlib import Path

import pandas as pd

from .io import DATA_ROOT, write_asset
from .portfolio_book import PortfolioBook, PortfolioError
from .portfolio_market import composition_book, rebalance_due, trading_calendar

LAB_ROOT = Path(__file__).resolve().parent.parent / "lab"
STRATEGIES_INDEX = LAB_ROOT / "strategies" / "index.json"
DATA_ROOT = Path(__file__).resolve().parent.parent / "data"
SECTOR_DAILY = DATA_ROOT / "sector" / "sw_daily.parquet"
SECTOR_INFO = DATA_ROOT / "sector" / "sw_l1_info.json"
COOLDOWN_FILE = DATA_ROOT / "signals" / "cooldown.json"
EVENT_STATE_DIR = DATA_ROOT / "signals" / "event_state"   # 事件策略跨日状态（target/cooldown/last_date）

DEFAULT_PAIRING = {"emit_top_k": 3, "cooldown_days": 5,
                   "fatigue_score_min": 0.65, "repair_score_min": 0.55}


def _sanitize(obj):
    """递归将全部 NaN/Inf/-Inf 替换为 None（JSON 安全）。"""
    if isinstance(obj, dict):
        return {k: _sanitize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_sanitize(v) for v in obj]
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
    return obj


def _atomic_write_json(path: Path, obj) -> None:
    """temp + os.replace 原子写（避免写一半损坏状态文件）。"""
    import os
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def _write_signal_snapshot(trading_date: str, data: dict, data_quality: dict | None = None) -> Path:
    """写入 signals 后，同步重建依赖它的精简行情资产。"""
    output = write_asset("signals", trading_date, data, data_quality=data_quality)
    market_snapshot = DATA_ROOT / "market" / trading_date / "a_spot.json"
    if market_snapshot.exists():
        from .collect_market import collect_quotes_subset
        collect_quotes_subset(trading_date)
    return output


def load_latest_scan(strategy_id: str) -> dict:
    """从最近的 signals.json 读取某策略的最新 derived（非扫描日沿用 dsl_rules）。"""
    import os
    from pathlib import Path
    signals_dir = DATA_ROOT / "signals"
    if not signals_dir.exists():
        return {}
    dates = sorted(d.name for d in signals_dir.iterdir()
                   if d.is_dir() and d.name[0].isdigit()) if signals_dir else []
    for d in reversed(dates):
        p = signals_dir / d / "signals.json"
        if p.exists():
            try:
                with open(p) as f:
                    sig = json.load(f)
                for s in sig.get("data", {}).get("strategies", []):
                    if s["strategy_id"] == strategy_id:
                        return s.get("derived", {})
            except Exception:
                continue
    return {}


def _patch_from_spot(trading_date: str, covered: list[str],
                     hfq_cols: pd.Index) -> pd.Series | None:
    """用 a_spot.json 的最新价补充 closes 缺失的 trading_date 行.

    a_spot.json 的代码格式为 sh603823/sz300274（含前缀），与 covered symbol 一致。
    返回可添加为新行的 pd.Series（index=covered symbol，value=收盘价），
    hfq 已有值的符号原样保留（NaN 表示该股无 spot 数据）。
    """
    import json as _json
    from pathlib import Path
    spot_path = DATA_ROOT / "market" / trading_date[:10] / "a_spot.json"
    if not spot_path.exists():
        return None
    try:
        spot = _json.loads(spot_path.read_text(encoding="utf-8"))
    except Exception:
        return None
    # 构建 symbol → 最新价 的映射（a_spot 代码格式为 sh603823，与 covered 一致）
    price_map: dict[str, float] = {}
    for s in spot.get("data", {}).get("stocks", []):
        code = str(s.get("代码", ""))
        price = s.get("最新价")
        if code and price is not None and float(price) > 0:
            price_map[code] = float(price)
    if not price_map:
        return None
    # 为每个 covered symbol 取值
    row: dict[str, float] = {}
    any_val = False
    for sym in covered:
        if sym not in hfq_cols:
            continue
        if sym in price_map:
            row[sym] = price_map[sym]
            any_val = True
    if not any_val:
        return None
    ts = pd.Timestamp(trading_date)
    s = pd.Series(row, name=ts, dtype="float32")
    return s


def list_strategies() -> list[dict]:
    """读取 lab/strategies 注册表，返回 [{strategy_id, strategy_name, version, has_dsl, signal_type, enabled, path}]。"""
    if not STRATEGIES_INDEX.exists():
        return []
    ids = json.loads(STRATEGIES_INDEX.read_text(encoding="utf-8")).get("strategies", [])
    out = []
    for sid in ids:
        base = LAB_ROOT / "strategies" / sid / "versions"
        versions = sorted([d.name for d in base.iterdir() if d.is_dir()]) if base.exists() else []
        latest = versions[-1] if versions else None
        sj = None
        if latest:
            sj_path = base / latest / "strategy.json"
            sj = json.loads(sj_path.read_text(encoding="utf-8")) if sj_path.exists() else None
        scan_config = (sj or {}).get("scan_config") or {}
        out.append({
            "strategy_id": sid,
            "strategy_name": sj.get("strategy_schema", {}).get("identity", {}).get("name", sid) if sj else sid,
            "version": latest,
            "has_dsl": bool(sj and (sj.get("expression") or sj.get("signal_type") in ("factor_ranking", "event_driven"))),
            "signal_type": (sj or {}).get("signal_type", "sector_rotation"),
            "enabled": bool(scan_config.get("enabled", True)),
            "definition": sj,
        })
    return out


# ---------------- 可拔插信号扫描注册表 ----------------
# 每种 signal_type 注册一个 handler：handler(strategy_entry, trading_date, book) -> derived dict。
# 新增信号类型只需 @register_scan("...") 注册实现，collect_signals 主循环无需修改。

SCAN_HANDLERS: dict[str, "callable"] = {}


def register_scan(signal_type: str):
    """注册某 signal_type 的扫描 handler（装饰器）。"""
    def _deco(fn):
        SCAN_HANDLERS[signal_type] = fn
        return fn
    return _deco


# ---------------- 板块轮动 DSL 扫描 ----------------

def load_sector_data() -> tuple:
    """板块日线 → (closes, amounts, names, last_date)。
    closes/amounts: date × code；names: code → 名称。数据缺失返回 (None,)*3。"""
    if not SECTOR_DAILY.exists():
        return None, None, None, None
    import pandas as pd
    df = pd.read_parquet(SECTOR_DAILY)
    df["日期"] = pd.to_datetime(df["日期"])
    names = {}
    if SECTOR_INFO.exists():
        try:
            info = json.loads(SECTOR_INFO.read_text(encoding="utf-8"))
            for r in info.get("industries", []):
                code = str(r.get("行业代码", "")).replace(".SI", "")
                if code:
                    names[code] = r.get("行业名称") or code
        except Exception:
            names = {}
    closes = df.pivot_table(index="日期", columns="code", values="收盘", aggfunc="last").sort_index()
    amounts = df.pivot_table(index="日期", columns="code", values="成交额", aggfunc="last").sort_index()
    # 统一代码为 str（与 DSL universe 一致，避免 int/str 列名不匹配导致指标 NaN）
    for frame in (closes, amounts):
        frame.columns = frame.columns.astype(str)
    return closes, amounts, names, df["日期"].max()


def _load_cooldowns() -> dict:
    if COOLDOWN_FILE.exists():
        try:
            return json.loads(COOLDOWN_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _save_cooldowns(cd: dict) -> None:
    COOLDOWN_FILE.parent.mkdir(parents=True, exist_ok=True)
    COOLDOWN_FILE.write_text(json.dumps(cd, ensure_ascii=False, indent=1), encoding="utf-8")


def _score_pairs(fatigue: list, repair: list, pairing: dict, cooldown: dict,
                 last_date: str, strategy_id: str) -> list[dict]:
    """疲劳榜 × 修复榜配对：pair_score = fatigue * repair，top k，冷却排除。"""
    k = int(pairing.get("emit_top_k", 3))
    cooldown_days = int(pairing.get("cooldown_days", 5))
    f_min = float(pairing.get("fatigue_score_min", 0.65))
    r_min = float(pairing.get("repair_score_min", 0.55))
    pairs = []
    cool = cooldown.get(strategy_id, {})
    for f in fatigue:
        if f["score"] < f_min:
            continue
        for r in repair:
            if r["code"] == f["code"]:
                continue
            if r["score"] < r_min:
                continue
            key = f"{f['code']}|{r['code']}"
            emit = cool.get(key)
            if emit:
                import datetime
                try:
                    d1 = datetime.date.fromisoformat(str(last_date)[:10])
                    d2 = datetime.date.fromisoformat(str(emit)[:10])
                    if (d1 - d2).days < cooldown_days:
                        continue
                except Exception:
                    continue
            pairs.append({"old": f, "new": r, "key": key,
                          "pair_score": round(f["score"] * r["score"], 4)})
    pairs.sort(key=lambda p: p["pair_score"], reverse=True)
    return pairs[:k]


# ---------------- DSL 规则翻译（人类可读，写入 signals.json 供前端直接展示） ----------------

DSL_METRIC_CN = {
    "sector_rank": lambda a: f"{a.get('window', 1)}日收益分位（1=最强）",
    "sector_slope": lambda a: f"{a.get('window', 1)}日动量斜率",
    "amount_ratio": lambda a: f"{a.get('window', 1)}日放量比",
    "up_closes": lambda a: f"{a.get('window', 1)}日阳线数",
    "drawdown_recovered": lambda a: f"{a.get('window', 1)}日回撤修复",
    "slope_decay": lambda a: f"{a.get('fast', 5)}日斜率 < {a.get('slow', 20)}日斜率（动量衰减）",
    "slope_repair": lambda a: f"{a.get('fast', 5)}日斜率 > {a.get('slow', 20)}日斜率（动量拐头）",
    # ---- 个股级 metric（事件策略主用例；缺失会导致信号卡规则文本失真）----
    "return": lambda a: f"{a.get('window', 1)}日收益",
    "ma_ratio": lambda a: f"收盘/MA{a.get('window', 20)}",
    "volume_ratio": lambda a: f"{a.get('window', 20)}日量比",
    "rank": lambda a: f"{a.get('window', 1)}日收益分位",
    "high_gap": lambda a: f"距{a.get('window', 252)}日高点",
    "pos_ratio": lambda a: f"{a.get('window', 20)}日收阳占比",
    "volatility": lambda a: f"{a.get('window', 20)}日波动率",
    "beta": lambda a: f"{a.get('window', 120)}日β",
    "resid_momentum": lambda a: f"{a.get('window', 120)}日残差动量",
    "fscore": lambda a: "FSCORE",
    "pe_ttm": lambda a: "PE_TTM",
    "market_cap": lambda a: "总市值(亿)",
    "roa": lambda a: "ROA",
    "asset_growth": lambda a: "总资产同比",
    "notice_date": lambda a: "财报披露",
}
DSL_OP_CN = {">=": "≥", "<=": "≤", ">": ">", "<": "<", "==": "=", "!=": "≠"}


def dsl_to_text(expr) -> str:
    """DSL 表达式 → 人类可读中文（策略规则透明化；原始 JSON 见 lab 策略定义）。"""
    if not expr:
        return ""
    if expr.get("operator"):
        parts = [dsl_to_text(c) for c in expr.get("conditions", [])]
        if expr["operator"] == "AND":
            return " 且 ".join(p for p in parts if p)
        if expr["operator"] == "OR":
            return " 或 ".join(p for p in parts if p)
        return f"非({parts[0] if parts else ''})"
    metric = expr.get("metric")
    m = DSL_METRIC_CN.get(metric)
    if not m:
        # 兜底：保留 op/value（绝不输出 "metric ?" 丢失阈值语义）
        args = ",".join(f"{k}={v}" for k, v in sorted((expr.get("args") or {}).items()))
        return (f"{metric}({args or '无参'}) "
                f"{DSL_OP_CN.get(expr.get('op'), expr.get('op'))} {expr.get('value')}")
    # 布尔指标（slope_decay/slope_repair）的 "== 1" 省略（描述本身即条件）
    if metric in ("slope_decay", "slope_repair") and expr.get("op") == "==" and expr.get("value") == 1:
        return f"{m(expr.get('args') or {})}"
    op = DSL_OP_CN.get(expr.get("op"), expr.get("op"))
    return f"{m(expr.get('args') or {})} {op} {expr.get('value')}"


def dsl_rules_of(defn: dict) -> dict:
    """策略定义 → 规则文本（fatigue/repair/pairing），供前端展示。"""
    pairing = {**DEFAULT_PAIRING, **(defn.get("pairing") or {})}
    rules = {}
    if defn.get("expression"):
        rules["fatigue"] = dsl_to_text(defn["expression"])
    if defn.get("repair_expression"):
        rules["repair"] = dsl_to_text(defn["repair_expression"])
    if pairing.get("emit_top_k"):
        rules["pairing"] = (f"疲劳分×修复分 top{pairing['emit_top_k']}，"
                            f"同对 {pairing.get('cooldown_days', 5)} 日冷却，"
                            f"疲劳分≥{pairing.get('fatigue_score_min')}、"
                            f"修复分≥{pairing.get('repair_score_min')}")
    return rules


def run_sector_rotation_scan(defn: dict, trading_date: str) -> dict:
    """板块轮动策略扫描：返回 derived（constituents/change_pct/signal_note/performance_curve）。"""
    import pandas as pd

    from backtest.data import MarketData
    from backtest.dsl import evaluate

    closes, amounts, names, last_date = load_sector_data()
    if closes is None or closes.empty:
        return {"signal_note": "板块日线数据缺失（sw_daily.parquet 未采集），无法扫描"}

    expr = defn.get("expression")
    repair_expr = defn.get("repair_expression")
    pairing = {**DEFAULT_PAIRING, **(defn.get("pairing") or {})}
    # as_of 决策日：指定交易日（在数据范围内则用），否则回落最后一天
    as_of_day = closes.index[-1]
    try:
        ts = pd.Timestamp(trading_date)
        if ts in closes.index:
            as_of_day = ts
        elif ts > closes.index[-1]:
            as_of_day = closes.index[-1]
    except Exception:
        pass
    md = MarketData(pd.DataFrame(index=closes.index), sector_closes=closes,
                    sector_amounts=amounts)
    view = md.as_of(as_of_day)
    universe = [str(c) for c in closes.columns]

    def evaluate_expr(e):
        from backtest.dsl import validate
        validate(e)
        return {s: evaluate(e, view, s, universe) for s in universe}

    fatigue_hits = evaluate_expr(expr) if expr else {}
    repair_hits = evaluate_expr(repair_expr) if repair_expr else {}

    def rank_of(code, window=20):
        from backtest.dsl import _sector_leaf_value
        return _sector_leaf_value({"metric": "sector_rank", "args": {"window": window}},
                                  view, str(code))

    fatigue = [{"code": c, "name": names.get(c, c), "score": round(rank_of(c), 4)}
               for c, hit in fatigue_hits.items() if hit and rank_of(c) == rank_of(c)]
    repair = [{"code": c, "name": names.get(c, c), "score": round(1.0 - rank_of(c), 4)}
              for c, hit in repair_hits.items() if hit and rank_of(c) == rank_of(c)]
    fatigue.sort(key=lambda x: x["score"], reverse=True)
    repair.sort(key=lambda x: x["score"], reverse=True)

    cooldown = _load_cooldowns()
    pairs = _score_pairs(fatigue, repair, pairing, cooldown, last_date, defn["strategy_id"])

    # 更新冷却（发出的配对记录当日）
    if pairs:
        cool = cooldown.setdefault(defn["strategy_id"], {})
        for p in pairs:
            cool[p["key"]] = str(last_date)[:10]
        _save_cooldowns(cooldown)

    constituents = [{"symbol": p["new"]["code"], "name": p["new"]["name"],
                     "weight": round(p["pair_score"], 4)} for p in pairs]
    # 当日表现：配对候选（新端）当日 vs 前一日 等权涨跌 %（时间维收益，观察值非持仓收益）
    change_pct = None
    pos = closes.index.get_loc(as_of_day)
    if pairs and pos > 0:
        prev_day = closes.index[pos - 1]
        vals = []
        for p in pairs:
            c = p["new"]["code"]
            if c in closes.columns:
                cur, prev = float(closes.loc[as_of_day, c]), float(closes.loc[prev_day, c])
                if prev:
                    vals.append(cur / prev - 1.0)
        if vals:
            change_pct = round(float(pd.Series(vals).mean()) * 100, 2)

    note = (f"DSL 已执行 · 疲劳榜 {len(fatigue)} · 修复榜 {len(repair)} · 配对 {len(pairs)} 组"
            f"（top{len(pairs)}，冷却 {pairing['cooldown_days']} 日）")
    if pairs:
        note += "；候选: " + "、".join(f"{p['old']['name']}→{p['new']['name']}" for p in pairs)
    derived = {"signal_note": note, "constituents": constituents, "dsl_status": "executed",
               "dsl_rules": dsl_rules_of(defn)}
    if change_pct is not None:
        derived["change_pct"] = change_pct
    return derived


def run_stock_factor_scan(defn: dict, trading_date: str) -> dict:
    """个股因子策略扫描：基于 factor_signal 配置，对目标池横截面排序。

    目标池由 defn.universe.type 决定：all_a_shares（默认）或 b1_pool。

    返回 derived（constituents/change_pct/signal_note/dsl_rules）。
    """
    import pandas as pd

    from backtest.data import MarketData
    from backtest import factor_signal

    factor = defn.get("factor_signal")
    if not factor:
        return {"signal_note": "signal_type=factor_ranking 但缺 factor_signal 配置", "dsl_status": "error"}

    metric = factor.get("metric", "pe_ttm")
    args = factor.get("args", {})
    order = factor.get("order", "asc")
    top_n = factor.get("top_n", 10)
    filt = factor.get("filter")

    # 目标池：策略 universe.type
    from tools import labdata
    utype = defn.get("strategy_schema", {}).get("universe", {}).get("type", "all_a_shares")
    if utype == "b1_pool":
        symbols = labdata.b1_pool()
        pool_label = f"B1 池"
    else:
        symbols = labdata.all_pool()
        pool_label = "全A股"
    print(f"    [scan] pool={pool_label} ({len(symbols)} stocks), metric={metric}")

    # 加载最近 ~420 自然日（≈260 交易日）：覆盖 240 日量比/120 日 beta 等长回看因子；
    # 全量 5200 交易日仍会内存爆炸，故不取全量。B1 池 499 只 × 420 天 ≈ 数十 MB，可接受。
    from datetime import timedelta
    end = pd.Timestamp(trading_date)
    start = (end - timedelta(days=420)).strftime("%Y-%m-%d")
    try:
        closes, opens, volumes, amounts, covered = labdata.load_universe(
            symbols, start=start, end=end.strftime("%Y-%m-%d"), pre_days=0)
    except Exception as e:
        return {"signal_note": f"数据装载失败: {e}", "dsl_status": "error"}
    market = None
    try:
        market = labdata.load_market_closes()
    except Exception:
        pass
    # iter2 细粒度按需取数：factor ∪ filter 决定装载哪些面板/列（与回测共用同一推导）
    try:
        metrics, notice_fields = factor_signal.collect_data_requirements(metric, filt)
        panels = labdata.load_financial_union(covered, start, end, metrics, notice_fields)
    except Exception as e:
        return {"signal_note": f"数据装载失败: {e}", "dsl_status": "error"}

    # 补丁：如果 hfq parquet 尚未覆盖 trading_date（非 B1 股票），用 a_spot.json 最新价补充
    ts_td = pd.Timestamp(trading_date)
    needs_patch = True
    if ts_td in closes.index:
        last_row = closes.loc[ts_td]
        nan_ratio = last_row.isna().sum() / max(len(last_row), 1)
        needs_patch = nan_ratio > 0.3   # >30% NaN → 需补
    if needs_patch:
        spot_patch = _patch_from_spot(trading_date, covered, closes.columns)
        if spot_patch is not None:
            if ts_td in closes.index:
                closes.loc[ts_td] = closes.loc[ts_td].fillna(spot_patch)
            else:
                closes = pd.concat([closes, spot_patch.to_frame().T]).sort_index()
            print(f"    [scan] closes patch: 用 a_spot 补充 {trading_date} ({spot_patch.dropna().shape[0]} 只)")

    md = MarketData(closes, opens, volumes=volumes, market_closes=market,
                    pe_ttm_panel=panels.get("pe_ttm_panel"),
                    fscore_panel=panels.get("fscore_panel"),
                    fscore_raw=panels.get("fscore_raw"),
                    factor_raw=panels.get("factor_raw"),
                    balance_raw=panels.get("balance_raw"),
                    financials=panels.get("financials"))

    # 定位决策日（日期在数据范围内）
    as_of_day = closes.index[-1]
    try:
        ts = pd.Timestamp(trading_date)
        if ts in closes.index:
            as_of_day = ts
        elif ts > closes.index[-1]:
            as_of_day = closes.index[-1]
    except Exception:
        pass
    view = md.as_of(as_of_day)
    universe = covered

    # iter2 共享解析层：因子求值 + filter（含组合节点）+ 排序 + TopN 唯一实现
    # 单标的异常不再静默：计数并在 derived 附 warning
    error_count = [0]

    def _on_error(sym, exc):
        error_count[0] += 1

    leaf = {"metric": metric, "args": args}
    ranked = factor_signal.rank(view, leaf, universe, top_n, order,
                                pos_filter=False, filter_expr=filt,
                                skip_inf=True, on_error=_on_error)
    results = [{"symbol": s, "value": round(float(v), 4)} for s, v in ranked]

    if not results:
        empty_rules = {"fatigue": f"{metric} — 无有效数据", "repair": "", "pairing": ""}
        return {"signal_note": f"{metric} 因子：无有效数据（{len(universe)} 只均无值）", "dsl_status": "executed",
                "constituents": [], "dsl_rules": empty_rules}

    picks = results[:top_n]

    # 名字从 a_spot 市场快照获取
    def bare(sym: str) -> str:
        for prefix in ("sh", "sz", "bj"):
            if sym.startswith(prefix):
                return sym[len(prefix):]
        return sym

    name_map: dict[str, str] = {}
    spot_path = DATA_ROOT / "market" / trading_date[:10] / "a_spot.json"
    if spot_path.exists():
        try:
            import json as _json
            spot = _json.loads(spot_path.read_text(encoding="utf-8"))
            for s in spot.get("data", {}).get("stocks", []):
                code = str(s.get("代码", ""))
                name = str(s.get("名称", ""))
                if code and name:
                    name_map[bare(code)] = name
        except Exception:
            pass

    constituents = [{"symbol": r["symbol"],
                     "name": name_map.get(bare(r["symbol"]), bare(r["symbol"])),
                     "weight": r["value"]} for r in picks]

    # 当日表现（top10 等权涨跌 %）
    # 优先从 a_spot 的 涨跌幅 获取（避免 hfq 复权价与 a_spot 原始价不可比）
    change_pct = None
    spot_chg_map: dict[str, float] = {}
    if spot_path.exists():
        try:
            import json as _json2
            spot2 = _json2.loads(spot_path.read_text(encoding="utf-8"))
            for s in spot2.get("data", {}).get("stocks", []):
                code = str(s.get("代码", ""))
                chg = s.get("涨跌幅")
                if code and chg is not None:
                    spot_chg_map[code] = float(chg)
        except Exception:
            pass
    if spot_chg_map:
        vals2 = []
        for p in picks:
            sym = p["symbol"]
            if sym in spot_chg_map:
                vals2.append(spot_chg_map[sym])
        if vals2:
            change_pct = round(float(pd.Series(vals2).mean()), 2)
    if change_pct is None:
        # fallback: hfq 倒退
        pos = closes.index.get_loc(as_of_day)
        if pos > 0:
            prev_day = closes.index[pos - 1]
            vals = []
            for p in picks:
                sym = p["symbol"]
                if sym in closes.columns:
                    cur = float(closes.loc[as_of_day, sym])
                    prev = float(closes.loc[prev_day, sym])
                    if prev and prev > 0 and not (isinstance(cur, float) and (math.isnan(cur) or math.isinf(cur))):
                        vals.append(cur / prev - 1.0)
            if vals:
                import math as m2
                avg = float(pd.Series(vals).mean())
                if not m2.isnan(avg) and not m2.isinf(avg):
                    change_pct = round(avg * 100, 2)

    # 构建人类可读的 note
    args_str = ", ".join(f"{k}={v}" for k, v in sorted(args.items())) or "无参"
    filter_str = ""
    if filt:
        if "operator" in filt:
            filter_str = f" · 组合筛选({filt['operator']}×{len(filt.get('conditions') or [])})"
        else:
            filter_str = f" · 筛选: {filt['metric']} {filt.get('op','?')} {filt.get('value','?')}"
    top_sym = picks[0]["symbol"] if picks else "?"
    top_val = picks[0]["value"] if picks else "?"
    note = (f"DSL 已执行 · {pool_label} · {metric}({args_str}){'↑' if order=='desc' else '↓'}{filter_str} · "
            f"top{top_n} · 首: {top_sym}({top_val})")

    # DSL 规则文本（匹配 schema: fatigue/repair/pairing）
    fatigue_text = f"{pool_label} · {metric}({args_str}){'↑' if order=='desc' else '↓'} top{top_n}"
    repair_text = ""
    if filt:
        if "operator" in filt:
            repair_text = f"组合筛选: {filt['operator']}×{len(filt.get('conditions') or [])}"
        else:
            repair_text = f"筛选: {filt['metric']} {filt.get('op','?')} {filt.get('value','?')}"
    pairing_text = f"调仓频率: {factor.get('rebalance', 'monthly')}"

    derived = {"signal_note": note, "constituents": constituents,
               "dsl_status": "executed",
               "dsl_rules": {
                   "fatigue": fatigue_text,
                   "repair": repair_text,
                   "pairing": pairing_text,
               }}
    if error_count[0]:
        derived["warning"] = f"{error_count[0]} 只股票求值/过滤异常被跳过（静默降级已消除）"
    if change_pct is not None:
        derived["change_pct"] = change_pct
    return derived


def _strategy_state(book: PortfolioBook, strategy_id: str) -> dict | None:
    """Read a factor strategy's canonical composition when it has been created."""
    try:
        return book.read(f"strategy:{strategy_id}")
    except PortfolioError:
        return None


def _signal_rows(rows: list[dict]) -> list[dict]:
    """Project book positions or queued candidates into the signals schema fields."""
    return [
        {
            "symbol": row["symbol"],
            "name": row.get("name") or row["symbol"],
            "weight": float(row.get("signal_score", 0.0)),
        }
        for row in rows
        if row.get("symbol")
    ]


def _performance_curve(state: dict | None) -> list[dict]:
    """Project canonical NAV history into the signals schema's lightweight curve."""
    if not state:
        return []
    return [
        {"t": row["date"], "v": row["nav"]}
        for row in state.get("nav_history", [])
        if row.get("date") is not None and row.get("nav") is not None
    ]


def _spot_change_pct_map(trading_date: str) -> dict[str, float]:
    """当日 a_spot 的 代码 → 涨跌幅(%)；资产缺失返回空表（调用方保持字段缺席，不伪造）。"""
    spot_path = DATA_ROOT / "market" / trading_date / "a_spot.json"
    try:
        spot = json.loads(spot_path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    out: dict[str, float] = {}
    for s in spot.get("data", {}).get("stocks", []):
        code, chg = str(s.get("代码", "")), s.get("涨跌幅")
        if code and chg is not None:
            try:
                out[code] = float(chg)
            except (TypeError, ValueError):
                continue
    return out


def _rows_change_pct(rows: list[dict], chg_map: dict[str, float]) -> float | None:
    """一组持仓/候选的当日等权平均涨跌幅；无任何有效报价时返回 None。"""
    vals = [chg_map[str(r.get("symbol"))] for r in rows
            if r.get("symbol") and str(r.get("symbol")) in chg_map]
    if not vals:
        return None
    return round(float(pd.Series(vals).mean()), 2)


def _frozen_derived(book: PortfolioBook, strategy_id: str) -> dict:
    """停用策略的冻结展示：保留最后组合快照与净值曲线，但不扫描、不排队。"""
    derived: dict = {
        "signal_note": "策略已停用 · 保留最后组合快照，不每日扫描",
        "dsl_status": "disabled",
    }
    state = _strategy_state(book, strategy_id)
    if state:
        curve = _performance_curve(state)
        if curve:
            derived["performance_curve"] = curve
        rows = state.get("positions", [])
        if rows:
            derived["constituents"] = _signal_rows(rows)
    return derived


@register_scan("factor_ranking")
def _scan_factor_ranking(s: dict, trading_date: str, book: PortfolioBook) -> dict:
    """因子排序型策略：扫描日选股排队，非扫描日沿用已执行组合。"""
    defn = s["definition"]
    fs = defn.get("factor_signal") or {}
    rebalance = fs.get("rebalance", "monthly")
    scan_freq = defn.get("scan_config", {}).get("frequency", rebalance)

    state = _strategy_state(book, s["strategy_id"])
    pending = state.get("pending_order") if state else None
    # 在途订单 = execution_date 仍在未来；过期的僵尸订单（settle 永远不会命中）
    # 视为不存在——扫描日仍严格按调仓节奏判定，排队时由 queue_strategy 归档僵尸单自愈，
    # 避免在非扫描日插入计划外调仓破坏周频/月频节奏。
    pending_live = bool(pending) and str(pending.get("execution_date", "")) > trading_date
    if state is None:
        is_scan_day = True
    elif pending_live:
        # 在途单（含当日已排队，如管道中途失败后重跑）：不重扫重排，
        # 直接展示在途候选——避免对同一在途单重复 queue_strategy 报错。
        is_scan_day = False
    else:
        is_scan_day = rebalance_due(
            pd.Timestamp(trading_date), trading_calendar(), scan_freq
        )

    if is_scan_day:
        derived = run_stock_factor_scan(defn, trading_date)
        candidates = derived.get("constituents") or []
        if candidates:
            state = book.queue_strategy(
                strategy_id=s["strategy_id"],
                signal_date=trading_date,
                candidates=candidates,
            )
            pending = state.get("pending_order")
            if pending:
                derived["signal_note"] = (
                    f"{derived['signal_note']} · 已排队 {pending['execution_date']} 开盘执行"
                )
    else:
        rows_pending = pending if pending_live else None
        rows = rows_pending.get("candidates", []) if rows_pending else state.get("positions", [])
        last_scan = load_latest_scan(s["strategy_id"])
        dsl_rules = last_scan.get("dsl_rules") if last_scan else None
        if not dsl_rules:
            dsl_rules = {"fatigue": "", "repair": "", "pairing": f"调仓频率: {scan_freq}"}
        if rows_pending:
            note = f"等待 {rows_pending['execution_date']} 开盘执行，尚未持仓"
        elif rows:
            as_of = (state.get("nav_history") or [{"date": "?"}])[-1]["date"]
            note = f"非扫描日（{scan_freq}）· 沿用 {as_of} 已执行组合"
        else:
            note = "初始定仓中，尚无可展示组合"
        derived = {
            "signal_note": note,
            "dsl_status": "executed",
            "constituents": _signal_rows(rows),
            "dsl_rules": dsl_rules,
        }
        # 非扫描日同样给出当日涨跌（持仓等权平均，来自 a_spot）；取不到则字段缺席，不伪造
        chg = _rows_change_pct(rows, _spot_change_pct_map(trading_date))
        if chg is not None:
            derived["change_pct"] = chg

    curve = _performance_curve(state)
    if curve:
        derived["performance_curve"] = curve
    return derived


def _event_rules_text(event: dict) -> dict:
    """事件三角色 + 参数 → 信号卡规则文本。

    契合现有呈现（app.jsx 只渲染 fatigue/repair/pairing 三槽）：
    - fatigue 槽 = 池约束 + 入场事件；repair 槽 = 出场事件；pairing 槽 = 参数行。
    同时保留结构化键（universe/entry/exit/...）供程序化消费（最小扩展、不破坏看板）。
    """
    def _txt(expr):
        return dsl_to_text(expr) if expr else ""
    uni_txt = _txt(event.get("universe"))
    entry_txt = _txt(event.get("entry"))
    exit_txt = _txt(event.get("exit"))
    fatigue = " · ".join(p for p in (
        f"池: {uni_txt}" if uni_txt else None,
        f"入场: {entry_txt or '无门槛'}") if p)
    repair = f"出场: {exit_txt}" if exit_txt else "出场: 永不主动卖出"
    mp = event.get("max_positions")
    ov = event.get("overflow", "replace_weakest")
    w = event.get("weakest") or {}
    w_txt = ""
    if isinstance(w, dict) and w.get("metric"):
        args = ",".join(f"{k}={v}" for k, v in sorted((w.get("args") or {}).items()))
        w_txt = f"{w['metric']}({args or '无参'})"
    cd = event.get("cooldown_days", 0)
    pairing = (f"上限 {mp} 只 · 满仓 {('替换最弱 ' + w_txt) if ov == 'replace_weakest' else '不建仓超额'}"
               f" · 冷却 {cd} 天")
    out = {
        "fatigue": fatigue,
        "repair": repair,
        "pairing": pairing,
        # 结构化键（程序化消费；最小扩展）
        "universe": uni_txt or "不约束",
        "entry": entry_txt or "无门槛",
        "exit": exit_txt or "永不主动卖出",
        "max_positions": mp,
        "overflow": ov,
        "weakest": w_txt or "return(window=5)",
        "cooldown_days": cd,
    }
    return out


@register_scan("event_driven")
def _scan_event_driven(s: dict, trading_date: str, book: PortfolioBook) -> dict:
    """事件/阈值驱动策略：逐日推进状态机，目标清单变化才排队调仓。

    spec docs/001-event-driven-rebalance/spec.md。跨日状态（目标持仓/冷却/推进位点）
    持久化于 data/signals/event_state/{strategy_id}.json；漏扫交易日逐日补推进。
    """
    from datetime import timedelta

    from backtest.data import MarketData
    from backtest.event_strategy import EventStrategy
    from tools import labdata
    from backtest import factor_signal

    defn = s["definition"]
    event = defn.get("event_signal") or {}
    if not event:
        return {"signal_note": "signal_type=event_driven 但缺 event_signal 配置",
                "dsl_status": "error"}

    utype = defn.get("strategy_schema", {}).get("universe", {}).get("type", "b1_pool")
    if utype == "all_a_shares":
        symbols, pool_label = labdata.all_pool(), "全A股"
    else:
        symbols, pool_label = labdata.b1_pool(), "B1 池"

    import re as _re
    if not _re.fullmatch(r"[A-Za-z0-9_.\-]+", str(s["strategy_id"])):
        return {"signal_note": f"strategy_id 含非法字符，无法持久化事件状态: {s['strategy_id']}",
                "dsl_status": "error"}
    state_path = EVENT_STATE_DIR / f"{s['strategy_id']}.json"
    prev_state: dict = {}
    if state_path.exists():
        try:
            prev_state = json.loads(state_path.read_text(encoding="utf-8"))
        except Exception as e:
            # 读损坏绝不静默清零（冷却/目标记忆丢失会引发错位调仓）——显式 error 卡，保留旧文件
            return {"signal_note": f"事件状态文件损坏（{state_path.name}）：{e}；请人工处理，本日未推进",
                    "dsl_status": "error"}
    last_date = prev_state.get("last_date")

    end_ts = pd.Timestamp(trading_date)

    def _max_window(exprs) -> int:
        """事件配置中最大 window（volume_ratio 需 4×window 行，据此推导回看）。"""
        mw = 1
        for e in exprs:
            if not isinstance(e, dict):
                continue
            if "operator" in e:
                mw = max(mw, _max_window(e.get("conditions") or []))
            else:
                w = (e.get("args") or {}).get("window")
                if isinstance(w, (int, float)) and w > 0:
                    mw = max(mw, int(w))
        return mw

    max_window = _max_window([event.get("universe"), event.get("entry"),
                              event.get("exit"), event.get("weakest")])
    lookback_trading = max(60, max_window * 4 + 10,
                           int(event.get("cooldown_days") or 0) + 10)
    start_ts = (pd.Timestamp(last_date) if last_date else end_ts) - timedelta(
        days=int(lookback_trading * 1.6) + 10)
    start = start_ts.strftime("%Y-%m-%d")
    try:
        closes, opens, volumes, amounts, covered = labdata.load_universe(
            symbols, start=start, end=end_ts.strftime("%Y-%m-%d"), pre_days=0)
        metrics, notice_fields = factor_signal.collect_event_data_requirements(
            event.get("universe"), event.get("entry"), event.get("exit"))
        weakest = event.get("weakest")
        if isinstance(weakest, dict) and isinstance(weakest.get("metric"), str):
            metrics.add(weakest["metric"])
        panels = labdata.load_financial_union(covered, start,
                                              end_ts.strftime("%Y-%m-%d"),
                                              metrics, notice_fields)
        try:
            market = labdata.load_market_closes()
        except Exception:
            market = None
    except Exception as e:
        return {"signal_note": f"数据装载失败: {e}", "dsl_status": "error"}

    md = MarketData(closes, opens, volumes=volumes, market_closes=market,
                    pe_ttm_panel=panels.get("pe_ttm_panel"),
                    fscore_panel=panels.get("fscore_panel"),
                    fscore_raw=panels.get("fscore_raw"),
                    factor_raw=panels.get("factor_raw"),
                    balance_raw=panels.get("balance_raw"),
                    financials=panels.get("financials"))

    # 恢复跨日状态 → 逐日推进 (last_date, trading_date] → 原子持久化
    ev = EventStrategy(event, covered)
    load_warn = None
    try:
        ev.load_state(prev_state)
    except Exception as e:
        load_warn = f"状态恢复失败已重置: {e}"
    eval_days = [d for d in closes.index
                 if (last_date is None or str(d.date()) > str(last_date))
                 and str(d.date()) <= trading_date]
    fresh = last_date is None
    n_before = len(ev.trigger_log)
    for d in eval_days:
        ev(md.as_of(d), d)
    new_triggers = ev.trigger_log[n_before:]
    n_entry = sum(1 for t in new_triggers if t["action"] == "entry")
    n_exit = sum(1 for t in new_triggers if t["action"] == "exit")
    n_repl = sum(1 for t in new_triggers if t["action"] == "replace")
    state_path.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write_json(state_path, ev.dump_state())

    target = list(ev.target)

    def bare(sym: str) -> str:
        return sym[2:] if sym[:2] in ("sh", "sz", "bj") else sym

    name_map: dict[str, str] = {}
    spot_path = DATA_ROOT / "market" / trading_date[:10] / "a_spot.json"
    if spot_path.exists():
        try:
            spot = json.loads(spot_path.read_text(encoding="utf-8"))
            for row in spot.get("data", {}).get("stocks", []):
                code, name = str(row.get("代码", "")), str(row.get("名称", ""))
                if code and name:
                    code = code[2:] if code[:2] in ("sh", "sz", "bj") else code
                    name_map[code] = name
        except Exception:
            pass
    n = len(target)
    constituents = ([{"symbol": sym,
                      "name": name_map.get(bare(sym), bare(sym)),
                      "weight": round(1.0 / n, 6)} for sym in target] if n else [])

    # 组合排队：区分 live/zombie pending（对齐 _scan_factor_ranking）；空目标 = 清仓单
    state = _strategy_state(book, s["strategy_id"])
    pending = state.get("pending_order") if state else None
    pending_live = bool(pending) and str(pending.get("execution_date", "")) > trading_date
    queued_note = None
    if pending_live:
        current_syms = [r.get("symbol") for r in (pending.get("candidates") or [])]
        if current_syms != target:
            queued_note = "在途单待执行，明日按最新目标重排"
        # else: 在途单即当前目标，无需动作
    else:
        # 无 pending 或僵尸单：以已执行持仓为现状重排（僵尸单由 supersede 归档自愈）
        current_syms = [r.get("symbol") for r in ((state or {}).get("positions") or [])]
        if current_syms != target:
            cands = ([{"symbol": sym,
                       "name": name_map.get(bare(sym), bare(sym)),
                       "weight": round(1.0 / n, 6)} for sym in target] if n else [])
            state = book.queue_strategy(
                strategy_id=s["strategy_id"], signal_date=trading_date,
                candidates=cands)
            pd_order = state.get("pending_order")
            if pd_order:
                queued_note = (f"目标变化 → 已排队 {pd_order['execution_date']} 开盘执行"
                               if cands else
                               f"策略空仓 → 已排队 {pd_order['execution_date']} 清仓")
    decision_day = str(eval_days[-1].date()) if eval_days else "无（数据未覆盖）"
    note_parts = []
    if fresh:
        note_parts.append("首次扫描（无历史状态）")
    note_parts.append(f"推进 {len(eval_days)} 个交易日：entry {n_entry}/exit {n_exit}/替换 {n_repl}")
    note_parts.append(queued_note or "目标未变化，持仓不动")
    if load_warn:
        note_parts.append(load_warn)
    note_parts.append(f"决策日 {decision_day}")
    derived: dict = {
        "signal_note": f"事件驱动 · {pool_label} · " + " · ".join(note_parts),
        "dsl_status": "executed",
        "constituents": constituents,
        "dsl_rules": _event_rules_text(event),
    }
    chg = _rows_change_pct([{"symbol": sym} for sym in target],
                           _spot_change_pct_map(trading_date))
    if chg is not None:
        derived["change_pct"] = chg
    curve = _performance_curve(state)
    if curve:
        derived["performance_curve"] = curve
    return derived


@register_scan("sector_rotation")
def _scan_sector_rotation(s: dict, trading_date: str, book: PortfolioBook) -> dict:
    """板块轮动型策略：DSL 疲劳/修复配对扫描。"""
    return run_sector_rotation_scan(s["definition"], trading_date)


def _demote_invalid_entries(payload: dict) -> tuple[dict, list[str]]:
    """写盘前逐策略校验：单个策略 derived 非法 → 降级为 error 条目，不拖垮整份快照。

    兼容性护栏（2026-09-14 事件策略 dsl_rules 结构化键致整份 signals 写盘失败后引入）：
    schema 演进期间新旧形态并存，任何单策略异常只影响自身（signal_note 保留原因），
    其余策略正常落盘。scanned_count 语义不变（参与扫描的策略数）。
    返回 (修正后 payload, 被降级策略 id 清单)。
    """
    import jsonschema

    from .io import validate

    demoted = []
    fixed = []
    for entry in payload.get("strategies", []):
        try:
            validate("signals", {"status": "scanned", "scanned_count": 1,
                                 "strategies": [entry]})
            fixed.append(entry)
        except jsonschema.ValidationError as e:
            demoted.append(entry.get("strategy_id", "?"))
            fixed.append({
                "strategy_id": entry.get("strategy_id", "?"),
                "strategy_name": entry.get("strategy_name", "?"),
                "derived": {
                    "signal_note": f"DSL 扫描失败（写盘校验拒绝，已隔离）: {e.message}",
                    "dsl_status": "error",
                },
            })
    return {**payload, "strategies": fixed}, demoted


def collect_signals(trading_date: str) -> Path:
    """A13：启用策略的当日快照。DSL 策略执行扫描，legacy 策略列示。"""
    book = composition_book(DATA_ROOT)
    strategies = []
    scanned = 0
    for s in list_strategies():
        entry = {"strategy_id": s["strategy_id"], "strategy_name": s["strategy_name"]}
        derived = {}
        if not s.get("enabled", True):
            # 停用策略：保留展示（最后组合 + 净值曲线），不扫描、不排队、不计入 scanned_count
            derived = _frozen_derived(book, s["strategy_id"])
        elif s["has_dsl"] and s["definition"]:
            try:
                handler = SCAN_HANDLERS.get(s.get("signal_type", "sector_rotation"))
                if handler is None:
                    raise ValueError(f"未注册的信号类型: {s.get('signal_type')}")
                derived = handler(s, trading_date, book)
                scanned += 1
            except Exception as e:
                derived = {"signal_note": f"DSL 扫描失败: {e}", "dsl_status": "error"}
                scanned += 1
        else:
            derived["signal_note"] = "legacy 结构，无 DSL 表达式（表现字段缺席，不伪造）"
        entry["derived"] = derived
        strategies.append(entry)

    if not strategies:
        return _write_signal_snapshot(
            trading_date,
            {"status": "disabled", "scanned_count": 0, "strategies": []},
        )
    # 全量消毒 NaN/Inf → None，确保 JSON 序列化不会因 allow_nan=False 崩溃
    payload = _sanitize({"status": "scanned", "scanned_count": scanned,
                         "strategies": strategies})
    # 兼容性护栏：逐策略校验，非法条目降级为 error，不拖垮整份快照
    payload, demoted = _demote_invalid_entries(payload)
    quality_note = "v4：策略信号在收盘后排队，组合账本于下一交易日开盘结算并按收盘价估值"
    if demoted:
        quality_note += f"；{len(demoted)} 个策略写盘校验未通过已隔离: {', '.join(demoted)}"
    return _write_signal_snapshot(
        trading_date,
        payload,
        data_quality={"note": quality_note},
    )


INDEX_CODES = ["sh000001", "sz399001", "sz399006", "sh000300", "sh000905"]


def collect_index_daily(trading_date: str) -> Path:
    """A3：五个指数日线（sparkline 与组合基准用）。全量重写 parquet。

    新浪源（stock_zh_index_daily）当日 bar 可能滞后缺失（2026-09-11 实测：
    16:45 收盘后抓取仍无当日行，导致组合 benchmark_nav 当天缺席）。
    缺失时用腾讯源（stock_zh_index_daily_tx，实测当日即有）补该日一行；
    TX 无 volume 列（amount 语义不同不可混用），volume 置 NaN 留空，
    由导出层转 null。两源都无当日行则保持原行为（字段缺席，绝不编造）。
    """
    import datetime

    import akshare as ak
    import pandas as pd

    from .io import DATA_ROOT

    target = datetime.date.fromisoformat(trading_date)
    frames = []
    for code in INDEX_CODES:
        df = ak.stock_zh_index_daily(symbol=code)
        df["code"] = code
        frame = df[["code", "date", "open", "high", "low", "close", "volume"]]
        dates = {str(day)[:10] for day in frame["date"]}
        if trading_date not in dates:
            patch = _tx_index_patch(ak, code, target)
            if patch is not None:
                frame = pd.concat([frame, pd.DataFrame([patch])], ignore_index=True)
        frames.append(frame)
    path = DATA_ROOT / "market" / "index_daily.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.concat(frames, ignore_index=True).to_parquet(path, index=False)
    return path


def _tx_index_patch(ak, code: str, target_date) -> dict | None:
    """腾讯指数日线中取目标交易日一行（新浪缺当日 bar 时的补源）；无则 None。

    TX 无 volume 列——置 NaN 留空（导出层转 null），不把 amount 冒充成交量。
    """
    try:
        tx = ak.stock_zh_index_daily_tx(symbol=code)
    except Exception:
        return None
    rows = tx[tx["date"] == target_date]
    if rows.empty:
        return None
    row = rows.iloc[0]
    return {
        "code": code,
        "date": target_date,
        "open": float(row["open"]),
        "high": float(row["high"]),
        "low": float(row["low"]),
        "close": float(row["close"]),
        "volume": float("nan"),
    }
