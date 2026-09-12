"""idea_015 指数层面第一轮检验：原油（FRED 现货）滞后收益能否预测 A 股指数收益。

检验设计（严格映射：油价观测日 D → A 股下一交易日 T，无未来函数）：
  1) 日度：corr(r_oil(D), r_index(T))；油价涨/跌日后次日指数收益条件均值差（Welch t）
  2) 月度：r_index(月M+1) ~ a + b·r_oil(月M)，OLS beta/t/R²
  3) 月度择时：油跌月后持多 / 油涨月后持多（文献方向：油涨→未来收益低）vs 买入持有；
     全样本 + 前后半段
  4) 多期限 h∈{1,5,10,20,60}：h 日油价收益 → 未来 h 日指数收益；
     非重叠采样（锚点间隔 ≥h 个交易日）避免重叠样本 t 值虚高
数据：data/macro/oil/*.parquet（FRED 单源）+ data/market/index_daily.parquet
输出：stdout 摘要 + lab/backtests/idea_015_oil_equity/results.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OIL_DIR = ROOT / "data" / "macro" / "oil"
OUT_DIR = ROOT / "lab" / "backtests" / "idea_015_oil_equity"
INDEXES = ["sh000300", "sh000905", "sh000001"]
OILS = {"wti": "wti_spot_fred.parquet", "brent": "brent_spot_fred.parquet"}


def load_data():
    cal = pd.DatetimeIndex(json.load(open(ROOT / "data" / "calendar" / "trade_dates.json"))).sort_values()
    idx = pd.read_parquet(ROOT / "data" / "market" / "index_daily.parquet")
    idx["date"] = pd.to_datetime(idx["date"])
    oils = {}
    for name, f in OILS.items():
        df = pd.read_parquet(OIL_DIR / f)
        df["date"] = pd.to_datetime(df["date"])
        oils[name] = df.set_index("date")["close"].sort_index()
    return cal, idx, oils


def next_ashare_day(oil_dates: pd.DatetimeIndex, cal: pd.DatetimeIndex) -> pd.Series:
    """油价观测日 D → 严格大于 D 的下一个 A 股交易日。"""
    pos = cal.searchsorted(oil_dates, side="right")
    ok = pos < len(cal)
    return pd.Series(pd.NaT, index=oil_dates).where(~ok, pd.Series(cal[np.clip(pos, 0, len(cal) - 1)], index=oil_dates)).where(ok)


def ols_t(x: np.ndarray, y: np.ndarray):
    """单变量 OLS：返回 (beta, t, r2, n)。"""
    mask = ~(np.isnan(x) | np.isnan(y))
    x, y = x[mask], y[mask]
    n = len(x)
    if n < 10:
        return np.nan, np.nan, np.nan, n
    xb, yb = x.mean(), y.mean()
    sxx = ((x - xb) ** 2).sum()
    beta = ((x - xb) * (y - yb)).sum() / sxx
    alpha = yb - beta * xb
    resid = y - alpha - beta * x
    sigma2 = (resid ** 2).sum() / (n - 2)
    t = beta / np.sqrt(sigma2 / sxx)
    r2 = 1 - (resid ** 2).sum() / ((y - yb) ** 2).sum()
    return beta, t, r2, n


def welch_t(a: np.ndarray, b: np.ndarray):
    a, b = a[~np.isnan(a)], b[~np.isnan(b)]
    if len(a) < 5 or len(b) < 5:
        return np.nan
    return (a.mean() - b.mean()) / np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))


def perf(r: pd.Series, periods_per_year: int = 12):
    r = r.dropna()
    n = len(r)
    if n < 6:
        return {}
    total = (1 + r).prod() - 1
    ann = (1 + total) ** (periods_per_year / n) - 1
    vol = r.std(ddof=1) * np.sqrt(periods_per_year)
    sharpe = r.mean() / r.std(ddof=1) * np.sqrt(periods_per_year) if r.std(ddof=1) > 0 else np.nan
    cum = (1 + r).cumprod()
    maxdd = (cum / cum.cummax() - 1).min()
    return {"n": int(n), "total": round(float(total), 4), "ann": round(float(ann), 4),
            "vol": round(float(vol), 4), "sharpe": round(float(sharpe), 3), "maxdd": round(float(maxdd), 4)}


def run_daily(oil: pd.Series, close: pd.Series, cal: pd.DatetimeIndex, split: pd.Timestamp):
    t_map = next_ashare_day(oil.index, cal).dropna()
    t_map = t_map[t_map <= close.index.max()]
    oil_ret = oil.pct_change()
    idx_ret = close.pct_change()
    df = pd.DataFrame({"oil_ret": oil_ret, "t": t_map}).dropna()
    df["idx_ret"] = df["t"].map(idx_ret)
    df = df.dropna()
    beta, t, r2, n = ols_t(df["oil_ret"].values, df["idx_ret"].values)
    up = df.loc[df["oil_ret"] > 0, "idx_ret"].values
    dn = df.loc[df["oil_ret"] < 0, "idx_ret"].values
    out = {
        "n": n, "pearson": round(float(df["oil_ret"].corr(df["idx_ret"])), 4),
        "spearman": round(float(df["oil_ret"].corr(df["idx_ret"], method="spearman")), 4),
        "beta": round(float(beta), 6), "ols_t": round(float(t), 3), "r2": round(float(r2), 5),
        "mean_idx_ret_after_oil_up": round(float(np.nanmean(up)), 5),
        "mean_idx_ret_after_oil_down": round(float(np.nanmean(dn)), 5),
        "welch_t_up_vs_down": round(float(welch_t(up, dn)), 3),
    }
    h1, h2 = df[df.index <= split], df[df.index > split]
    for tag, sub in [("h1", h1), ("h2", h2)]:
        b, tt, r2s, nn = ols_t(sub["oil_ret"].values, sub["idx_ret"].values)
        out[f"{tag}"] = {"n": nn, "pearson": round(float(sub["oil_ret"].corr(sub["idx_ret"])), 4),
                         "ols_t": round(float(tt), 3), "span": f"{sub.index.min():%F}~{sub.index.max():%F}"}
    return out


def run_monthly(oil: pd.Series, close: pd.Series, split: pd.Timestamp):
    oil_m = oil.groupby(oil.index.to_period("M")).last().pct_change().dropna()
    idx_m = close.groupby(close.index.to_period("M")).last().pct_change().dropna()
    df = pd.DataFrame({"oil_lag": oil_m.shift(1), "idx": idx_m}).dropna()
    beta, t, r2, n = ols_t(df["oil_lag"].values, df["idx"].values)
    out = {"n": n, "pearson": round(float(df["oil_lag"].corr(df["idx"])), 4),
           "beta": round(float(beta), 4), "ols_t": round(float(t), 3), "r2": round(float(r2), 5),
           "span": f"{df.index.min()}~{df.index.max()}"}
    h1, h2 = df[df.index <= split.to_period("M")], df[df.index > split.to_period("M")]
    for tag, sub in [("h1", h1), ("h2", h2)]:
        b, tt, r2s, nn = ols_t(sub["oil_lag"].values, sub["idx"].values)
        out[f"{tag}"] = {"n": nn, "pearson": round(float(sub["oil_lag"].corr(sub["idx"])), 4),
                         "ols_t": round(float(tt), 3), "span": f"{sub.index.min()}~{sub.index.max()}"}
    # 月度择时：上月油跌 → 本月持多（文献方向）；反向对照
    for tag, cond in [("long_after_oil_down", df["oil_lag"] < 0), ("long_after_oil_up", df["oil_lag"] > 0)]:
        pos = cond.astype(float)
        out[tag] = perf(pos * df["idx"])
    out["buyhold"] = perf(df["idx"])
    return out


def run_horizons(oil: pd.Series, close: pd.Series, cal: pd.DatetimeIndex,
                 horizons=(1, 5, 10, 20, 60), split: pd.Timestamp = pd.Timestamp("2015-12-31")):
    """h 日油价收益 → 未来 h 日指数收益；非重叠采样（锚点间隔 ≥h 个交易日）。

    forward 口径与月度一致：信号在 T 日开盘前已知 → fwd = close(T+h-1)/close(T-1) - 1。
    """
    close = close.sort_index()
    dates, closes = close.index, close.values
    pos_map = pd.Series(np.arange(len(dates)), index=dates)
    t_map = next_ashare_day(oil.index, cal).dropna()
    t_map = t_map[t_map <= dates.max()]
    df = pd.DataFrame({"sig_date": t_map.index, "T": t_map.values})
    df["pos"] = df["T"].map(pos_map)
    df = df.dropna()
    df["pos"] = df["pos"].astype(int)
    df = df.sort_values("pos").reset_index(drop=True)

    out = {}
    for h in horizons:
        sig = oil.pct_change(h)
        s = df["sig_date"].map(sig)
        p = df["pos"].values
        fwd = np.full(len(df), np.nan)
        ok = (p >= 1) & (p + h - 1 < len(dates))
        fwd[ok] = closes[p[ok] + h - 1] / closes[p[ok] - 1] - 1
        work = pd.DataFrame({"sig_date": df["sig_date"].values, "sig": s.values,
                             "pos": p, "fwd": fwd}).dropna()
        # 非重叠：锚点间隔 ≥ h
        keep_pos, last = [], -10 ** 9
        for pos_, row in zip(work["pos"].values, work.itertuples(index=False)):
            if pos_ >= last + h:
                keep_pos.append(pos_)
                last = pos_
        work = work[work["pos"].isin(keep_pos)]
        beta, t, r2, n = ols_t(work["sig"].values, work["fwd"].values)
        entry = {"n": n, "pearson": round(float(work["sig"].corr(work["fwd"])), 4),
                 "spearman": round(float(work["sig"].corr(work["fwd"], method="spearman")), 4),
                 "beta": round(float(beta), 5), "ols_t": round(float(t), 3), "r2": round(float(r2), 5),
                 "mean_fwd_after_oil_up": round(float(work.loc[work["sig"] > 0, "fwd"].mean()), 5),
                 "mean_fwd_after_oil_down": round(float(work.loc[work["sig"] < 0, "fwd"].mean()), 5)}
        h2 = work[work["sig_date"] > split]
        b2, t2, _, n2 = ols_t(h2["sig"].values, h2["fwd"].values)
        entry["h2_2016plus"] = {"n": n2, "pearson": round(float(h2["sig"].corr(h2["fwd"])), 4),
                                "ols_t": round(float(t2), 3)}
        out[f"h{h}"] = entry
    return out


def main() -> int:
    cal, idx, oils = load_data()
    results = {"meta": {
        "idea": "idea_015", "test": "index_level_oil_lag_predictability",
        "alignment": "油价观测日 D → A 股下一交易日（严格 D+1）；月度=油月M收益→A股月M+1",
        "index_span": {c: f"{g['date'].min():%F}~{g['date'].max():%F}" for c, g in idx.groupby("code")},
    }}
    for oil_name, oil in oils.items():
        split = pd.Timestamp("2015-12-31")
        results[oil_name] = {}
        for code in INDEXES:
            close = idx[idx["code"] == code].set_index("date")["close"].sort_index()
            results[oil_name][code] = {
                "daily": run_daily(oil, close, cal, split),
                "monthly": run_monthly(oil, close, split),
                "horizons": run_horizons(oil, close, cal),
            }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2))
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
