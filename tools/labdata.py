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
FACTOR_PANEL_B1 = DATA_ROOT / "pit_financial" / "factor_panel_b1.parquet"
FACTOR_PANEL_ALL = DATA_ROOT / "pit_financial" / "factor_panel_all.parquet"


def all_pool() -> list[str]:
    """所有有日线数据的股票（带 sh/sz/bj 前缀），≈5550 只。"""
    import os
    symbols = []
    for d in sorted(os.listdir(STOCK_DAILY)):
        p = STOCK_DAILY / d / "hfq.parquet"
        if p.exists() and p.stat().st_size > 1000:
            symbols.append(d)
    return symbols


def b1_pool() -> list[str]:
    """B1 行情池清单（done − failed）。"""
    state = json.loads(B1_STATE.read_text(encoding="utf-8"))
    done = state.get("done", [])
    failed = set(state.get("failed", []))
    return [s for s in done if s not in failed]


def _bare_code(symbol: str) -> str:
    """sh600519 → 600519。"""
    for prefix in ("sh", "sz", "bj"):
        if symbol.startswith(prefix):
            return symbol[len(prefix):]
    return symbol


def load_factor_panel(use_all: bool = False) -> pd.DataFrame | None:
    """装载估值因子面板（PE_TTM/PB/MarketCap），symbol 已标准化为 sh/sz/bj 前缀。

    use_all=True → 全市场（5550 只），否则 B1（499 只）。
    返回 DataFrame 含 [symbol, notice_date, pe_ttm, pb, market_cap_yi]。
    """
    p = FACTOR_PANEL_ALL if use_all else FACTOR_PANEL_B1
    # B1 也回退到全市场（B1 面板可能不存在）
    if not p.exists() and not use_all and FACTOR_PANEL_ALL.exists():
        p = FACTOR_PANEL_ALL
    if not p.exists():
        return None
    df = pd.read_parquet(p)
    if df.empty:
        return None
    # 标准化 symbol：纯数字 → 带前缀（与 B1 池符号一致）
    def _add_prefix(code: str) -> str:
        if code.startswith(("sh", "sz", "bj")):
            return code
        if code.startswith("6") or code.startswith("9"):
            return f"sh{code}"
        if code.startswith(("4", "8")):
            return f"bj{code}"
        return f"sz{code}"
    df["symbol"] = df["symbol"].astype(str).apply(_add_prefix)
    df["notice_date"] = pd.to_datetime(df["notice_date"])
    df = df.sort_values(["symbol", "notice_date"])
    return df


def load_pe_ttm_wide(symbols: list[str], start: str | None = None,
                     end: str | None = None) -> pd.DataFrame | None:
    """预计算 PE_TTM 宽表（date × symbol），向前填充，供横截面排序快速查询。

    自动选择全市场面板（扫描用）或 B1 面板。
    返回 DataFrame（index=date, columns=symbols），NaN=无数据；
    start/end 可裁剪到区间。先过滤再 pivot（内存友好）。
    """
    # 优先用全市场面板（更大范围）
    panel = load_factor_panel(use_all=True)
    if panel is None:
        panel = load_factor_panel(use_all=False)
    if panel is None:
        return None
    # 先按股票集合 + notice_date 裁剪，再 pivot（避免 484 万行全量 pivot 内存爆炸）
    panel = panel[panel["symbol"].isin(symbols)]
    if panel.empty:
        return None
    panel = panel.copy()
    panel["notice_date"] = pd.to_datetime(panel["notice_date"])
    if start:
        panel = panel[panel["notice_date"] >= pd.Timestamp(start)]
    if end:
        panel = panel[panel["notice_date"] <= pd.Timestamp(end)]
    if panel.empty:
        return None
    wide = panel.pivot_table(index="notice_date", columns="symbol",
                              values="pe_ttm", aggfunc="first")
    wide = wide.sort_index().ffill()
    return wide


def load_fscore_wide(symbols: list[str], start: str | None = None,
                     end: str | None = None) -> pd.DataFrame | None:
    """预计算 FSCORE 宽表（date × symbol），向前填充。

    返回 DataFrame（index=date, columns=symbols），NaN=无数据。
    """
    # 先试全市场，再试 B1
    p = DATA_ROOT / "pit_financial" / "fscore_panel_all.parquet"
    if not p.exists():
        p = DATA_ROOT / "pit_financial" / "fscore_panel_b1.parquet"
    if not p.exists():
        return None
    df = pd.read_parquet(p)
    if df.empty:
        return None
    def _add_prefix(code: str) -> str:
        if code.startswith(("sh", "sz", "bj")):
            return code
        if code.startswith("6") or code.startswith("9"):
            return f"sh{code}"
        if code.startswith(("4", "8")):
            return f"bj{code}"
        return f"sz{code}"
    df["symbol"] = df["symbol"].astype(str).apply(_add_prefix)
    df = df[df["symbol"].isin(symbols)].copy()
    if df.empty:
        return None
    df["notice_date"] = pd.to_datetime(df["notice_date"])
    if start:
        df = df[df["notice_date"] >= pd.Timestamp(start)]
    if end:
        df = df[df["notice_date"] <= pd.Timestamp(end)]
    if df.empty:
        return None
    wide = df.pivot_table(index="notice_date", columns="symbol",
                           values="fscore", aggfunc="first")
    wide = wide.sort_index().ffill()
    return wide


def load_stock_frame(symbol: str, low_memory: bool = False) -> pd.DataFrame | None:
    """单只股票日线（index=date DatetimeIndex），无数据返回 None。

    low_memory=True 时只保留 close/open/volume 并转 float32（内存减半，信号扫描用）。
    """
    p = STOCK_DAILY / symbol / "hfq.parquet"
    if not p.exists():
        return None
    df = pd.read_parquet(p)
    if df.empty:
        return None
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.set_index("date").sort_index()
    if low_memory:
        cols = [c for c in ("close", "open", "volume") if c in df.columns]
        df = df[cols].astype("float32")
    return df


def load_universe(symbols: list[str], start: str | None = None, end: str | None = None,
                  pre_days: int = 420) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame | None, list[str]]:
    """装载个股 closes/opens/volumes 宽表（float32 低内存）。

    pre_days: 预热自然日回溯（因子 lookback 需要），默认 420 ≈ 260 交易日。
    返回 (closes, opens, volumes, covered)；无任何数据抛 DataError。
    """
    closes: dict[str, pd.Series] = {}
    opens: dict[str, pd.Series] = {}
    vols: dict[str, pd.Series] = {}
    start_ts = pd.Timestamp(start) - pd.Timedelta(days=pre_days) if start else None
    end_ts = pd.Timestamp(end) if end else None
    for sym in symbols:
        df = load_stock_frame(sym, low_memory=True)  # 只留 close/open/volume + float32
        if df is None:
            continue
        if start_ts is not None:
            df = df[df.index >= start_ts]
        if end_ts is not None:
            df = df[df.index <= end_ts]
        if df.empty or "close" not in df.columns:
            continue
        closes[sym] = df["close"]
        if "open" in df.columns:
            opens[sym] = df["open"]
        if "volume" in df.columns:
            vols[sym] = df["volume"]
        df = None  # 释放单只副本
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


def load_fscore_raw(symbols: list[str]) -> pd.DataFrame | None:
    """加载原始 fscore panel 数据（含 roa/gross_margin/leverage），用于 roa metric。"""
    p = DATA_ROOT / "pit_financial" / "fscore_panel_all.parquet"
    if not p.exists():
        return None
    df = pd.read_parquet(p)
    if df.empty:
        return None
    def _add_prefix(code: str) -> str:
        if code.startswith(("sh", "sz", "bj")):
            return code
        if code.startswith("6") or code.startswith("9"):
            return f"sh{code}"
        if code.startswith(("4", "8")):
            return f"bj{code}"
        return f"sz{code}"
    df["symbol"] = df["symbol"].astype(str).apply(_add_prefix)
    df = df[df["symbol"].isin(symbols)].copy()
    if df.empty:
        return None
    df["notice_date"] = pd.to_datetime(df["notice_date"])
    df["report_period"] = pd.to_datetime(df["report_period"])
    return df


def load_factor_panel_raw(symbols: list[str]) -> pd.DataFrame | None:
    """加载原始 factor panel 数据（含 market_cap_yi/pb/pe_ttm），用于 market_cap metric。"""
    p = DATA_ROOT / "pit_financial" / "factor_panel_all.parquet"
    if not p.exists():
        return None
    df = pd.read_parquet(p)
    if df.empty:
        return None
    # 标准化前缀：纯数字 → sh/sz/bj
    def _add_prefix(code: str) -> str:
        if code.startswith(("sh", "sz", "bj")):
            return code
        if code.startswith("6") or code.startswith("9"):
            return f"sh{code}"
        if code.startswith(("4", "8")):
            return f"bj{code}"
        return f"sz{code}"
    df["symbol"] = df["symbol"].astype(str).apply(_add_prefix)
    df = df[df["symbol"].isin(symbols)].copy()
    if df.empty:
        return None
    df["notice_date"] = pd.to_datetime(df["notice_date"])
    return df


def load_balance_raw(symbols: list[str]) -> pd.DataFrame | None:
    """加载资产负债表原始 CSV（含 TOTAL_ASSETS 和 TOTAL_ASSETS_YOY），用于 asset_growth metric。"""
    rows = []
    bs_dir = DATA_ROOT / "pit_financial" / "raw_balance_sheets"
    if not bs_dir.is_dir():
        return None
    # CSV 文件名格式为 SH600519.csv / SZ000001.csv / BJ920000.csv
    # B1 符号为 sh600519 / sz000001 / bj920000
    for sym in symbols:
        prefix = sym[:2].upper()
        code = sym[2:]
        csv_path = bs_dir / f"{prefix}{code}.csv"
        if not csv_path.exists():
            continue
        try:
            df = pd.read_csv(csv_path, dtype=str, low_memory=False, usecols=[
                "SECURITY_CODE", "REPORT_DATE", "NOTICE_DATE",
                "TOTAL_ASSETS", "TOTAL_ASSETS_YOY"
            ])
        except (ValueError, KeyError):
            try:
                df = pd.read_csv(csv_path, dtype=str, low_memory=False)
                needed = [c for c in ["SECURITY_CODE", "REPORT_DATE", "NOTICE_DATE",
                                      "TOTAL_ASSETS", "TOTAL_ASSETS_YOY"] if c in df.columns]
                df = df[needed]
            except Exception:
                continue
        except Exception:
            continue
        if df.empty:
            continue
        df["symbol"] = sym
        df["NOTICE_DATE"] = pd.to_datetime(df["NOTICE_DATE"])
        cols_num = ["TOTAL_ASSETS", "TOTAL_ASSETS_YOY"]
        for c in cols_num:
            if c in df.columns:
                df[c] = pd.to_numeric(df[c], errors="coerce")
        rows.append(df[["symbol", "NOTICE_DATE", "TOTAL_ASSETS", "TOTAL_ASSETS_YOY"]])
    if not rows:
        return None
    result = pd.concat(rows, ignore_index=True)
    result = result.rename(columns={"NOTICE_DATE": "notice_date"})
    result = result.sort_values(["symbol", "notice_date"])
    return result
