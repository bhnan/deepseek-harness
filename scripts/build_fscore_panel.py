#!/usr/bin/env python3
"""Build FSCORE (Piotroski F-Score 0-9) panel from financial statements.

Input : raw financial CSV sheets under data/pit_financial/raw_*_sheets/
        + 一组纯数字股票代码
Output: data/pit_financial/fscore_panel_b1.parquet   (默认, B1 池)
        data/pit_financial/fscore_panel_all.parquet  (--all, 全市场)

用法:
  python scripts/build_fscore_panel.py           # 只建 B1
  python scripts/build_fscore_panel.py --all     # B1 + 全市场
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FINANCIAL = ROOT / "data" / "pit_financial"
B1_STATE = ROOT / "data" / "stock" / "b1_state.json"
DAILY_DIR = ROOT / "data" / "stock" / "daily"
OUTPUT_B1 = FINANCIAL / "fscore_panel_b1.parquet"
OUTPUT_ALL = FINANCIAL / "fscore_panel_all.parquet"


# ---- 代码集 ----

def b1_codes() -> set[str]:
    state = json.loads(B1_STATE.read_text(encoding="utf-8"))
    return {s.replace("sh", "").replace("sz", "").replace("bj", "")
            for s in state.get("done", [])}


def all_daily_codes() -> set[str]:
    """有日线数据的全市场纯数字代码。"""
    codes = set()
    for d in os.listdir(DAILY_DIR):
        p = DAILY_DIR / d / "hfq.parquet"
        if p.exists() and p.stat().st_size > 1000:
            codes.add(d.replace("sh", "").replace("sz", "").replace("bj", ""))
    return codes


# ---- 工具 ----

# FSCORE 计算需要的列（不同报表子集，与 _col 的候选名对齐）
PROFIT_COLS = ["REPORT_DATE", "NOTICE_DATE", "PARENT_NETPROFIT", "NETPROFIT",
               "TOTAL_OPERATE_INCOME", "OPERATE_INCOME",
               "TOTAL_OPERATE_COST", "OPERATE_COST"]
BALANCE_COLS = ["REPORT_DATE", "NOTICE_DATE", "TOTAL_ASSETS", "ASSET_BALANCE",
                "LIAB_EQUITY_BALANCE", "TOTAL_LIABILITIES", "LIAB_BALANCE",
                "TOTAL_CURRENT_ASSETS", "CURRENT_ASSET_BALANCE",
                "TOTAL_CURRENT_LIAB", "CURRENT_LIAB_BALANCE", "SHARE_CAPITAL"]
CASHFLOW_COLS = ["REPORT_DATE", "NOTICE_DATE", "NETCASH_OPERATE"]


def _to_num(v) -> float | None:
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return None
    try:
        f = float(v)
        return None if np.isnan(f) or np.isinf(f) else f
    except (ValueError, TypeError):
        return None


def _col(df: pd.DataFrame, *names: str) -> str | None:
    for name in names:
        if name in df.columns:
            return name
    return None


def load_raw(code: str, subdir: str, want_cols: list[str]) -> pd.DataFrame | None:
    """Load raw CSV for a stock, trying SH/SZ prefixes, only reading needed columns."""
    for prefix in ("SH", "SZ"):
        p = FINANCIAL / subdir / f"{prefix}{code}.csv"
        if p.exists():
            # 先读表头，确定实际存在的列，再 usecols 只读需要的（内存友好）
            try:
                header = pd.read_csv(p, nrows=0)
                keep = [c for c in want_cols if c in header.columns]
                df = pd.read_csv(p, usecols=keep, low_memory=False)
            except Exception:
                df = pd.read_csv(p, dtype=str, low_memory=False)
            if not df.empty:
                return df
    return None


# ---- 核心 FSCORE ----

def build_fscore_panel(codes: set[str], log_every: int = 200) -> pd.DataFrame:
    """为给定代码集构建 FSCORE 面板。

    每个报告期计算 Piotroski F-score（0-9）：
      F1 ROA>0, F2 CFO>0, F3 ΔROA, F4 CFO>ROA, F5 Δ杠杆下降,
      F6 流动比率升, F7 毛利率升, F8 资产周转升, F9 无新增股本

    log_every: 每处理 N 只打印进度并主动 gc。
    """
    import gc

    records: list[dict] = []
    skipped_no_data = 0
    skipped_no_merge = 0

    # 用更省内存的数值类型：价格/财务数字用 float32，日期串
    codes_sorted = sorted(codes)
    total = len(codes_sorted)

    for idx, code in enumerate(codes_sorted):
        if (idx + 1) % log_every == 0 or idx == total - 1:
            print(f"    [{idx + 1}/{total}] {code} ...", flush=True)

        pf = load_raw(code, "raw_profit_sheets", PROFIT_COLS)
        bf = load_raw(code, "raw_balance_sheets", BALANCE_COLS)
        cf = load_raw(code, "raw_cashflow_sheets", CASHFLOW_COLS)

        if pf is None or bf is None:
            skipped_no_data += 1
            continue

        for c in ["REPORT_DATE", "NOTICE_DATE"]:
            if c in pf.columns:
                pf[c] = pd.to_datetime(pf[c], errors="coerce")
            if c in bf.columns:
                bf[c] = pd.to_datetime(bf[c], errors="coerce")
        if cf is not None:
            for c in ["REPORT_DATE", "NOTICE_DATE"]:
                if c in cf.columns:
                    cf[c] = pd.to_datetime(cf[c], errors="coerce")

        m = pf.merge(bf, on="REPORT_DATE", how="inner", suffixes=("_p", "_b"))
        if cf is not None:
            cf_sub = cf[["REPORT_DATE", "NETCASH_OPERATE"]].drop_duplicates(subset="REPORT_DATE")
            m = m.merge(cf_sub, on="REPORT_DATE", how="left")

        if m.empty:
            skipped_no_merge += 1
            continue

        nd_cols = [c for c in m.columns if "NOTICE_DATE" in c]
        m["notice_date"] = m[nd_cols].min(axis=1) if nd_cols else pd.NaT
        m = m.dropna(subset=["REPORT_DATE", "notice_date"])
        m = m.sort_values("REPORT_DATE")

        total_assets_col = _col(m, "TOTAL_ASSETS", "ASSET_BALANCE", "LIAB_EQUITY_BALANCE")
        total_liab_col = _col(m, "TOTAL_LIABILITIES", "LIAB_BALANCE")
        current_assets_col = _col(m, "TOTAL_CURRENT_ASSETS", "CURRENT_ASSET_BALANCE")
        current_liab_col = _col(m, "TOTAL_CURRENT_LIAB", "CURRENT_LIAB_BALANCE")
        netprofit_col = _col(m, "PARENT_NETPROFIT", "NETPROFIT")
        income_col = _col(m, "TOTAL_OPERATE_INCOME", "OPERATE_INCOME")
        cost_col = _col(m, "TOTAL_OPERATE_COST", "OPERATE_COST")
        share_col = _col(m, "SHARE_CAPITAL")
        operate_cash_col = _col(m, "NETCASH_OPERATE")

        if total_assets_col is None or netprofit_col is None:
            skipped_no_merge += 1
            continue

        prev: dict = {}
        for _, row in m.iterrows():
            rd = row.get("REPORT_DATE")
            nd = row.get("notice_date")
            if pd.isna(rd) or pd.isna(nd):
                continue

            ta = _to_num(row.get(total_assets_col))
            np_val = _to_num(row.get(netprofit_col))
            if ta is None or ta <= 0 or np_val is None:
                continue

            roa = np_val / ta
            tl = _to_num(row.get(total_liab_col)) if total_liab_col else None
            ca = _to_num(row.get(current_assets_col)) if current_assets_col else None
            cl = _to_num(row.get(current_liab_col)) if current_liab_col else None
            income = _to_num(row.get(income_col)) if income_col else None
            cost = _to_num(row.get(cost_col)) if cost_col else None
            shares = _to_num(row.get(share_col)) if share_col else None
            oc = _to_num(row.get(operate_cash_col)) if operate_cash_col else None

            score = 0
            if roa > 0:
                score += 1                       # F1 ROA > 0
            if oc is not None and oc > 0:
                score += 1                       # F2 CFO > 0
            if prev.get("roa") is not None and roa > prev["roa"]:
                score += 1                       # F3 ΔROA 改善
            if oc is not None:
                cfo_ratio = oc / ta
                if cfo_ratio > roa and cfo_ratio > 0:
                    score += 1                   # F4 CFO > ROA
            if tl is not None and prev.get("leverage") is not None:
                curr_lev = tl / ta
                if curr_lev < prev["leverage"]:
                    score += 1                   # F5 杠杆下降
            if (ca is not None and cl is not None and cl > 0
                    and prev.get("cr") is not None):
                cr = ca / cl
                if cr > prev["cr"]:
                    score += 1                   # F6 流动比率升
            if income is not None and cost is not None and income > 0 \
                    and prev.get("gm") is not None:
                gm = (income - cost) / income
                if gm > prev["gm"]:
                    score += 1                   # F7 毛利率升
            if income is not None and income > 0 and prev.get("turn") is not None:
                turn = income / ta
                if turn > prev["turn"]:
                    score += 1                   # F8 资产周转升
            if shares is not None and prev.get("shares") is not None:
                if shares <= prev["shares"]:
                    score += 1                   # F9 无新增股本

            gross_margin = ((income - cost) / income
                            if income is not None and cost is not None and income > 0
                            else None)
            records.append({
                "symbol": code,
                "report_period": rd,
                "notice_date": nd,
                "fscore": score,
                "roa": roa,
                "gross_margin": gross_margin,
                "leverage": (tl / ta) if tl is not None and ta > 0 else None,
            })

            prev = {
                "roa": roa,
                "leverage": (tl / ta) if tl is not None and ta > 0 else None,
                "cr": (ca / cl) if ca is not None and cl is not None and cl > 0 else None,
                "gm": (income - cost) / income if income is not None and cost is not None and income > 0 else None,
                "turn": income / ta if income is not None and income > 0 else None,
                "shares": shares,
            }

        # 释放本只股票的临时 DataFrame（防水管内存累积）
        del pf, bf
        if cf is not None:
            del cf
        del m
        if (idx + 1) % log_every == 0:
            gc.collect()

    print(f"  {len(records)} FSCORE records for "
          f"{len(set(r['symbol'] for r in records))} stocks "
          f"(skip_no_data={skipped_no_data}, skip_no_merge={skipped_no_merge})")
    df = pd.DataFrame(records)
    if not df.empty:
        df["notice_date"] = pd.to_datetime(df["notice_date"])
        df = df.sort_values(["symbol", "notice_date"])
    return df


# ---- 入口 ----

def main() -> None:
    ap = argparse.ArgumentParser(description="Build FSCORE panels")
    ap.add_argument("--all", action="store_true",
                    help="同时构建全市场面板（默认只建 B1）")
    args = ap.parse_args()

    b1 = b1_codes()
    print(f"B1 pool: {len(b1)} stocks")
    df = build_fscore_panel(b1)
    if not df.empty:
        OUTPUT_B1.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(OUTPUT_B1, index=False)
        print(f"Saved B1: {OUTPUT_B1} ({len(df)} rows, {df['symbol'].nunique()} stocks)")
        print(f"B1 FSCORE:\n{df['fscore'].value_counts().sort_index()}")

    if args.all:
        all_codes = all_daily_codes()
        print(f"\n全市场: {len(all_codes)} stocks")
        df_all = build_fscore_panel(all_codes)
        if not df_all.empty:
            OUTPUT_ALL.parent.mkdir(parents=True, exist_ok=True)
            df_all.to_parquet(OUTPUT_ALL, index=False)
            print(f"Saved all: {OUTPUT_ALL} ({len(df_all)} rows, "
                  f"{df_all['symbol'].nunique()} stocks)")


if __name__ == "__main__":
    t0 = time.time()
    main()
    print(f"Done in {time.time() - t0:.1f}s")