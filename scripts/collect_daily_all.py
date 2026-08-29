#!/usr/bin/env python
"""全市场日线建库驱动（新浪 hfq，复用 pipeline.collect_stock.fetch_daily）。

与 pipeline/b1.py 的区别：独立进度文件（data/logs/daily_all_state.json），
**不改 b1_state.json**（B1 池语义不变）。断点续传：跳过 done；失败记 failed 可重试。
用法：python scripts/collect_daily_all.py [--sleep 0.8] [--limit N]
"""
import argparse
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys_path = str(ROOT)
if sys_path not in __import__("sys").path:
    __import__("sys").path.insert(0, sys_path)

from pipeline.collect_stock import fetch_daily, daily_path  # noqa: E402

LIST_FILE = ROOT / "data" / "reference" / "all_a_codes.json"
STATE = ROOT / "data" / "logs" / "daily_all_state.json"


def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"done": [], "failed": {}}


def save_state(state: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="全市场日线建库（断点续传）")
    ap.add_argument("--sleep", type=float, default=0.8, help="限速秒（默认 0.8）")
    ap.add_argument("--limit", type=int, default=0, help="本轮最多处理 N 只（0=不限）")
    args = ap.parse_args()

    symbols = json.loads(LIST_FILE.read_text(encoding="utf-8"))["symbols"]
    state = load_state()
    done = set(state.get("done", []))
    failed = state.get("failed", {})
    pending = [s for s in symbols if s not in done]
    print(f"全市场 {len(symbols)} 只；已完成 {len(done)}，本轮待处理 {len(pending)}")
    processed = 0
    for i, sym in enumerate(pending):
        if args.limit and processed >= args.limit:
            break
        try:
            fetch_daily(sym, adjust="hfq")
            done.add(sym)
            failed.pop(sym, None)
        except Exception as e:  # noqa: BLE001 —— 失败记录不阻塞（对齐 b1 原则）
            failed[sym] = str(e)[:120]
            print(f"  [fail] {sym}: {str(e)[:80]}")
        processed += 1
        if processed % 20 == 0:
            state.update({"done": sorted(done), "failed": failed})
            save_state(state)
            print(f"  [{i+1}/{len(pending)}] 完成 {len(done)} / 失败 {len(failed)}")
        time.sleep(args.sleep)
    state.update({"done": sorted(done), "failed": failed})
    save_state(state)
    print(f"本轮处理 {processed} 只；累计完成 {len(done)} / 失败 {len(failed)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
