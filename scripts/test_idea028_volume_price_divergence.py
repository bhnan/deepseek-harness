"""idea_028 缩量上涨见顶（Volume-Price Divergence）快速验证。

假设：上涨（5日收益 > 2%）且缩量（5日均量 / 20日均量 < 0.8）的个股，
后续 5 日表现弱于基准（"缩量上涨"是看空信号）。
对照：放量上涨（缩量上涨的反面）、温和上涨、缩量下跌。
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
STOCK_DIR = ROOT / "data" / "stock" / "daily"
B1_STATE = ROOT / "data" / "stock" / "b1_state.json"
INDEX_DAILY = ROOT / "data" / "market" / "index_daily.parquet"
PERIOD = (pd.Timestamp("2020-01-01"), pd.Timestamp("2026-08-28"))


def load_pool() -> list[str]:
    state = json.loads(B1_STATE.read_text(encoding="utf-8"))
    return [s for s in state.get("done", []) if s not in state.get("failed", [])]


def load_data(symbols: list[str]):
    close_frames = {}
    vol_frames = {}
    for sym in symbols:
        p = STOCK_DIR / sym / "hfq.parquet"
        if not p.exists():
            continue
        df = pd.read_parquet(p)
        if df.empty or "close" not in df.columns:
            continue
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date")
        close_frames[sym] = df["close"].astype(float)
        if "volume" in df.columns:
            vol_frames[sym] = df["volume"].astype(float)
    closes = pd.DataFrame(close_frames).sort_index()
    volumes = pd.DataFrame(vol_frames).sort_index()
    # 对齐索引
    common_idx = closes.index.intersection(volumes.index)
    closes = closes.loc[common_idx]
    volumes = volumes.loc[common_idx]
    return closes, volumes


def load_benchmark() -> pd.Series:
    df = pd.read_parquet(INDEX_DAILY)
    z = df[df["code"] == "sh000905"].set_index("date")["close"].astype(float)
    z.index = pd.to_datetime(z.index)
    return z.sort_index()


def run():
    pool = load_pool()
    closes, volumes = load_data(pool)
    bench = load_benchmark()
    print(f"B1 池 {len(pool)} 只，可用 {closes.shape[1]} 只，共 {len(closes)} 个交易日")

    # 每交易日做截面
    results = {
        "shrink_up": [],   # 缩量上涨
        "expand_up": [],   # 放量上涨
        "shrink_down": [], # 缩量下跌
        "mild_up": [],     # 温和上涨（量正常）
    }
    dates = closes.index

    for i in range(25, len(dates) - 5):
        today = dates[i]

        # 条件需要 20 日均量 + 5 日收益
        past20_vol = volumes.iloc[i - 20:i + 1]
        past5_close = closes.iloc[i - 5:i + 1]
        past5_vol = volumes.iloc[i - 5:i + 1]

        # 5 日收益
        ret5 = past5_close.iloc[-1] / past5_close.iloc[0] - 1.0

        # 5日均量 / 20日均量
        vol5 = past5_vol.mean()
        vol20 = past20_vol.mean()
        vol_ratio = vol5 / vol20

        # 未来 5 日收益
        future_close = closes.iloc[i + 1:i + 6]
        if len(future_close) < 5:
            continue
        fwd_ret = future_close.iloc[-1] / future_close.iloc[0] - 1.0

        # 同期基准收益
        entry_date = dates[i + 1]
        exit_date = dates[i + 5]
        try:
            bench_ret = bench.loc[exit_date] / bench.loc[entry_date] - 1.0
        except (KeyError, ValueError):
            continue

        excess = fwd_ret - bench_ret

        # 分类
        for sym in closes.columns:
            r5 = ret5.get(sym)
            vr = vol_ratio.get(sym)
            fr = fwd_ret.get(sym)
            if pd.isna(r5) or pd.isna(vr) or pd.isna(fr):
                continue
            ex = fr - bench_ret

            if r5 > 0.02 and vr < 0.8:
                results["shrink_up"].append(ex)
            elif r5 > 0.02 and vr > 1.2:
                results["expand_up"].append(ex)
            elif r5 < -0.02 and vr < 0.8:
                results["shrink_down"].append(ex)
            elif 0 < r5 <= 0.02:
                results["mild_up"].append(ex)

    def describe(arr, label):
        if not arr:
            return {"label": label, "count": 0}
        s = pd.Series(arr)
        return {
            "label": label,
            "count": len(s),
            "mean_excess_pct": round(float(s.mean() * 100), 4),
            "win_rate_pct": round(float((s > 0).mean() * 100), 2),
            "std_excess_pct": round(float(s.std() * 100), 4),
            "t_stat": round(float(s.mean() / s.std() * (len(s))**0.5), 2) if s.std() > 0 else 0,
        }

    summaries = [
        describe(results["shrink_up"], "缩量上涨（r5>2%, vol_ratio<0.8）"),
        describe(results["expand_up"], "放量上涨（r5>2%, vol_ratio>1.2）"),
        describe(results["mild_up"],  "温和上涨（0<r5≤2%）"),
        describe(results["shrink_down"], "缩量下跌（r5<-2%, vol_ratio<0.8）"),
    ]

    report = {
        "idea": "idea_028",
        "title": "缩量上涨见顶（量价背离）",
        "universe": "B1 池（~499 只）",
        "benchmark": "中证500",
        "period": f"{PERIOD[0].date()} ~ {PERIOD[1].date()}",
        "groups": summaries,
        "conclusion": "",
    }

    shrink_up = describe(results["shrink_up"], "")
    if shrink_up["count"] > 0:
        if shrink_up["mean_excess_pct"] < -0.1 and shrink_up["t_stat"] < -1.96:
            report["conclusion"] = "✅ 缩量上涨见顶成立：缩量上涨组未来 5 日显著跑输基准"
        elif shrink_up["mean_excess_pct"] < 0:
            report["conclusion"] = "⚠️ 缩量上涨有负向超额但未达显著"
        else:
            report["conclusion"] = "❌ 缩量上涨见顶不成立：缩量上涨组未跑输基准"

    print(json.dumps(report, ensure_ascii=False, indent=2))

    out_dir = ROOT / "lab" / "backtests" / "volume_price_divergence_idea028"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

    return report


if __name__ == "__main__":
    run()