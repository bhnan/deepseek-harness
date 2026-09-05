"""因子诊断（iter2 P2）：rank-IC / 因子相关 / 行业中性化（两种形态）。

全部为横截面统计，直接复用 factor_signal.rank 的求值语义（全池取值，
不重新发明 factor_value 路径）。挂入 _run_template 的调仓日循环，随主回测
一同产出；不单独跑引擎，开销可控（spearman 相关 vs 全池 N ≈ 499 很小）。

依赖（用户 2026-09-05 批准，spec §11 已更新）：scipy（Spearman 秩相关 + 显著性 p）。
"""
from __future__ import annotations

# 因子相关矩阵的参考因子（诊断默认对照系）；面板类 metric 会被 run_backtest
# 并入装载并集（spec §10 规则 3：单一事实来源，避免按需取数漏装）
REF_FACTORS: list[dict] = [
    {"metric": "return", "args": {"window": 20}},
    {"metric": "volatility", "args": {"window": 20}},
    {"metric": "market_cap", "args": {}},
    {"metric": "pe_ttm", "args": {}},
]

import math

import pandas as pd

from backtest import factor_signal
from backtest.dsl import factor_value


def _spearman(a: pd.Series, b: pd.Series) -> tuple[float, float | None]:
    """Spearman 秩相关（scipy 原生，返回 (corr, p_value)）。

    p_value 为双尾显著性；样本过小时 scipy 可能返回 NaN → None。
    """
    try:
        from scipy.stats import spearmanr
    except ImportError:
        # 兜底：rank → Pearson（无 scipy 时语义等价，p 值置 None）
        ra, rb = a.rank(), b.rank()
        return float(ra.corr(rb)), None
    corr, p = spearmanr(a, b)
    if corr != corr:
        return float("nan"), None
    p = float(p) if p == p else None
    return float(corr), p


def _full_factor_values(view, factor: dict, symbols: list[str]) -> dict[str, float]:
    """全池因子值（NaN/异常跳过）。复用 factor_signal.rank 语义（rank 内部 factor_value）。"""
    ranked = factor_signal.rank(view, factor, symbols, len(symbols), "desc")
    return {s: v for s, v in ranked}


def rank_ic(data, covered: list[str], days, reb_days: set, factor: dict,
            horizons: list[int] = (1, 5, 20), sample_every: int = 1,
            on_view=None) -> dict:
    """调仓日横截面 rank-IC：因子值与未来 h 日收益的 Spearman 相关。

    返回 {h1|h5|h20: {mean, std, ir, pos_ratio, n_periods}}；样本不足的 horizon 记
    {mean:null, note:"样本不足"} 并计入 warnings（由调用方聚合）。
    """
    closes = data.closes
    out: dict = {}
    for h in horizons:
        ics: list[float] = []
        ps: list[float] = []
        # 每个调仓日（可抽样）
        for i, day in enumerate(sorted(reb_days)):
            if sample_every > 1 and i % sample_every != 0:
                continue
            view = data.as_of(day)
            if on_view is not None:
                on_view(view)
            vals = _full_factor_values(view, factor, covered)
            if len(vals) < 3:
                continue
            pos = closes.index.get_loc(day)
            fwd_idx = pos + h
            if fwd_idx >= len(closes.index):
                continue
            fwd_day = closes.index[fwd_idx]
            fwd = closes.loc[fwd_day]
            pairs = []
            for s, v in vals.items():
                if s not in closes.columns:
                    continue
                cur = closes.loc[day, s]
                fut = fwd.get(s)
                if cur is None or fut is None:
                    continue
                if pd.isna(cur) or pd.isna(fut) or cur == 0 or pd.isna(v):
                    continue
                ret = fut / cur - 1.0
                if ret != ret or math.isinf(ret):   # 防御 NaN/Inf
                    continue
                pairs.append((v, ret))
            if len(pairs) >= 3:
                a = pd.Series([p[0] for p in pairs])
                b = pd.Series([p[1] for p in pairs])
                ic, pv = _spearman(a, b)
                if ic == ic:  # 非 NaN
                    ics.append(float(ic))
                    if pv is not None:
                        ps.append(pv)
        if len(ics) >= 2:
            s = pd.Series(ics)
            mean = float(s.mean())
            std = float(s.std(ddof=1)) if len(ics) > 1 else 0.0
            out[f"h{h}"] = {
                "mean": round(mean, 4),
                "std": round(std, 4),
                "ir": round(mean / std, 4) if std else None,
                "pos_ratio": round(float((s > 0).mean()), 4),
                "mean_p": (round(float(pd.Series(ps).mean()), 4) if ps else None),
                "sig_ratio": (round(float((pd.Series(ps) < 0.05).mean()), 4) if ps else None),
                "n_periods": len(ics),
            }
        else:
            out[f"h{h}"] = {"mean": None, "note": "样本不足", "n_periods": len(ics)}
    return out


def factor_corr(view, factor: dict, ref_factors: list[dict], symbols: list[str]) -> dict:
    """单决策日横截面因子相关矩阵（Spearman）。

    返回 {names: [...], matrix: [[...]]}，对角线恒 1；某因子全 NaN 时该行列记 None。
    名字含 args 窗口（如 return(5)）以区分同 metric 不同窗口。
    """
    def _label(f: dict) -> str:
        m = f.get("metric", "?")
        w = (f.get("args") or {}).get("window")
        return f"{m}({w})" if w else m

    factors = [factor] + list(ref_factors)
    names = [_label(f) for f in factors]
    values = [_full_factor_values(view, f, symbols) for f in factors]
    n = len(factors)
    matrix: list[list] = [[1.0 if i == j else None for j in range(n)] for i in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            common = [s for s in symbols if s in values[i] and s in values[j]]
            if len(common) >= 3:
                a = pd.Series([values[i][s] for s in common])
                b = pd.Series([values[j][s] for s in common])
                c, _ = _spearman(a, b)
                c = float(c) if c == c else None
            else:
                c = None
            matrix[i][j] = c
            matrix[j][i] = c
    return {"names": names, "matrix": matrix}


def _rank_within(df: pd.DataFrame) -> pd.Series:
    """组内百分位排名（0~1，越大越强）。"""
    r = df.rank(pct=True)
    return r


def _neutralize(df: pd.DataFrame) -> pd.Series:
    """组内去均值（行业中性化：原值 - 组均值）。"""
    return df - df.mean()


def industry_adjust(values: dict[str, float], industry_map: dict[str, str],
                    mode: str) -> dict:
    """行业中性化（两种形态，spec P2）。

    mode="industry_rank"  → 组内百分位排名
    mode="industry_neutral" → 组内去均值
    返回 {values: {symbol: 调整后值}, na_count: 无行业归属的股票数}。
    """
    if mode not in ("industry_rank", "industry_neutral"):
        return {"values": values, "na_count": 0}
    df = pd.Series(values, dtype="float64")
    ind = pd.Series({s: industry_map.get(s) for s in df.index})
    grp = pd.DataFrame({"v": df, "ind": ind})
    na_count = int(grp["ind"].isna().sum())
    fn = _rank_within if mode == "industry_rank" else _neutralize
    if grp["ind"].isna().all():
        out = df
    else:
        out = grp.groupby("ind")["v"].transform(lambda g: fn(g) if len(g) >= 2 else g)
    return {"values": {s: (None if v != v else float(v)) for s, v in out.items()},
            "na_count": na_count}


def run_diagnostics(data, covered: list[str], days, reb_days: set, factor: dict,
                    industry_map: dict[str, str] | None = None,
                    industry_mode: str = "none",
                    ic_horizons: list[int] = (1, 5, 20)) -> dict:
    """完整诊断包（供 _run_template 调用）。

    返回 diagnostics dict（spec §6）：rank_ic + factor_corr（调仓日末次采样）
    + industry_rank|industry_neutral（形态参数切换）+ warnings 内嵌字段。
    """
    sample_day = sorted(reb_days)[-1] if reb_days else (days[-1] if len(days) else None)
    out: dict = {}
    # 1) rank-IC
    ics = rank_ic(data, covered, days, reb_days, factor, horizons=list(ic_horizons))
    out["rank_ic"] = ics
    # 2) 因子相关（末次调仓日）
    ref_factors = REF_FACTORS
    corr = None
    if sample_day is not None:
        view = data.as_of(sample_day)
        try:
            corr = factor_corr(view, factor, ref_factors, covered)
        except Exception:
            corr = None
    if corr is not None:
        out["factor_corr"] = corr
    # 3) 行业中性化（两种形态按参数切换）
    if industry_mode in ("industry_rank", "industry_neutral") and sample_day is not None:
        view = data.as_of(sample_day)
        vals = _full_factor_values(view, factor, covered)
        adj = industry_adjust(vals, industry_map or {}, industry_mode)
        out[industry_mode] = {"na_count": adj["na_count"]}
    return out
