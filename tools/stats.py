"""统计口径唯一实现（backtest-tools spec §5）。

输入净值 Series（index=交易日升序）。rf=0、年化 252 交易日，与 eval_001/validate_sector_momentum 口径一致。
"""
from __future__ import annotations

import pandas as pd

TRADING_DAYS = 252
RISK_FREE = 0.0


def daily_returns(equity: pd.Series) -> pd.Series:
    return equity.pct_change().dropna()


def cagr(equity: pd.Series) -> float | None:
    if len(equity) < 2 or equity.iloc[0] <= 0:
        return None
    n = len(equity) - 1
    return float((equity.iloc[-1] / equity.iloc[0]) ** (TRADING_DAYS / n) - 1)


def sharpe(equity: pd.Series) -> float | None:
    r = daily_returns(equity)
    if len(r) < 2:
        return None
    std = float(r.std(ddof=0))
    return float(r.mean() / std * (TRADING_DAYS ** 0.5)) if std else None


def max_drawdown(equity: pd.Series) -> float | None:
    if len(equity) < 2:
        return None
    return float((1 - equity / equity.cummax()).max())


def _aligned(eq_s: pd.Series, eq_b: pd.Series | None) -> pd.DataFrame:
    if eq_b is None:
        return eq_s.to_frame("s")
    return pd.concat([eq_s, eq_b], axis=1, join="inner").dropna()


def monthly_excess_t(eq_s: pd.Series, eq_b: pd.Series) -> dict | None:
    """月度超额 t 检验：自然月月末净值 → 月收益差 → t = mean/(std/√n)。"""
    aligned = _aligned(eq_s, eq_b)
    if len(aligned) < 3:
        return None
    ms = aligned.iloc[:, 0].resample("ME").last().dropna()
    mb = aligned.iloc[:, 1].resample("ME").last().dropna()
    rs, rb = ms.pct_change().dropna(), mb.pct_change().dropna()
    d = (rs - rb).dropna()
    if len(d) < 2:
        return None
    sd = float(d.std(ddof=1))
    t = float(d.mean() / (sd / len(d) ** 0.5)) if sd else None
    return {"t": t, "n": int(len(d)), "mean_monthly_excess": float(d.mean())}


def summarize(eq_s: pd.Series, eq_b: pd.Series | None = None,
              in_sample_end: str | None = None) -> dict:
    """统一统计输出：全期（+样本内外分段）+ 月度超额 t。"""

    def _block(eq: pd.Series) -> dict:
        return {"annual_return": cagr(eq), "sharpe": sharpe(eq),
                "max_drawdown": max_drawdown(eq), "total_return": float(eq.iloc[-1] / eq.iloc[0] - 1)}

    aligned = _aligned(eq_s, eq_b) if eq_b is not None else eq_s.to_frame("s")
    s_al, b_al = aligned.iloc[:, 0], (aligned.iloc[:, 1] if aligned.shape[1] > 1 else None)

    out: dict = {"strategy": _block(s_al)}
    if b_al is not None:
        out["benchmark"] = _block(b_al)
        cs, cb = cagr(s_al), cagr(b_al)
        out["excess_return"] = (cs - cb) if (cs is not None and cb is not None) else None
        met = monthly_excess_t(s_al, b_al)
        if met:
            out["monthly_excess_t"] = met
    if in_sample_end:
        cut = pd.Timestamp(in_sample_end)
        for name, seg in (("in_sample", aligned[aligned.index <= cut]),
                          ("out_sample", aligned[aligned.index > cut])):
            if len(seg) >= 2:
                ss, sb = seg.iloc[:, 0], (seg.iloc[:, 1] if seg.shape[1] > 1 else None)
                blk: dict = {"strategy": _block(ss)}
                if sb is not None:
                    blk["benchmark"] = _block(sb)
                    cs, cb = cagr(ss), cagr(sb)
                    blk["excess_return"] = (cs - cb) if (cs is not None and cb is not None) else None
                out[name] = blk
    return out
