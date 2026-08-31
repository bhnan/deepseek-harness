"""idea_004 短期反转效应 —— BacktestEngine 正式回测（周频版，修复 week 检测 bug）。"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from backtest.data import MarketData
from backtest.engine import BacktestEngine

ROOT = Path(__file__).resolve().parent.parent
STOCK_DIR = ROOT / "data" / "stock" / "daily"
B1_STATE = ROOT / "data" / "stock" / "b1_state.json"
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


def load_opens(symbols: list[str]) -> pd.DataFrame:
    frames = {}
    for sym in symbols:
        p = STOCK_DIR / sym / "hfq.parquet"
        if not p.exists():
            continue
        df = pd.read_parquet(p)
        if df.empty or "open" not in df.columns:
            continue
        s = df.set_index("date")["open"].astype(float)
        s.index = pd.to_datetime(s.index)
        frames[sym] = s
    opens = pd.DataFrame(frames).sort_index()
    return opens[opens.index >= PERIOD[0] - pd.Timedelta(days=10)]


def make_weekly_strategy(all_calendar, top_pct=0.1, lookback=5):
    """周频策略工厂。

    all_calendar: 完整的交易日历（DatetimeIndex），用于判断"本周最后一个交易日"
    """
    current_holdings = []

    def strategy(view, day):
        nonlocal current_holdings

        closes_view = view.prices()
        if len(closes_view) < lookback + 1:
            current_holdings = []
            return []

        # 用完整日历判断今天是否本周最后一个交易日
        if day in all_calendar:
            pos = all_calendar.get_loc(day)
            is_last_of_week = (
                pos == len(all_calendar) - 1 or
                all_calendar[pos + 1].isocalendar()[1] != day.isocalendar()[1] or
                all_calendar[pos + 1].year != day.year
            )
        else:
            is_last_of_week = False

        if is_last_of_week:
            # 过去 lookback 日收益
            ret = closes_view.iloc[-1] / closes_view.iloc[-lookback - 1] - 1.0
            ret = ret.dropna()
            if len(ret) >= 20:
                cutoff = ret.quantile(top_pct)
                current_holdings = ret[ret <= cutoff].index.tolist()
            else:
                current_holdings = []
        # 非信号日：保持昨日持仓不变

        return list(current_holdings)

    return strategy


def run():
    pool = load_pool()
    print(f"B1 池 {len(pool)} 只，加载日线...")
    closes = load_closes(pool)
    opens = load_opens(pool)
    common_cols = closes.columns.intersection(opens.columns)
    closes = closes[common_cols]
    opens = opens[common_cols]
    print(f"可用 {closes.shape[1]} 只，{closes.index[0].date()} ~ {closes.index[-1].date()}")

    data = MarketData(closes, opens)
    engine = BacktestEngine(data)

    # 引擎内部日历 = closes 在 PERIOD 范围内的所有日期
    calendar = pd.DatetimeIndex([d for d in closes.index if PERIOD[0] <= d <= PERIOD[1]])
    print(f"交易日历: {len(calendar)} 天")

    strategy_fn = make_weekly_strategy(calendar, top_pct=0.1, lookback=5)
    print("运行回测（周频调仓 + 引擎护栏）...")
    result = engine.run(strategy_fn, PERIOD[0], PERIOD[1])

    eq = result.equity
    total_days = len(eq)
    cagr = (float(eq.iloc[-1]) ** (252 / max(total_days - 1, 1)) - 1.0) * 100
    vol = eq.pct_change().dropna().std() * (252 ** 0.5) * 100
    sharpe = (cagr / vol) if vol > 0 else 0
    max_dd = (eq / eq.cummax() - 1.0).min() * 100

    filled = [t for t in result.trades if t.reason == "filled"]
    rejected = [t for t in result.trades if t.reason == "limit_up_rejected"]
    skipped = [t for t in result.trades if t.reason == "suspended_skipped"]

    # 统计每周信号次数（实际换仓日）
    signal_days = len(set(t.date for t in filled if t.side == "buy"))
    buys_per_signal = len([t for t in filled if t.side == "buy"]) / max(signal_days, 1)

    report = {
        "idea": "idea_004",
        "title": "短期反转效应 — BacktestEngine 周频版 ✅（bug 已修）",
        "universe": f"B1 池 {closes.shape[1]} 只",
        "engine": {
            "class": "BacktestEngine",
            "guardrails": ["t+1_execution", "limit_up_reject", "suspend_skip", "t_plus_1", "PIT"],
            "leak_check": result.guardrails.get("leak_check"),
        },
        "strategy": {
            "signal": f"过去5日跌幅最深{10}%，等权持有",
            "frequency": "周频（每周最后一个交易日生成信号）",
            "costs": "买入5bp + 卖出15bp + 印花税5bp",
        },
        "period": f"{PERIOD[0].date()} ~ {PERIOD[1].date()}（{total_days} 交易日）",
        "performance": {
            "cumulative_return_pct": round((float(eq.iloc[-1]) - 1) * 100, 2),
            "annualized_return_pct": round(cagr, 2),
            "annualized_volatility_pct": round(vol, 2),
            "sharpe_ratio": round(sharpe, 2),
            "max_drawdown_pct": round(max_dd, 2),
        },
        "trades": {
            "total": len(result.trades),
            "filled": len(filled),
            "limit_up_rejected": len(rejected),
            "suspended_skipped": len(skipped),
            "unique_signal_days": signal_days,
            "avg_buys_per_signal_day": round(buys_per_signal, 1),
        },
        "guardrails": result.guardrails,
    }

    print(json.dumps(report, ensure_ascii=False, indent=2))

    out_dir = ROOT / "lab" / "backtests" / "short_term_reversal_weekly_engine"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    eq.index.name = "date"
    eq.to_csv(out_dir / "equity_curve.csv", header=True)
    with open(out_dir / "trades.csv", "w") as fh:
        fh.write("date,symbol,side,price,reason\n")
        for t in result.trades:
            fh.write(f"{t.date.date()},{t.symbol},{t.side},{t.price},{t.reason}\n")

    print(f"\n结果保存到 {out_dir}")
    return report


if __name__ == "__main__":
    run()