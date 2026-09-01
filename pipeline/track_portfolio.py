"""策略跟踪组合：为每个因子策略维持"跟单式"净值曲线 + 持仓快照。

核心语义（对齐回测的 t+1 执行 + 调仓频率）：
- 每次信号扫描决定"下一期"的持仓（基于当日收盘因子值）
- NAV 按**当前持仓**的当日收益累计（持有过夜，无前视）
- 持仓只在策略的调仓频率到达时切换（monthly=月初第一个交易日 / weekly=周初第一个交易日 / daily=每日）

数据存于 data/portfolios/<strategy_id>/：
  nav.csv         — date, nav, nav_pct, benchmark_nav, benchmark_pct, excess
  snapshot.json   — 当前持仓、累计表现（folio 页签用）
  holdings/       — 每次扫描的持仓快照（date.json）
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from .io import DATA_ROOT

PORTFOLIO_ROOT = DATA_ROOT / "portfolio" / "strategies"
INDEX_DAILY = DATA_ROOT / "market" / "index_daily.parquet"


def _portfolio_dir(strategy_id: str) -> Path:
    p = PORTFOLIO_ROOT / strategy_id
    p.mkdir(parents=True, exist_ok=True)
    return p


def _holdings_dir(strategy_id: str) -> Path:
    d = _portfolio_dir(strategy_id) / "holdings"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _nav_path(strategy_id: str) -> Path:
    return _portfolio_dir(strategy_id) / "nav.csv"


def _snapshot_path(strategy_id: str) -> Path:
    return _portfolio_dir(strategy_id) / "snapshot.json"


# ---- 交易日历 ----

# 策略假设初始资金（归一化用，展示真实数量/成本）
NOTIONAL_CAPITAL = 1_000_000  # 100 万 RMB

def trading_calendar() -> list[pd.Timestamp]:
    """从基准指数日线 + 个股日线合并提取完整交易日历（升序）。

    基准指数可能滞后（如周末），用活跃股的日线补充最新交易日。
    """
    df = pd.read_parquet(INDEX_DAILY)
    df = df[df["code"] == "sh000905"]
    dates = set(pd.to_datetime(df["date"].drop_duplicates()).tolist())
    # 用 sh600004（长期交易活跃股）补充最新交易日
    import os
    from .io import DATA_ROOT
    stock_daily = DATA_ROOT / "stock" / "daily" / "sh600004" / "hfq.parquet"
    if stock_daily.exists():
        sdf = pd.read_parquet(stock_daily, columns=["date"])
        sdf["date"] = pd.to_datetime(sdf["date"])
        dates.update(sdf["date"].tolist())
    return sorted(pd.Timestamp(d) for d in dates)


def rebalance_due(day: pd.Timestamp, calendar: list, frequency: str) -> bool:
    """判断该日是否为调仓日。

    monthly: 当月第一个交易日
    weekly:  当周第一个交易日（周一或节后首日）
    daily:   每个交易日
    """
    if frequency in (None, "daily"):
        return True
    if day not in calendar:
        return False
    pos = calendar.index(day)
    if pos == 0:
        return True
    prev = calendar[pos - 1]
    if frequency == "monthly":
        return (day.year, day.month) != (prev.year, prev.month)
    if frequency == "weekly":
        return day.isocalendar()[1] != prev.isocalendar()[1]  # ISO 周
    return True


# ---- NAV 追踪 ----

def load_nav_history(strategy_id: str) -> pd.DataFrame:
    """加载已有 NAV 序列，空则为 0 行 DataFrame。"""
    p = _nav_path(strategy_id)
    if p.exists():
        df = pd.read_csv(p, dtype={"date": str})
        df["date"] = pd.to_datetime(df["date"])
        return df.sort_values("date")
    return pd.DataFrame(columns=["date", "nav", "nav_pct", "benchmark_nav",
                                  "benchmark_pct", "excess"])


def _compute_benchmark_change(day: pd.Timestamp, bench_df: pd.DataFrame) -> float:
    """计算基准在 day 对比前一个交易日的涨跌幅 %。"""
    dates = sorted(bench_df.index)
    if day not in bench_df.index:
        return 0.0
    pos = dates.index(day)
    if pos == 0:
        return 0.0
    prev_day = dates[pos - 1]
    cur = float(bench_df.loc[day, "close"])
    prev = float(bench_df.loc[prev_day, "close"])
    if prev and prev > 0:
        return (cur / prev - 1.0) * 100
    return 0.0


def _load_stock_closes(symbols: list[str], start: pd.Timestamp, end: pd.Timestamp) -> dict[str, pd.Series]:
    """加载个股 close 序列（start..end 闭区间），供持仓收益计算。"""
    from tools.labdata import load_stock_frame

    out: dict[str, pd.Series] = {}
    for sym in symbols or []:
        try:
            df = load_stock_frame(sym)
            if df is None or "close" not in df.columns:
                continue
            s = df["close"].astype(float)
            s = s[(s.index >= start) & (s.index <= end)]
            if not s.empty:
                out[sym] = s
        except Exception:
            continue
    return out


def _portfolio_daily_return(prev_date: pd.Timestamp, day: pd.Timestamp,
                            held_symbols: list[str]) -> float:
    """持仓股 prev_date→day 的等权平均涨跌幅 %。无数据返回 0。"""
    if not held_symbols:
        return 0.0
    closes = _load_stock_closes(held_symbols, prev_date, day)
    rets = []
    for sym, s in closes.items():
        if prev_date in s.index and day in s.index:
            p0, p1 = float(s[prev_date]), float(s[day])
            if p0 and p0 > 0:
                rets.append(p1 / p0 - 1.0)
    if not rets:
        return 0.0
    return float(np.mean(rets)) * 100.0


def load_latest_holdings_file(strategy_id: str) -> tuple[str | None, list[dict]]:
    """最近一次持仓快照文件的 (日期, holdings)。无则 (None, [])。"""
    d = _holdings_dir(strategy_id)
    files = sorted([f for f in os.listdir(d) if f.endswith(".json")])
    if not files:
        return None, []
    with open(d / files[-1]) as f:
        data = json.load(f)
    return data.get("date"), data.get("holdings", [])


def _get_cost_prices(symbols: list[str], trading_date: str) -> dict[str, float]:
    """读取某交易日收盘价，作为持仓成本基准。

    优先用 a_spot.json（真实市场价），回退到 hfq parquet。
    """
    import json as _json

    cost: dict[str, float] = {}
    # 先从 a_spot 读（真实未复权收盘价）
    spot_path = DATA_ROOT / "market" / trading_date[:10] / "a_spot.json"
    if spot_path.exists():
        try:
            spot = _json.loads(spot_path.read_text(encoding="utf-8"))
            for s in spot.get("data", {}).get("stocks", []):
                code = str(s.get("代码", ""))
                price = s.get("最新价")
                if code in symbols and price is not None and float(price) > 0:
                    cost[code] = float(price)
        except Exception:
            pass
    # 剩余从 hfq 补
    missing = [s for s in symbols if s not in cost and s]
    if missing:
        from tools.labdata import load_stock_frame
        ts = pd.Timestamp(trading_date)
        for sym in missing:
            try:
                df = load_stock_frame(sym, low_memory=True)
                if df is not None and ts in df.index:
                    val = float(df.loc[ts, "close"])
                    if val and val > 0:
                        cost[sym] = val
            except Exception:
                continue
    return cost


def update_nav(strategy_id: str, trading_date: str,
               new_holdings: list[dict],
               rebalance: str = "daily",
               benchmark_code: str = "sh000905") -> dict:
    """追加该日 NAV 记录（跟单式：收益来自当前持仓）。

    Args:
        strategy_id: 策略 ID
        trading_date: YYYY-MM-DD（决策日；下一期持仓自该日起持有）
        new_holdings: 本次扫描产生的持仓（决策日收盘决定）
        rebalance: 调仓频率 daily/weekly/monthly（对齐回测）
        benchmark_code: 基准代码

    Returns:
        {"performance_curve": [...], "benchmark_nav": ..., "benchmark_pct": ...,
         "excess": ..., "rebalanced": bool}
    """
    day = pd.Timestamp(trading_date)

    # 基准序列 + 交易日历
    bench_df = pd.read_parquet(INDEX_DAILY)
    bench_df = bench_df[bench_df["code"] == benchmark_code]
    bench_df = bench_df.set_index("date")[["close"]]
    bench_df.index = pd.to_datetime(bench_df.index)
    bench_df = bench_df.sort_index()
    calendar = [pd.Timestamp(d) for d in bench_df.index]

    # 最近一次持仓快照
    last_file_date, held = load_latest_holdings_file(strategy_id)
    nav_df = load_nav_history(strategy_id)

    # 初始化：首个决策日，直接定仓（NAV 起点）
    if last_file_date is None:
        new_row = {
            "date": day.strftime("%Y-%m-%d"),
            "nav": 1.0,
            "nav_pct": 0.0,
            "benchmark_nav": 1.0,
            "benchmark_pct": 0.0,
            "excess": 0.0,
        }
        nav_df = pd.DataFrame([new_row])
        nav_df["date"] = pd.to_datetime(nav_df["date"])
        nav_df.to_csv(_nav_path(strategy_id), index=False, date_format="%Y-%m-%d")
        # 定仓
        _save_holdings(strategy_id, day.strftime("%Y-%m-%d"), new_holdings, trading_date)
        print(f"  [portfolio] {strategy_id}: 定仓 {len(new_holdings)} 只，NAV=1.0000")
        curve = _nav_to_curve(nav_df)
        return {"performance_curve": curve, "benchmark_nav": 1.0,
                "benchmark_pct": 0.0, "excess": 0.0, "rebalanced": True,
                "positioned": True}

    prev_file_ts = pd.Timestamp(last_file_date)

    # 重复扫描同一天：跳过（不重复累计）
    day_str = day.strftime("%Y-%m-%d")
    if not nav_df.empty:
        last_date = nav_df.iloc[-1]["date"]
        if isinstance(last_date, pd.Timestamp):
            last_date_str = last_date.strftime("%Y-%m-%d")
        else:
            last_date_str = str(last_date)[:10]
        if day_str <= last_date_str:
            print(f"  [portfolio] {strategy_id}: {day_str} 已在 NAV 序列中，跳过")
            nav_df["date"] = pd.to_datetime(nav_df["date"])
            return {"performance_curve": _nav_to_curve(nav_df), "rebalanced": False}

    # 计算上一期持仓的当日收益（prev→day）
    held_symbols = [h.get("symbol", "") for h in held if h.get("symbol")]
    day_return = _portfolio_daily_return(prev_file_ts, day, held_symbols)
    day_return = day_return if day_return != 0.0 else 0.0  # 无数据按 0

    bench_change = _compute_benchmark_change(day, bench_df)

    # 是否调仓：频率到达 → 换成新持仓；否则继续持有
    due = rebalance_due(day, calendar, rebalance)
    if due:
        _save_holdings(strategy_id, day_str, new_holdings, trading_date)

    # 累计 NAV
    last = nav_df.iloc[-1]
    new_nav = last["nav"] * (1.0 + day_return / 100.0)
    if last["benchmark_nav"] and last["benchmark_nav"] > 0:
        new_bench_nav = last["benchmark_nav"] * (1.0 + bench_change / 100.0)
    else:
        new_bench_nav = 1.0
    new_row = {
        "date": day_str,
        "nav": round(new_nav, 6),
        "nav_pct": round(day_return, 4),
        "benchmark_nav": round(new_bench_nav, 6),
        "benchmark_pct": round(bench_change, 4),
        "excess": round(new_nav - new_bench_nav, 6),
    }
    nav_df = pd.concat([nav_df, pd.DataFrame([new_row])], ignore_index=True)
    nav_df["date"] = pd.to_datetime(nav_df["date"])
    nav_df = nav_df.drop_duplicates(subset=["date"], keep="last")
    nav_df = nav_df.sort_values("date")
    nav_df.to_csv(_nav_path(strategy_id), index=False, date_format="%Y-%m-%d")

    action = "调仓" if due else "持有"
    print(f"  [portfolio] {strategy_id}: {action} → NAV={new_nav:.4f} "
          f"(day={day_return:+.2f}%, bench={new_bench_nav:.4f}, excess={new_nav - new_bench_nav:+.4f})")
    return {"performance_curve": _nav_to_curve(nav_df),
            "benchmark_nav": new_bench_nav, "benchmark_pct": bench_change,
            "excess": new_nav - new_bench_nav, "rebalanced": due}


def _nav_to_curve(nav_df: pd.DataFrame) -> list[dict]:
    curve = []
    for _, r in nav_df.iterrows():
        d = r["date"]
        t = d.strftime("%Y-%m-%d") if hasattr(d, "strftime") else str(d)[:10]
        curve.append({"t": t, "v": round(float(r["nav"]), 6)})
    return curve


def _save_holdings(strategy_id: str, date_str: str, holdings: list[dict],
                   trading_date: str = "") -> None:
    """保存持仓快照，包含成本/数量/盈亏。

    Args:
        holdings: [{symbol, name, weight}, ...] — weight 为因子值，非资金分配
        trading_date: 用于读取该日收盘价计算成本
    """
    import json as _json
    # 读取该日的收盘价作为成本基准
    cost_prices: dict[str, float] = {}
    if trading_date:
        cost_prices = _get_cost_prices([h.get("symbol", "") for h in holdings if h.get("symbol")],
                                       trading_date)
    n = len(holdings) or 1
    notional_per = NOTIONAL_CAPITAL / n

    enhanced = []
    for h in holdings:
        sym = h.get("symbol", "")
        name = h.get("name", sym)
        cost_px = cost_prices.get(sym)
        if cost_px and cost_px > 0:
            ideal_qty = notional_per / cost_px
            # A 股 100 股一手（整数倍），工商银行特殊 300 倍数
            lot_size = 300 if sym == "sh601398" else 100
            qty = max(lot_size, int(ideal_qty // lot_size) * lot_size)
        else:
            qty = 0
        cost_basis = cost_px if cost_px else 0.0
        enhanced.append({
            "symbol": sym,
            "name": name,
            "cost_price": cost_basis,
            "quantity": qty,
            "pnl_pct": 0.0,
        })

    path = _holdings_dir(strategy_id) / f"{date_str}.json"
    with open(path, "w", encoding="utf-8") as f:
        _json.dump({"date": date_str, "holdings": enhanced}, f,
                   ensure_ascii=False, indent=1)


# ---- 快照（folio 页签） ----

def update_snapshot(strategy_id: str, trading_date: str,
                    nav_history: dict, constituents: list[dict]) -> Path:
    """写入当前快照（供 folio 页签）。"""
    curve = nav_history.get("performance_curve", [])
    cur_nav = curve[-1]["v"] if curve else 1.0
    snapshot = {
        "strategy_id": strategy_id,
        "updated": trading_date,
        "nav": {
            "current_nav": cur_nav,
            "benchmark_nav": nav_history.get("benchmark_nav", 1.0),
            "excess": nav_history.get("excess", 0.0),
        },
        "rebalanced": nav_history.get("rebalanced", False),
        "holdings": constituents,
    }
    path = _snapshot_path(strategy_id)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=1)
    return path


def update(strategy_id: str, trading_date: str,
           constituents: list[dict],
           rebalance: str = "daily",
           benchmark_code: str = "sh000905") -> list[dict]:
    """全流程：更新 NAV（跟单式）+ 保存持仓快照。

    Returns:
        performance_curve: [{t, v}, ...]
    """
    nav_result = update_nav(strategy_id, trading_date, constituents,
                            rebalance=rebalance, benchmark_code=benchmark_code)
    update_snapshot(strategy_id, trading_date, nav_result, constituents)
    return nav_result["performance_curve"]


def write_combined_portfolio(trading_date: str) -> None:
    """把所有策略组合合并为统一的 portfolio.json（前端 folio 页签读取）。

    输出: data/portfolio/<trading_date>/portfolio.json
    格式匹配前端 Folio 组件的 useAsset("portfolio/{date}/portfolio.json")。
    """
    import json as _json
    import glob

    strategies_dir = PORTFOLIO_ROOT
    if not strategies_dir.exists():
        return

    strategy_ids = sorted(d.name for d in strategies_dir.iterdir() if d.is_dir()
                          and (d / "nav.csv").exists())
    if not strategy_ids:
        return

    # 合并 NAV 历史（各策略等权）
    all_navs: dict[str, dict[str, float]] = {}  # {strategy_id: {date: nav}}
    all_benchmarks: dict[str, float] = {}
    all_dates: set[str] = set()
    for sid in strategy_ids:
        nav_csv = strategies_dir / sid / "nav.csv"
        df = pd.read_csv(nav_csv)
        navs = {}
        for _, r in df.iterrows():
            d = str(r["date"])[:10]
            navs[d] = float(r["nav"])
            all_benchmarks[d] = float(r.get("benchmark_nav", 1.0))
            all_dates.add(d)
        all_navs[sid] = navs

    sorted_dates = sorted(all_dates)
    n = len(strategy_ids)
    nav_history = []
    for d in sorted_dates:
        total_nav = sum(all_navs[sid].get(d, all_navs[sid].get(sorted_dates[0], 1.0))
                        for sid in strategy_ids)
        avg_nav = total_nav / n if n > 0 else 1.0
        bench = all_benchmarks.get(d, 1.0)
        nav_history.append({"date": d, "nav": round(avg_nav, 6),
                            "benchmark_nav": round(bench, 6)})

    # 合并持仓（最新日期）：含成本/数量/盈亏
    # 加载当日 a_spot 最新价 + 昨收用作市价计算
    spot_price: dict[str, float] = {}
    spot_prev_close: dict[str, float] = {}
    spot_path = DATA_ROOT / "market" / trading_date / "a_spot.json"
    if spot_path.exists():
        try:
            spot = _json.loads(spot_path.read_text(encoding="utf-8"))
            for s in spot.get("data", {}).get("stocks", []):
                code = str(s.get("代码", ""))
                price = s.get("最新价")
                prev = s.get("昨收")
                if code and price is not None and float(price) > 0:
                    spot_price[code] = float(price)
                if code and prev is not None and float(prev) > 0:
                    spot_prev_close[code] = float(prev)
        except Exception:
            pass

    positions: list[dict] = []
    for sid in strategy_ids:
        holdings_dir = strategies_dir / sid / "holdings"
        latest_file = None
        if holdings_dir.exists():
            hf = sorted(holdings_dir.iterdir(), reverse=True)
            for f in hf:
                if f.suffix == ".json":
                    latest_file = f
                    break
        if latest_file:
            hdata = _json.loads(latest_file.read_text(encoding="utf-8"))
            strat_weight = 1.0 / n if n > 0 else 1.0
            hlist = hdata.get("holdings", [])
            n_holdings = len(hlist) if hlist else 1
            weight_per_stock = strat_weight / n_holdings

            for h in hlist:
                sym = h.get("symbol", "")
                name = h.get("name", sym)
                qty = int(h.get("quantity", 0))
                cost_px = float(h.get("cost_price", 0))
                cur_px = spot_price.get(sym, 0.0)
                prev_px = spot_prev_close.get(sym, cur_px)
                # 按策略均分比例缩放数量
                scale = strat_weight  # e.g. 0.5 for 2 strategies
                qty_scaled = max(1, int(round(qty * scale)))
                cost_total = round(qty_scaled * cost_px, 2)
                mkt_value = round(qty_scaled * cur_px, 2)
                profit = round(mkt_value - cost_total, 2)
                pnl_pct = ((cur_px - cost_px) / cost_px * 100) if cost_px > 0 else 0.0
                pnl_pct = round(pnl_pct, 2)
                daily_pnl = round(qty_scaled * (cur_px - prev_px), 2)

                # 个股净值 = 当前市值 ÷ 实际投入成本
                stock_nav = round(mkt_value / cost_total, 6) if cost_total > 0 else 0.0

                positions.append({
                    "symbol": sym,
                    "name": name,
                    "weight": round(weight_per_stock, 6),
                    "quantity": qty_scaled,
                    "cost_price": round(cost_px, 2),
                    "market_value": mkt_value,
                    "cost_total": cost_total,
                    "profit": profit,
                    "pnl_pct": pnl_pct,
                    "daily_pnl": daily_pnl,
                    "stock_nav": stock_nav,
                    "derived": {
                        "pnl_pct": pnl_pct,
                        "status": "active",
                    },
                })

    combined = {
        "schema_version": "1.0",
        "data": {
            "derived": {
                "nav_history": nav_history,
            },
            "positions": positions,
        },
    }
    out_dir = DATA_ROOT / "portfolio" / trading_date[:10]
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "portfolio.json"
    out_path.write_text(
        _json.dumps(combined, ensure_ascii=False, indent=1, allow_nan=False),
        encoding="utf-8")
    print(f"  [portfolio] 合并组合已写入: {out_path}")