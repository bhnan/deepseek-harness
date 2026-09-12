"""原油日频数据采集 → data/macro/oil/（单一数据源：FRED，全量重拉，幂等）。

来源（2026-09-11 交叉验证通过）：
  FRED DCOILWTICO    WTI 现货日频收盘价（EIA 官方口径），主序列
  FRED DCOILBRENTEU  Brent 现货日频收盘价（同源备用；嫌多可删 main() jobs 里一行）

单源决策（2026-09-11）：按"单一数据源、不增加系统复杂度"收敛为 FRED。
新浪外盘日K曾通过互证（分年 corr 0.79~0.95）但按单源决策移除——非质量问题；
INE sc 未通过互证（corr 0.14）已弃用。如将来需要 OHLC/成交量再做单源评估。

用法：python scripts/fetch_oil_daily.py
调度：dsh cron 任务 oil-daily，每天 16:30 (Asia/Shanghai) 自动运行。
"""
import io
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "macro" / "oil"


def _retry(fn, tries=3, wait=2):
    last = None
    for _ in range(tries):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(wait)
    raise RuntimeError(f"重试 {tries} 次仍失败: {last}")


def fetch_fred(series_id: str) -> pd.DataFrame:
    """FRED 日频现货：'.'（美国假日等无观测日）视为缺失，仅保留有观测日。"""
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
    txt = _retry(lambda: requests.get(url, timeout=30).text)
    df = pd.read_csv(io.StringIO(txt))
    df.columns = ["date", "close"]
    df["date"] = pd.to_datetime(df["date"])
    df["close"] = pd.to_numeric(df["close"], errors="coerce")
    return df.dropna(subset=["close"]).reset_index(drop=True)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [
        ("wti_spot_fred.parquet", "FRED DCOILWTICO(主)", "DCOILWTICO"),
        ("brent_spot_fred.parquet", "FRED DCOILBRENTEU", "DCOILBRENTEU"),
    ]
    print(f"输出目录：{OUT}", flush=True)
    for fname, label, sid in jobs:
        df = fetch_fred(sid)
        df.to_parquet(OUT / fname, index=False)
        print(f"[OK] {label:22s} -> {fname}: {len(df)} 行, "
              f"{df['date'].min():%F} ~ {df['date'].max():%F}", flush=True)
    print("完成。", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
