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
FSCORE_PANEL_ALL = DATA_ROOT / "pit_financial" / "fscore_panel_all.parquet"
FSCORE_PANEL_B1 = DATA_ROOT / "pit_financial" / "fscore_panel_b1.parquet"
BALANCE_RAW_DIR = DATA_ROOT / "pit_financial" / "raw_balance_sheets"

# metric → (面板类别, 该面板下被引用到的数据列)。
# 细粒度按需取数的唯一映射表（iter2-spec §3）：装载器与 lineage --check 共用，
# 杜绝"第 N 套 metric 来源知识"。notice_date 特殊（字段列见 load_financial_union）。
PANEL_REQUIREMENTS: dict[str, tuple[str, tuple[str, ...]]] = {
    "pe_ttm":       ("factor_panel", ("pe_ttm",)),
    "pb":           ("factor_panel", ("pb",)),
    "market_cap":   ("factor_panel", ("market_cap_yi",)),
    "fscore":       ("fscore_panel", ("fscore",)),
    "roa":          ("fscore_panel", ("roa",)),
    "gross_margin": ("fscore_panel", ("gross_margin",)),
    "leverage":     ("fscore_panel", ("leverage",)),
    "asset_growth": ("balance_panel", ()),
}


def _panel_file_exists(kind: str) -> bool:
    """某面板类别的数据文件是否存在（fail-fast 用）。"""
    if kind == "factor_panel":
        return FACTOR_PANEL_ALL.exists() or FACTOR_PANEL_B1.exists()
    if kind == "fscore_panel":
        return FSCORE_PANEL_ALL.exists() or FSCORE_PANEL_B1.exists()
    if kind == "balance_panel":
        return BALANCE_RAW_DIR.is_dir()
    return False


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


def load_factor_panel(use_all: bool = False, columns: list[str] | None = None) -> pd.DataFrame | None:
    """装载估值因子面板（PE_TTM/PB/MarketCap），symbol 已标准化为 sh/sz/bj 前缀。

    use_all=True → 全市场（5550 只），否则 B1（499 只）。
    columns 指定时按需读列（iter2 细粒度取数；symbol/notice_date 恒在）。
    返回 DataFrame 含 [symbol, notice_date, pe_ttm, pb, market_cap_yi]（或裁剪子集）。
    """
    p = FACTOR_PANEL_ALL if use_all else FACTOR_PANEL_B1
    # B1 也回退到全市场（B1 面板可能不存在）
    if not p.exists() and not use_all and FACTOR_PANEL_ALL.exists():
        p = FACTOR_PANEL_ALL
    if not p.exists():
        return None
    df = pd.read_parquet(p) if columns is None else pd.read_parquet(p, columns=columns)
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
    # 优先用全市场面板（更大范围）；列裁剪至宽表所需（iter2 细粒度取数）
    panel = load_factor_panel(use_all=True, columns=["symbol", "notice_date", "pe_ttm"])
    if panel is None:
        panel = load_factor_panel(use_all=False, columns=["symbol", "notice_date", "pe_ttm"])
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
    # 先试全市场，再试 B1；列裁剪至宽表所需（iter2 细粒度取数）
    p = DATA_ROOT / "pit_financial" / "fscore_panel_all.parquet"
    if not p.exists():
        p = DATA_ROOT / "pit_financial" / "fscore_panel_b1.parquet"
    if not p.exists():
        return None
    df = pd.read_parquet(p, columns=["symbol", "notice_date", "fscore"])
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
        cols = [c for c in ("close", "open", "volume", "amount") if c in df.columns]
        df = df[cols].astype("float32")
    return df


def load_universe(symbols: list[str], start: str | None = None, end: str | None = None,
                  pre_days: int = 420) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame | None,
                                                pd.DataFrame | None, list[str]]:
    """装载个股 closes/opens/volumes/amounts 宽表（float32 低内存）。

    pre_days: 预热自然日回溯（因子 lookback 需要），默认 420 ≈ 260 交易日。
    返回 (closes, opens, volumes, amounts, covered)；无任何数据抛 DataError。
    """
    closes: dict[str, pd.Series] = {}
    opens: dict[str, pd.Series] = {}
    vols: dict[str, pd.Series] = {}
    amts: dict[str, pd.Series] = {}
    start_ts = pd.Timestamp(start) - pd.Timedelta(days=pre_days) if start else None
    end_ts = pd.Timestamp(end) if end else None
    for sym in symbols:
        df = load_stock_frame(sym, low_memory=True)  # 只留 close/open/volume/amount + float32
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
        if "amount" in df.columns:
            amts[sym] = df["amount"]
        df = None  # 释放单只副本
    if not closes:
        raise DataError("universe_no_data")
    c = pd.DataFrame(closes).sort_index()
    o = pd.DataFrame(opens).sort_index() if opens else c.copy()
    v = pd.DataFrame(vols).sort_index() if vols else None
    a = pd.DataFrame(amts).sort_index() if amts else None
    covered = [s for s in c.columns if not c[s].dropna().empty]
    return c, o, v, a, covered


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


def load_fscore_raw(symbols: list[str], columns: list[str] | None = None) -> pd.DataFrame | None:
    """加载原始 fscore panel 数据（含 roa/gross_margin/leverage），用于 roa metric。

    columns=None 时读全列（向后兼容）；指定时列裁剪（iter2 时间换空间）。
    """
    p = DATA_ROOT / "pit_financial" / "fscore_panel_all.parquet"
    if not p.exists():
        return None
    df = pd.read_parquet(p) if columns is None else pd.read_parquet(p, columns=columns)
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
    if "report_period" in df.columns:
        df["report_period"] = pd.to_datetime(df["report_period"])
    return df


def load_factor_panel_raw(symbols: list[str], columns: list[str] | None = None) -> pd.DataFrame | None:
    """加载原始 factor panel 数据（含 market_cap_yi/pb/pe_ttm），用于 market_cap metric。

    columns=None 时读全列（向后兼容）；指定时列裁剪（iter2 时间换空间）。
    """
    p = DATA_ROOT / "pit_financial" / "factor_panel_all.parquet"
    if not p.exists():
        return None
    df = pd.read_parquet(p) if columns is None else pd.read_parquet(p, columns=columns)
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


def load_financial_union(symbols: list[str], start: str | None, end: str | None,
                         metrics: set[str], notice_fields: set[str] | None = None) -> dict:
    """按 metric 并集装载财务/估值面板（iter2 细粒度按需取数）。

    装载决策 = factor.metric ∪ filter 叶子 metric（∪ 显式 required_fields）。
    同一 parquet 只读一次、按需列裁剪；面板整体缺失（未采集/文件不存在）→ 抛 DataError
    （fail-fast：不让"没取到数据"伪装成"取到了但没人通过"）。

    返回 dict，键尽可能对齐 MarketData 构造参数：
      financials    —— factor 面板（含提要求的列），视图中 view.financials / notice_date 用
      factor_raw    —— factor 面板（market_cap 列），view.market_cap 用
      fscore_raw    —— fscore 面板（roa 等列），view.roa 用
      balance_raw   —— 资产负债表（asset_growth 用）
      pe_ttm_panel  —— 宽表快速通道（pe_ttm 用）
      fscore_panel  —— 宽表快速通道（fscore 用）
    """
    m = set(metrics or [])
    notice_fields = set(notice_fields or [])
    # 先做 fail-fast：任何被引用 metric 需要的面板文件整体缺失
    kinds = set()
    for metric in m:
        req = PANEL_REQUIREMENTS.get(metric)
        if req:
            kinds.add(req[0])
    for field in notice_fields:
        req = PANEL_REQUIREMENTS.get(field)
        if req:
            kinds.add(req[0])
    missing = sorted(k for k in kinds if not _panel_file_exists(k))
    if missing:
        raise DataError(f"panel_missing: {'/'.join(missing)} 面板文件不存在（被引用的 metric 需要）")

    out: dict = {}
    # factor 面板：读一次，列 = 需要的列并集；同源喂 financials 与 factor_raw
    factor_cols: set[str] = set()
    for metric in ("pe_ttm", "pb", "market_cap"):
        if metric in m:
            factor_cols.update(PANEL_REQUIREMENTS[metric][1])
    for f in notice_fields:
        req = PANEL_REQUIREMENTS.get(f)
        if req and req[0] == "factor_panel":
            factor_cols.update(req[1])
    if factor_cols:
        cols = ["symbol", "notice_date"] + sorted(factor_cols)
        df = load_factor_panel_raw(symbols, columns=cols)
        if df is not None:
            out["financials"] = df
            if "market_cap_yi" in factor_cols:
                out["factor_raw"] = df
    # fscore 面板：读一次，列 = roa 等并集
    fscore_cols: set[str] = set()
    for metric in ("fscore", "roa", "gross_margin", "leverage"):
        if metric in m:
            fscore_cols.update(PANEL_REQUIREMENTS[metric][1])
    for f in notice_fields:
        req = PANEL_REQUIREMENTS.get(f)
        if req and req[0] == "fscore_panel":
            fscore_cols.update(req[1])
    if fscore_cols:
        cols = ["symbol", "notice_date"] + sorted(fscore_cols)
        df = load_fscore_raw(symbols, columns=cols)
        if df is not None:
            out["fscore_raw"] = df
    # balance 面板（asset_growth）
    if "asset_growth" in m:
        out["balance_raw"] = load_balance_raw(symbols)
    # 宽表快速通道（view.pe_ttm / view.fscore 用）
    if "pe_ttm" in m:
        out["pe_ttm_panel"] = load_pe_ttm_wide(symbols, start, end)
    if "fscore" in m:
        out["fscore_panel"] = load_fscore_wide(symbols, start, end)
    balance_path = DATA_ROOT / "pit_financial" / "raw_balance_sheets"
    if "asset_growth" in m and out.get("balance_raw") is None and not balance_path.is_dir():
        raise DataError("panel_missing: raw_balance_sheets 目录不存在（asset_growth metric 需要）")
    return out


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


def industry_mapping(symbols: list[str] | None = None) -> dict:
    """申万一级行业映射：symbol（sh600519）→ 行业名。含 NA 计数。

    数据源：data/sector/sw_l1_info.json（代码→名称）+ data/sector/components/{code}.json
    （代码→成分股 6 位无前缀）。symbols 为 None 时返回全市场映射。
    """
    import json as _json
    from pathlib import Path as _Path

    sec_root = DATA_ROOT / "sector"
    info_p = sec_root / "sw_l1_info.json"
    comp_dir = sec_root / "components"
    if not info_p.exists() or not comp_dir.is_dir():
        return {}
    try:
        info = _json.loads(info_p.read_text(encoding="utf-8"))
    except Exception:
        return {}
    code2name: dict[str, str] = {}
    for ind in info.get("industries", []):
        code = str(ind.get("行业代码", "")).replace(".SI", "")
        name = ind.get("行业名称")
        if code and name:
            code2name[code] = name
    out: dict[str, str] = {}
    for p in sorted(_Path(comp_dir).glob("*.json")):
        code = p.stem
        name = code2name.get(code)
        if not name:
            continue
        try:
            members = _json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for m in members:
            raw = str(m.get("证券代码", ""))
            if len(raw) == 6:
                sym = _add_sec_prefix(raw)
                out[sym] = name
    if symbols is not None:
        out = {s: out[s] for s in symbols if s in out}
    return out


def _add_sec_prefix(code: str) -> str:
    if code.startswith(("sh", "sz", "bj")):
        return code
    if code.startswith("6") or code.startswith("9"):
        return f"sh{code}"
    if code.startswith(("4", "8")):
        return f"bj{code}"
    return f"sz{code}"
