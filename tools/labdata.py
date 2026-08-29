"""回测数据装载（T1 模板）：B1 池日线 + 市场序列。

只读；宽表构造（date × symbol）；预热窗口按自然日近似回溯，实际回看由 as_of 视图保证。
"""
from __future__ import annotations

import json

import pandas as pd

from ._util import DATA_ROOT, DataError

B1_STATE = DATA_ROOT / "stock" / "b1_state.json"
STOCK_DAILY = DATA_ROOT / "stock" / "daily"
INDEX_DAILY = DATA_ROOT / "market" / "index_daily.parquet"


def b1_pool() -> list[str]:
    """B1 行情池清单（done − failed）。"""
    state = json.loads(B1_STATE.read_text(encoding="utf-8"))
    done = state.get("done", [])
    failed = set(state.get("failed", []))
    return [s for s in done if s not in failed]


def load_stock_frame(symbol: str) -> pd.DataFrame | None:
    """单只股票日线（index=date DatetimeIndex），无数据返回 None。"""
    p = STOCK_DAILY / symbol / "hfq.parquet"
    if not p.exists():
        return None
    df = pd.read_parquet(p)
    if df.empty:
        return None
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    return df.set_index("date").sort_index()


def load_universe(symbols: list[str], start: str | None = None, end: str | None = None,
                  pre_days: int = 420) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame | None, list[str]]:
    """装载个股 closes/opens/volumes 宽表。

    pre_days: 预热自然日回溯（因子 lookback 需要），默认 420 ≈ 260 交易日。
    返回 (closes, opens, volumes, covered)；无任何数据抛 DataError。
    """
    closes: dict[str, pd.Series] = {}
    opens: dict[str, pd.Series] = {}
    vols: dict[str, pd.Series] = {}
    start_ts = pd.Timestamp(start) - pd.Timedelta(days=pre_days) if start else None
    end_ts = pd.Timestamp(end) if end else None
    for sym in symbols:
        df = load_stock_frame(sym)
        if df is None:
            continue
        if start_ts is not None:
            df = df[df.index >= start_ts]
        if end_ts is not None:
            df = df[df.index <= end_ts]
        if df.empty or "close" not in df.columns:
            continue
        closes[sym] = df["close"].astype(float)
        if "open" in df.columns:
            opens[sym] = df["open"].astype(float)
        if "volume" in df.columns:
            vols[sym] = df["volume"].astype(float)
    if not closes:
        raise DataError("universe_no_data")
    c = pd.DataFrame(closes).sort_index()
    o = pd.DataFrame(opens).sort_index() if opens else c.copy()
    v = pd.DataFrame(vols).sort_index() if vols else None
    covered = [s for s in c.columns if not c[s].dropna().empty]
    return c, o, v, covered


def load_market_closes(code: str = "sh000905") -> pd.DataFrame:
    """基准/市场收盘（date × close 单列 DataFrame）。"""
    df = pd.read_parquet(INDEX_DAILY)
    df = df[df["code"] == code]
    if df.empty:
        raise DataError(f"benchmark_not_found: {code}")
    s = df.set_index("date")["close"].astype(float)
    s.index = pd.to_datetime(s.index)
    return s.sort_index().to_frame("close")
