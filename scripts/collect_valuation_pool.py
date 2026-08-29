#!/usr/bin/env python
"""B1 池估值扩采 + 每日增量（百度股市通，PB/PE_TTM/总市值）。

用途：把 data/pit_valuation/ 的覆盖从旧实验池（1310 只）对齐到 B1 行情池（499 只），
并为已有股票追加最新数据（解决滞后）。T1 估值因子（价值/小盘）的数据底座。

行为：
- 对池内每只股票 × 3 个指标调 akshare.stock_zh_valuation_baidu，与既有 CSV 合并去重
- 断点续传：data/logs/valuation_pool_state.json 记录已完成项；重跑跳过
- 限速：--sleep 控制调用间隔（默认 0.6s；499×3 ≈ 1497 次约 25-40 分钟）
用法：
  python scripts/collect_valuation_pool.py                # 全池
  python scripts/collect_valuation_pool.py --limit 3      # 冒烟
  python scripts/collect_valuation_pool.py --sleep 0.3
"""
import argparse
import json
import time
from pathlib import Path

import akshare as ak
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
VAL_DIR = ROOT / "data" / "pit_valuation"
STATE = ROOT / "data" / "logs" / "valuation_pool_state.json"
B1_STATE = ROOT / "data" / "stock" / "b1_state.json"
METRICS = {"pb": "市净率", "pe_ttm": "市盈率(TTM)", "market_cap_yi": "总市值"}


def b1_pool() -> list[str]:
    state = json.loads(B1_STATE.read_text(encoding="utf-8"))
    done = state.get("done", [])
    failed = set(state.get("failed", []))
    return [s for s in done if s not in failed]


def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"done": [], "errors": []}


def save_state(state: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")


def merge_csv(path: Path, new: pd.DataFrame) -> int:
    """与既有 CSV 合并去重（按 date 保留最新），返回合并后行数。日期统一为字符串。"""
    new = new.copy()
    new["date"] = new["date"].astype(str)
    if path.exists():
        old = pd.read_csv(path, dtype={"date": str})
        df = pd.concat([old, new]).drop_duplicates(subset="date", keep="last")
    else:
        df = new
    df = df.sort_values("date")
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return len(df)


def main() -> int:
    ap = argparse.ArgumentParser(description="B1 池估值扩采/增量")
    ap.add_argument("--sleep", type=float, default=0.6, help="调用间隔秒（限速）")
    ap.add_argument("--limit", type=int, default=0, help="只处理前 N 只（冒烟用，0=全部）")
    ap.add_argument("--symbols", help="逗号分隔指定股票（如 sz002074,sh601398），优先于 --limit")
    ap.add_argument("--symbols-file", help="从 JSON 清单读股票（如 data/reference/all_a_codes.json，全市场）")
    args = ap.parse_args()

    pool = b1_pool()
    if args.symbols_file:
        pool = sorted(set(json.loads(Path(args.symbols_file).read_text(encoding="utf-8"))["symbols"]))
    if args.symbols:
        want = {s.strip() for s in args.symbols.split(",") if s.strip()}
        pool = [s for s in pool if s in want] or sorted(want)
    if args.limit:
        pool = pool[:args.limit]
    state = load_state()
    done = set(state.get("done", []))
    errors = list(state.get("errors", []))

    print(f"池: {len(pool)} 只 × {len(METRICS)} 指标；已完成 {len(done)} 项（断点续传）")
    total = added = failed = 0
    for i, sym in enumerate(pool):
        code = sym[2:]
        for metric, indicator in METRICS.items():
            key = f"{metric}:{code}"
            total += 1
            if key in done:
                continue
            path = VAL_DIR / metric / f"{code}.csv"
            try:
                df = ak.stock_zh_valuation_baidu(symbol=code, indicator=indicator, period="全部")
                if df is None or df.empty:
                    raise ValueError("empty response")
                n = merge_csv(path, df[["date", "value"]])
                done.add(key)
                added += 1
                if added % 50 == 0:
                    print(f"  [{i+1}/{len(pool)}] {sym} {metric} → {n} 行")
                    save_state({"done": sorted(done), "errors": errors[-50:]})
            except Exception as e:  # noqa: BLE001 —— 单项失败不阻塞（对齐管道 D3 原则）
                failed += 1
                errors.append(f"{key}: {str(e)[:120]}")
                print(f"  [fail] {key}: {str(e)[:80]}")
            time.sleep(args.sleep)
    save_state({"done": sorted(done), "errors": errors[-50:]})
    print(f"完成：新增 {added} 项 / 失败 {failed} / 累计完成 {len(done)}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
