"""idea_004 短期反转效应 —— 用 BacktestEngine 正式回测。

引擎信号接口：strategy(view, day) -> list[str] （目标持仓清单）
护栏（内置）：t+1 开盘执行、涨停拒单、停牌顺延、T+1 禁卖、PIT 物理隔离
"""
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
    """加载开盘价（引擎用 open 做 t+1 执行价）。"""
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


def make_strategy(top_pct=0.1, lookback=5):
    """返回 strategy( view, day ) -> list[str] 信号函数。

    top_pct：跌幅最深的前百分之几（0.1 = 前 10%）
    lookback：过去 N 日收益
    """
    def strategy(view, day):
        closes = view.prices()          # as_of 视图：未来行不可见
        if len(closes) < lookback + 1:
            return []

        # 过去 lookback 日收益
        ret = closes.iloc[-1] / closes.iloc[-lookback - 1] - 1.0
        ret = ret.dropna()
        if len(ret) < 20:
            return []

        # 跌幅最深的前 top_pct
        cutoff = ret.quantile(top_pct)
        losers = ret[ret <= cutoff].index.tolist()
        return losers

    return strategy


def run():
    pool = load_pool()
    print(f"B1 池 {len(pool)} 只，加载日线...")
    closes = load_closes(pool)
    opens = load_opens(pool)

    # 对齐（引擎要求 closes 和 opens 列一致）
    common_cols = closes.columns.intersection(opens.columns)
    closes = closes[common_cols]
    opens = opens[common_cols]
    print(f"可用 {closes.shape[1]} 只，{closes.index[0].date()} ~ {closes.index[-1].date()}")

    data = MarketData(closes, opens)
    engine = BacktestEngine(data)
    strategy_fn = make_strategy(top_pct=0.1, lookback=5)

    print("运行回测（引擎：t+1 执行 + 涨停/停牌/T+1 护栏）...")
    result = engine.run(strategy_fn, PERIOD[0], PERIOD[1])

    # 统计
    eq = result.equity
    total_days = len(eq)
    cagr = (float(eq.iloc[-1]) ** (252 / max(total_days - 1, 1)) - 1.0) * 100
    volatility = eq.pct_change().dropna().std() * (252 ** 0.5) * 100
    sharpe = (cagr / volatility) if volatility > 0 else 0
    max_dd = (eq / eq.cummax() - 1.0).min() * 100

    # 交易统计
    filled_trades = [t for t in result.trades if t.reason == "filled"]
    rejected_limit_up = [t for t in result.trades if t.reason == "limit_up_rejected"]
    suspended_skipped = [t for t in result.trades if t.reason == "suspended_skipped"]

    report = {
        "idea": "idea_004",
        "title": "短期反转效应（Short Term Reversal）— BacktestEngine 正式回测",
        "universe": f"B1 池 {closes.shape[1]} 只",
        "engine": {
            "class": "BacktestEngine",
            "guardrails": ["t+1_execution", "limit_up_reject", "suspend_skip",
                           "t_plus_1_hold", "as_of_physical_isolation"],
            "leak_check": result.guardrails.get("leak_check", "unknown"),
        },
        "strategy": {
            "signal": "过去5日跌幅最深10%的个股，等权持有",
            "frequency": "每日调仓（t+1 开盘执行）",
            "cost_bps": "买入5bp + 卖出15bp + 印花税5bp",
        },
        "period": {
            "start": str(PERIOD[0].date()),
            "end": str(PERIOD[1].date()),
            "trading_days": total_days,
        },
        "performance": {
            "cumulative_return_pct": round((float(eq.iloc[-1]) - 1) * 100, 2),
            "annualized_return_pct": round(cagr, 2),
            "annualized_volatility_pct": round(volatility, 2),
            "sharpe_ratio": round(sharpe, 2),
            "max_drawdown_pct": round(max_dd, 2),
        },
        "trades": {
            "total": len(result.trades),
            "filled": len(filled_trades),
            "limit_up_rejected": len(rejected_limit_up),
            "suspended_skipped": len(suspended_skipped),
        },
        "guardrails_verified": result.guardrails,
    }

    print(json.dumps(report, ensure_ascii=False, indent=2))

    # 保存
    out_dir = ROOT / "lab" / "backtests" / "short_term_reversal_engine_test"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    eq.index.name = "date"
    eq.to_csv(out_dir / "equity_curve.csv", header=True)
    with open(out_dir / "trades.csv", "w") as fh:
        fh.write("date,symbol,side,price,reason\n")
        for t in result.trades:
            fh.write(f"{t.date.date()},{t.symbol},{t.side},{t.price},{t.reason}\n")

    print(f"\n结果已保存到 {out_dir}")
    return report


if __name__ == "__main__":
    run()