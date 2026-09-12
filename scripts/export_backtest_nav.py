"""回测净值曲线导出（信号详情「回测净值」卡的数据源）。

对已定案的策略配置重跑回测，提取引擎逐日收盘净值（BacktestResult.equity）+
同期基准（首日重定基），落盘为 data/backtest/<strategy_id>/nav.json。
/​api/trading/backtest/<strategy_id>/nav.json 由通用资产路由直接放行（resolveRequest
允许 dataRoot 下任意 .json，带路径逃逸防护），前端无需 host 改动。

回测段只有每日收盘净值（引擎不产出盘中开盘价）→ 前端画折线；
实盘段（组合账本）才有开/收净值 → 开收柱。两者在前端分卡展示、明确标注。

用法：python scripts/export_backtest_nav.py
配置（与 idea_025/exp_009 文档口径一致，勿随意改动）：
  B1 池 · return(5) asc · fscore>=6 过滤 · Top10 · weekly · 2020-01-02~2026-08-28 · sh000905
"""
import json
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from backtest import factor_signal
from backtest.data import MarketData
from tools import backtest_factor as bf
from tools import labdata

STRATEGY_ID = "factor-fscore-reversal"
EXPERIMENT_ID = "exp_009"
FACTOR = {"metric": "return", "args": {"window": 5}}
FILTER = {"metric": "fscore", "op": ">=", "value": 6}
START, END, BENCHMARK = "2020-01-02", "2026-08-28", "sh000905"
REBALANCE, TOP_N, ORDER = "weekly", 10, "asc"


def main() -> dict:
    symbols = labdata.b1_pool()
    closes, opens, volumes, covered = labdata.load_universe(symbols, START, END)
    market = labdata.load_market_closes(BENCHMARK)
    metrics, notice_fields = factor_signal.collect_data_requirements(FACTOR["metric"], FILTER)
    panels = labdata.load_financial_union(covered, START, END, metrics, notice_fields)
    data = MarketData(closes, opens, volumes=volumes, market_closes=market,
                      pe_ttm_panel=panels.get("pe_ttm_panel"),
                      fscore_panel=panels.get("fscore_panel"),
                      fscore_raw=panels.get("fscore_raw"),
                      factor_raw=panels.get("factor_raw"),
                      balance_raw=panels.get("balance_raw"),
                      financials=panels.get("financials"))
    # _run_template 返回 (payload, engine_result)；equity = 逐日收盘净值
    payload, result = bf._run_template(data, covered, START, END, FACTOR,
                                       REBALANCE, TOP_N, ORDER, False, FILTER,
                                       BENCHMARK, None)
    equity = result.equity
    bench_full = market[(market.index >= equity.index[0]) & (market.index <= equity.index[-1])].iloc[:, 0]
    bench = bench_full / bench_full.iloc[0]
    points = []
    for day, value in equity.items():
        date = str(day.date()) if hasattr(day, "date") else str(day)[:10]
        point = {"date": date, "nav": round(float(value), 6)}
        if day in bench.index:
            point["benchmark_nav"] = round(float(bench.loc[day]), 6)
        points.append(point)
    summary = payload.get("metrics") or {}
    asset = {
        "schema_version": "1.0",
        "kind": "backtest_nav",
        "strategy_id": STRATEGY_ID,
        "experiment_id": EXPERIMENT_ID,
        "generated_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S+08:00"),
        "config": {
            "factor": FACTOR, "filter": FILTER, "rebalance": REBALANCE,
            "top_n": TOP_N, "order": ORDER, "universe": f"B1 池（{len(covered)} 只）",
            "benchmark": BENCHMARK, "period": f"{points[0]['date']} ~ {points[-1]['date']}",
        },
        "metrics": {
            "annual_return": (summary.get("strategy") or {}).get("annual_return"),
            "excess_return": summary.get("excess_return"),
            "sharpe": (summary.get("strategy") or {}).get("sharpe"),
            "max_drawdown": (summary.get("strategy") or {}).get("max_drawdown"),
            "excess_t": (summary.get("monthly_excess_t") or {}).get("t"),
        },
        "points": points,
    }
    out_dir = Path(__file__).resolve().parent.parent / "data" / "backtest" / STRATEGY_ID
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "nav.json"
    fd, tmp = tempfile.mkstemp(dir=out_dir, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(json.dumps(asset, ensure_ascii=False, allow_nan=False, indent=1) + "\n")
    os.replace(tmp, out)
    return {"written": str(out.relative_to(out_dir.parent.parent)),
            "points": len(points),
            "annual_return": asset["metrics"]["annual_return"],
            "excess_t": asset["metrics"]["excess_t"]}


if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False))
