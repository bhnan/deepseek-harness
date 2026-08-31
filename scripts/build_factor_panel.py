#!/usr/bin/env python3
"""Build financial-valuation factor panels for all A-stocks with daily data.

Reads existing PE_TTM/PB/MarketCap CSV files, builds parquet for all stocks
that have both daily price data + PE_TTM data.

Output: data/pit_financial/factor_panel_all.parquet  (全市场 5550+ 只)
        data/pit_financial/factor_panel_b1.parquet  (B1 池 499 只)
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
B1_STATE = DATA / "stock" / "b1_state.json"
FINANCIAL = DATA / "pit_financial"
DAILY_DIR = DATA / "stock" / "daily"

PE_DIR = DATA / "pit_valuation" / "pe_ttm"
PB_DIR = DATA / "pit_valuation" / "pb"
MCAP_DIR = DATA / "pit_valuation" / "market_cap_yi"
OUTPUT_ALL = FINANCIAL / "factor_panel_all.parquet"
OUTPUT_B1 = FINANCIAL / "factor_panel_b1.parquet"


def all_stocks_with_daily_and_pe() -> set[str]:
    """所有既有日线又有 PE_TTM 数据的纯数字代码。"""
    # 有日线的代码
    daily_codes = set()
    for d in os.listdir(DAILY_DIR):
        p = DAILY_DIR / d / "hfq.parquet"
        if p.exists():
            code = d.replace("sh", "").replace("sz", "").replace("bj", "")
            daily_codes.add(code)

    # 有 PE_TTM 的
    pe_codes = {f.replace(".csv", "") for f in os.listdir(PE_DIR) if f.endswith(".csv")}

    common = daily_codes & pe_codes
    print(f"日线有量: {len(daily_codes)}  有PE_TTM: {len(pe_codes)}  交集: {len(common)}")
    return common


def b1_codes() -> set[str]:
    """B1 池的纯数字代码集合。"""
    state = json.loads(B1_STATE.read_text(encoding="utf-8"))
    codes = set()
    for s in state.get("done", []):
        code = s.replace("sh", "").replace("sz", "").replace("bj", "")
        codes.add(code)
    return codes


def load_value_csv(path: Path) -> pd.DataFrame | None:
    """读取单只股票的估值 CSV (date,value) → DataFrame(symbol, date, value)。"""
    if not path.exists():
        return None
    df = pd.read_csv(path, dtype={"date": str, "value": float})
    if df.empty:
        return None
    df["symbol"] = path.stem  # 纯数字代码
    return df[["symbol", "date", "value"]]


def build_pe_ttm_panel(b1: set[str]) -> pd.DataFrame:
    """Build PE_TTM panel for B1 pool stocks."""
    print(f"Loading PE_TTM for {len(b1)} B1 stocks...")
    frames = []
    for code in b1:
        df = load_value_csv(PE_DIR / f"{code}.csv")
        if df is not None:
            frames.append(df)
    if not frames:
        raise RuntimeError("No PE_TTM data loaded")
    panel = pd.concat(frames, ignore_index=True)
    panel.columns = ["symbol", "date", "pe_ttm"]
    print(f"  {len(panel)} rows, {panel['symbol'].nunique()} stocks")
    return panel


def build_pb_panel(b1: set[str]) -> pd.DataFrame:
    """Build PB panel."""
    print(f"Loading PB for {len(b1)} B1 stocks...")
    frames = []
    for code in b1:
        df = load_value_csv(PB_DIR / f"{code}.csv")
        if df is not None:
            frames.append(df)
    panel = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if not panel.empty:
        panel.columns = ["symbol", "date", "pb"]
        print(f"  {len(panel)} rows, {panel['symbol'].nunique()} stocks")
    return panel


def build_mcap_panel(b1: set[str]) -> pd.DataFrame:
    """Build market cap panel (亿元)."""
    print(f"Loading MarketCap for {len(b1)} B1 stocks...")
    frames = []
    for code in b1:
        df = load_value_csv(MCAP_DIR / f"{code}.csv")
        if df is not None:
            frames.append(df)
    panel = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if not panel.empty:
        panel.columns = ["symbol", "date", "market_cap_yi"]
        print(f"  {len(panel)} rows, {panel['symbol'].nunique()} stocks")
    return panel


def build_fscore_panel(b1: set[str]) -> pd.DataFrame:
    """Build FSCORE (Piotroski F-score 0-9) from financial statements.

    FSCORE components (each 1 if True, 0 otherwise):
    1. F_ROA: Net Income / Total Assets > 0
    2. F_CFO: Operating Cash Flow / Total Assets > 0
    3. F_ΔROA: Current ROA > Prior Year ROA
    4. F_ACCRUAL: CFO > ROA (cash-based earnings)
    5. F_ΔLEVER: Long-term debt ratio decreased
    6. F_ΔLIQUID: Current ratio increased
    7. F_ΔMARGIN: Gross margin increased
    8. F_ΔTURN: Asset turnover increased
    9. F_ΔSHARES: No new shares issued
    """
    print(f"Building FSCORE for {len(b1)} B1 stocks...")

    profit_dir = FINANCIAL / "raw_profit_sheets"
    balance_dir = FINANCIAL / "raw_balance_sheets"
    cashflow_dir = FINANCIAL / "raw_cashflow_sheets"

    records = []
    count = 0
    for code in sorted(b1):
        profit_csv = profit_dir / f"SH{code}.csv"
        if not profit_csv.exists():
            profit_csv = profit_dir / f"SZ{code}.csv"
        balance_csv = balance_dir / f"SH{code}.csv"
        if not balance_csv.exists():
            balance_csv = balance_dir / f"SZ{code}.csv"
        cashflow_csv = cashflow_dir / f"SH{code}.csv"
        if not cashflow_csv.exists():
            cashflow_csv = cashflow_dir / f"SZ{code}.csv"

        if not (profit_csv.exists() and balance_csv.exists()):
            continue

        try:
            pf = pd.read_csv(profit_csv, dtype=str)
            bl = pd.read_csv(balance_csv, dtype=str)
        except Exception:
            continue

        # parse dates
        for col in ["REPORT_DATE", "NOTICE_DATE"]:
            if col in pf.columns:
                pf[col] = pd.to_datetime(pf[col], errors="coerce")
            if col in bl.columns:
                bl[col] = pd.to_datetime(bl[col], errors="coerce")

        # merge profit + balance on REPORT_DATE
        m = pf.merge(bl, on="REPORT_DATE", how="inner", suffixes=("_p", "_b"))
        if cashflow_csv.exists():
            try:
                cf = pd.read_csv(cashflow_csv, dtype=str)
                cf["REPORT_DATE"] = pd.to_datetime(cf["REPORT_DATE"], errors="coerce")
                cf["NOTICE_DATE"] = pd.to_datetime(cf["NOTICE_DATE"], errors="coerce")
                m = m.merge(cf[["REPORT_DATE", "NETCASH_OPERATE", "NOTICE_DATE_cf"]], on="REPORT_DATE", how="left")
            except Exception:
                pass

        # use the earliest NOTICE_DATE among the sheets
        notice_cols = [c for c in m.columns if "NOTICE_DATE" in c.upper()]
        if not notice_cols:
            continue
        m["notice_date"] = m[notice_cols].min(axis=1)

        m = m.dropna(subset=["REPORT_DATE", "notice_date"])
        m = m.sort_values("REPORT_DATE")

        # parse numeric columns
        def to_num(s):
            try:
                return float(s) if pd.notna(s) else np.nan
            except (ValueError, TypeError):
                return np.nan

        for col, name in [
            ("REPORT_DATE", None),
            ("NOTICE_DATE_b" if "NOTICE_DATE_b" in m.columns else "NOTICE_DATE", None),
        ]:
            pass

        # compute FSCORE for each report period
        prev = None
        for idx, row in m.iterrows():
            rd = row.get("REPORT_DATE")
            nd = row.get("notice_date")
            if pd.isna(rd) or pd.isna(nd):
                continue

            netprofit = to_num(row.get("PARENT_NETPROFIT"))
            total_assets = to_num(row.get("ASSET_BALANCE"))
            operate_income = to_num(row.get("TOTAL_OPERATE_INCOME"))
            operate_cost = to_num(row.get("OPERATE_COST"))
            current_assets = to_num(row.get("CURRENT_ASSET_BALANCE"))
            current_liab = to_num(row.get("CURRENT_LIAB_BALANCE"))
            total_liab = to_num(row.get("TOTAL_LIABILITIES") or row.get("LIAB_BALANCE"))
            share_capital = to_num(row.get("SHARE_CAPITAL"))
            netcash_operate = to_num(row.get("NETCASH_OPERATE"))

            if total_assets is None or total_assets == 0 or np.isnan(total_assets):
                continue
            if netprofit is None or np.isnan(netprofit):
                continue

            score = 0

            # 1. F_ROA: ROA > 0
            roa = netprofit / total_assets
            if roa > 0:
                score += 1

            # 2. F_CFO: CFO > 0
            if netcash_operate is not None and not np.isnan(netcash_operate):
                cfo = netcash_operate / total_assets
                if cfo > 0:
                    score += 1

            # 4. F_ACCRUAL: CFO > ROA
            if netcash_operate is not None and not np.isnan(netcash_operate):
                cfo_ratio = netcash_operate / total_assets
                if cfo_ratio > roa:
                    score += 1

            # 5. F_ΔLEVER: leverage decreased (total liab / total assets)
            if total_liab is not None and not np.isnan(total_liab) and total_liab > 0:
                if prev is not None and prev.get("total_liab") and prev.get("total_assets"):
                    pl = prev["total_liab"] / prev["total_assets"]
                    cl = total_liab / total_assets
                    if cl < pl:
                        score += 1

            # 6. F_ΔLIQUID: current ratio increased
            if current_assets is not None and current_liab is not None and not np.isnan(current_assets) and not np.isnan(current_liab) and current_liab > 0:
                cr = current_assets / current_liab
                if prev is not None and prev.get("cr"):
                    if cr > prev["cr"]:
                        score += 1

            # 7. F_ΔMARGIN: gross margin increased
            if operate_income is not None and operate_cost is not None and not np.isnan(operate_income) and not np.isnan(operate_cost) and operate_income > 0:
                gm = (operate_income - operate_cost) / operate_income
                if prev is not None and prev.get("gm"):
                    if gm > prev["gm"]:
                        score += 1

            # 8. F_ΔTURN: asset turnover increased
            if operate_income is not None and not np.isnan(operate_income):
                turn = operate_income / total_assets
                if prev is not None and prev.get("turn"):
                    if turn > prev["turn"]:
                        score += 1

            # 9. F_ΔSHARES: no new shares
            if share_capital is not None and not np.isnan(share_capital):
                if prev is not None and prev.get("share_capital"):
                    if share_capital <= prev["share_capital"]:
                        score += 1

            # 3. F_ΔROA: ROA improved (需要去年数据)
            if prev is not None and prev.get("roa"):
                if roa > prev["roa"]:
                    score += 1

            records.append({
                "symbol": code,
                "report_period": rd,
                "notice_date": nd,
                "fscore": score,
                "roa": roa,
                "gross_margin": (operate_income - operate_cost) / operate_income if operate_income and operate_cost and operate_income > 0 and not np.isnan(operate_income) and not np.isnan(operate_cost) else np.nan,
            })

            prev = {
                "roa": roa,
                "cr": (current_assets / current_liab) if current_assets and current_liab and not np.isnan(current_assets) and not np.isnan(current_liab) and current_liab > 0 else None,
                "gm": (operate_income - operate_cost) / operate_income if operate_income and operate_cost and operate_income > 0 and not np.isnan(operate_income) and not np.isnan(operate_cost) else None,
                "turn": operate_income / total_assets if operate_income and not np.isnan(operate_income) else None,
                "share_capital": share_capital,
                "total_liab": total_liab,
                "total_assets": total_assets,
            }
            count += 1

    print(f"  {count} FSCORE records for {len(set(r['symbol'] for r in records))} stocks")
    return pd.DataFrame(records)


def _build_panel(codes: set[str], label: str, output: Path) -> pd.DataFrame | None:
    """为指定代码集构建估值面板。"""
    if not codes:
        print(f"[{label}] 代码集为空，跳过")
        return None
    print(f"\n[{label}] 构建 {len(codes)} 只股票...")
    pe = build_pe_ttm_panel(codes)
    pb = build_pb_panel(codes)
    mcap = build_mcap_panel(codes)

    panel = pe.copy()
    if not pb.empty:
        panel = panel.merge(pb, on=["symbol", "date"], how="left")
    if not mcap.empty:
        panel = panel.merge(mcap, on=["symbol", "date"], how="left")

    panel.columns = ["symbol", "notice_date", "pe_ttm", "pb", "market_cap_yi"]
    panel["report_period"] = panel["notice_date"]
    panel = panel.sort_values(["symbol", "notice_date"])

    print(f"  {len(panel)} rows, {panel['symbol'].nunique()} stocks")
    print(f"  PE_TTM: {panel['pe_ttm'].notna().sum()}/{len(panel)}")
    output.parent.mkdir(parents=True, exist_ok=True)
    panel.to_parquet(output, index=False)
    print(f"  Saved: {output} ({panel.memory_usage(deep=True).sum() / 1024 / 1024:.1f} MB)")
    return panel


def main():
    print("=== 全市场估值面板 ===\n")

    # 全市场代码（有日线+PE_TTM）
    all_codes = all_stocks_with_daily_and_pe()
    _build_panel(all_codes, "全市场", OUTPUT_ALL)

    # B1 池
    b1 = b1_codes()
    _build_panel(b1 & all_codes, "B1池", OUTPUT_B1)

    # FSCORE（已有独立脚本 build_fscore_panel.py）
    # fscore = build_fscore_panel(all_codes)
    # if not fscore.empty:
    #     fscore_out = FINANCIAL / "fscore_panel_all.parquet"
    #     fscore.to_parquet(fscore_out, index=False)


if __name__ == "__main__":
    t0 = time.time()
    main()
    print(f"Done in {time.time() - t0:.1f}s")