"""idea_004 短期反转效应（Short Term Reversal）快速验证。

假设：过去 5 个交易日跌幅最深的 10% 个股（"跌幅最深"组）在未来 5 日跑赢大盘。
文献 Sharpe ~0.816。用 B1 池个股日线 + 中证500 基准。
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


def load_closes(symbols: list[str]) -> pd.DataFrame:
    frames = {}
    for sym in symbols:
        p = STOCK_DIR / sym / "hfq.parquet"
        if not p.exists():
            continue
        df = pd.read_parquet(p)
        if df.empty or "close" not in df.columns:
            continue
        s = df.set_index("date")["close"].astype(float)
        s.index = pd.to_datetime(s.index)
        frames[sym] = s
    closes = pd.DataFrame(frames).sort_index()
    return closes[closes.index >= PERIOD[0] - pd.Timedelta(days=10)]


def load_benchmark() -> pd.Series:
    df = pd.read_parquet(INDEX_DAILY)
    z = df[df["code"] == "sh000905"].set_index("date")["close"].astype(float)
    z.index = pd.to_datetime(z.index)
    return z.sort_index()


def run():
    pool = load_pool()
    closes = load_closes(pool)
    bench = load_benchmark()
    print(f"B1 池 {len(pool)} 只，可用 {closes.shape[1]} 只，{closes.index[0].date()} ~ {closes.index[-1].date()}")

    # 每月第一个交易日滚动做截面排序
    # 简化：每周五做排序，下周一到下周五持有
    dates = closes.index
    # 取每周最后一个交易日做排序日
    weekly_dates = []
    for w, grp in closes.resample("W-FRI"):
        if not grp.empty:
            weekly_dates.append(grp.index[-1])

    # 过滤在 PERIOD 范围内
    weekly_dates = [d for d in weekly_dates if PERIOD[0] <= d <= PERIOD[1]]

    # 回测：每排序日收盘，计算过去 5 日收益，取最低 10%（反转腿）
    # 持有 5 个交易日（t+1 开盘买入，t+5 收盘卖出）
    all_strat_rets = []
    all_bench_rets = []

    for sort_date in weekly_dates:
        # 过去 5 日收益
        try:
            idx = dates.get_loc(sort_date)
        except KeyError:
            continue
        if idx < 5:
            continue
        past5 = closes.iloc[idx - 5:idx + 1]  # 含排序日
        if len(past5) < 6:
            continue

        ret5 = past5.iloc[-1] / past5.iloc[0] - 1.0
        ret5 = ret5.dropna()
        if len(ret5) < 20:
            continue

        # 最低 10% 分位
        cutoff = ret5.quantile(0.1)
        losers = ret5[ret5 <= cutoff].index.tolist()
        if not losers:
            continue

        # 未来 5 个交易日
        if idx + 5 >= len(dates):
            continue
        entry_date = dates[idx + 1]
        exit_date = dates[idx + 5]

        # 策略收益（等权，买入持有）
        strat_ret = 0.0
        count = 0
        for sym in losers:
            try:
                entry_p = closes.loc[entry_date, sym]
                exit_p = closes.loc[exit_date, sym]
                if pd.notna(entry_p) and pd.notna(exit_p) and entry_p > 0:
                    strat_ret += (exit_p / entry_p - 1.0)
                    count += 1
            except (KeyError, ValueError):
                continue

        if count < 3:
            continue

        strat_ret = strat_ret / count

        # 同期基准收益
        try:
            bench_entry = bench.loc[entry_date]
            bench_exit = bench.loc[exit_date]
            bench_ret = bench_exit / bench_entry - 1.0
        except (KeyError, ValueError):
            continue

        all_strat_rets.append(strat_ret)
        all_bench_rets.append(bench_ret)

    if not all_strat_rets:
        print("无有效交易信号")
        return

    strat_ret_s = pd.Series(all_strat_rets)
    bench_ret_s = pd.Series(all_bench_rets)

    # 汇总统计
    win_rate = (strat_ret_s > 0).mean()
    excess = strat_ret_s - bench_ret_s

    report = {
        "idea": "idea_004",
        "title": "短期反转效应（Short Term Reversal）",
        "universe": "B1 池（~499 只）",
        "sort_frequency": "周频（每周最后一个交易日）",
        "holding_period": "未来 5 个交易日",
        "signal": "过去 5 日跌幅最深 10%（等权做多）",
        "benchmark": "中证500",
        "period": f"{PERIOD[0].date()} ~ {PERIOD[1].date()}",
        "total_trades": len(all_strat_rets),
        "strategy_avg_return_pct_5d": round(float(strat_ret_s.mean() * 100), 4),
        "benchmark_avg_return_pct_5d": round(float(bench_ret_s.mean() * 100), 4),
        "excess_avg_return_pct_5d": round(float(excess.mean() * 100), 4),
        "strategy_win_rate_pct": round(float(win_rate * 100), 2),
        "strategy_annualized_return_pct": round(float(strat_ret_s.mean() * 252 / 5 * 100), 2),
        "excess_annualized_pct": round(float(excess.mean() * 252 / 5 * 100), 2),
        "strategy_volatility_annualized_pct": round(float(strat_ret_s.std() * (252 / 5)**0.5 * 100), 2),
        "excess_sharpe": (
            round(float(excess.mean() / excess.std() * (252 / 5)**0.5), 2)
            if excess.std() > 0 else 0
        ),
        "conclusion": "",
    }

    if report["excess_sharpe"] > 0.5:
        report["conclusion"] = "✅ 短期反转有效：跌幅最深组的超额显著"
    elif report["excess_sharpe"] > 0:
        report["conclusion"] = "⚠️ 短期反转有正向超额但不显著"
    else:
        report["conclusion"] = "❌ 短期反转不成立：跌幅最深组跑输基准"

    print(json.dumps(report, ensure_ascii=False, indent=2))

    out_dir = ROOT / "lab" / "backtests" / "short_term_reversal_idea004"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

    return report


if __name__ == "__main__":
    run()