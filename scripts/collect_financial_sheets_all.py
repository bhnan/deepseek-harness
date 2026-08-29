#!/usr/bin/env python
"""全市场三大报表采集（东财）：利润表 / 资产负债表 / 现金流量表，断点续传。

输出目录（原始全历史 dump，每股一份 CSV）：
  data/pit_financial/raw_profit_sheets/{SH600000}.csv      （既有目录，扩采对齐）
  data/pit_financial/raw_balance_sheets/{SH600000}.csv     （新增）
  data/pit_financial/raw_cashflow_sheets/{SH600000}.csv    （新增）
用法：python scripts/collect_financial_sheets_all.py [--sleep 1.0] [--limit N] [--only profit|balance|cashflow]
"""
import argparse
import json
import time
from pathlib import Path

import akshare as ak

ROOT = Path(__file__).resolve().parents[1]
sys_path = str(ROOT)
if sys_path not in __import__("sys").path:
    __import__("sys").path.insert(0, sys_path)

from tools.normalize import to_symbol  # noqa: E402

LIST_FILE = ROOT / "data" / "reference" / "all_a_codes.json"
STATE = ROOT / "data" / "logs" / "financial_all_state.json"
STATEMENTS = {
    "profit": ("stock_profit_sheet_by_report_em", ROOT / "data" / "pit_financial" / "raw_profit_sheets"),
    "balance": ("stock_balance_sheet_by_report_em", ROOT / "data" / "pit_financial" / "raw_balance_sheets"),
    "cashflow": ("stock_cash_flow_sheet_by_report_em", ROOT / "data" / "pit_financial" / "raw_cashflow_sheets"),
}


def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"done": [], "failed": {}}


def save_state(state: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="全市场三大报表采集（断点续传）")
    ap.add_argument("--sleep", type=float, default=1.0, help="限速秒（默认 1.0）")
    ap.add_argument("--limit", type=int, default=0, help="本轮最多处理 N 只（0=不限）")
    ap.add_argument("--only", choices=list(STATEMENTS), help="只采某一张表")
    args = ap.parse_args()

    statements = {args.only: STATEMENTS[args.only]} if args.only else STATEMENTS
    symbols = json.loads(LIST_FILE.read_text(encoding="utf-8"))["symbols"]
    state = load_state()
    done = set(state.get("done", []))
    failed = state.get("failed", {})

    # 展开任务：每股 × 每表
    tasks = []
    for sym in symbols:
        em = to_symbol(sym).upper()
        for kind, (func, out_dir) in statements.items():
            key = f"{kind}:{em}"
            if key in done:
                continue
            tasks.append((sym, em, kind, func, out_dir, key))
    print(f"全市场 {len(symbols)} 只 × {len(statements)} 表；待处理 {len(tasks)} 项")
    processed = 0
    for sym, em, kind, func, out_dir, key in tasks:
        if args.limit and processed >= args.limit:
            break
        path = out_dir / f"{em}.csv"
        try:
            df = getattr(ak, func)(symbol=em)
            if df is None or df.empty:
                raise ValueError("empty response")
            out_dir.mkdir(parents=True, exist_ok=True)
            df.to_csv(path, index=False)
            done.add(key)
            failed.pop(key, None)
        except Exception as e:  # noqa: BLE001
            failed[key] = str(e)[:120]
            print(f"  [fail] {key}: {str(e)[:80]}")
        processed += 1
        if processed % 30 == 0:
            state.update({"done": sorted(done), "failed": failed})
            save_state(state)
            print(f"  [{processed}/{len(tasks)}] 完成 {len(done)} / 失败 {len(failed)}")
        time.sleep(args.sleep)
    state.update({"done": sorted(done), "failed": failed})
    save_state(state)
    print(f"本轮处理 {processed} 项；累计完成 {len(done)} / 失败 {len(failed)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
