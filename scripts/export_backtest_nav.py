"""回测净值曲线导出（通用接口，信号详情「回测净值」卡的数据源）。

对每个 factor_ranking 策略，从 lab 生命周期自动推导已验证回测配置并重跑引擎，
提取逐日收盘净值（BacktestResult.equity）+ 同期基准（首日重定基），落盘
data/backtest/<strategy_id>/nav.json。/api/trading/backtest/<strategy_id>/nav.json
由通用资产路由直接放行（resolveRequest 允许 dataRoot 下任意 .json，带逃逸防护）。

配置推导（单一事实来源 = lab 注册表，不在本脚本硬编码任何策略参数）：
  factor / rebalance / top_n / order / filter ← lab/strategies/<id>/ 最新版 factor_signal
  period    ← 关联验证实验（signal_id → experiments；signal_id 缺失回退 idea_id 匹配）
  universe  ← 实验 dataset_config_id（ds_b1* → B1 池；未知值回落 B1 并告警）
  benchmark ← strategy.backtest_config.benchmark（缺省 sh000905 中证500）

用法：python scripts/export_backtest_nav.py [strategy_id ...]
      无参 = 导出全部可推导策略；带参 = 仅导出指定策略。
回测段只有每日收盘净值（引擎无盘中开盘价）→ 前端画折线；
实盘段（组合账本）才有开/收净值 → 开收柱。两者前端分卡展示、明确标注。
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

REPO_ROOT = Path(__file__).resolve().parent.parent
LAB_ROOT = REPO_ROOT / "lab"
DATA_ROOT = REPO_ROOT / "data"

BENCHMARK_NAMES = {
    "sh000905": "中证500", "sh000300": "沪深300", "sh000001": "上证指数",
    "sz399001": "深证成指", "sz399006": "创业板指",
}


def latest_strategy_json(strategy_id: str) -> dict | None:
    base = LAB_ROOT / "strategies" / strategy_id / "versions"
    if not base.is_dir():
        return None
    versions = sorted(d.name for d in base.iterdir() if d.is_dir())
    if not versions:
        return None
    path = base / versions[-1] / "strategy.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def find_experiment(strategy: dict) -> dict | None:
    """signal_id → 验证实验；signal_id 缺失走 idea → linked_signals → experiments 链。

    匹配池内优先 dataset_config_id=ds_b1* 且区间与策略 backtest_config 一致者，
    取 id 最大（最新）。
    """
    experiments = []
    for path in sorted((LAB_ROOT / "experiments").glob("exp_*.json")):
        try:
            experiments.append(json.loads(path.read_text(encoding="utf-8")))
        except Exception:
            continue
    experiments = [e for e in experiments if e.get("purpose") == "signal_validation"]

    candidate_ids = []
    wanted_signal = strategy.get("signal_id")
    if wanted_signal:
        candidate_ids.append((wanted_signal, [e for e in experiments if e.get("signal_id") == wanted_signal]))
    idea_id = strategy.get("idea_id")
    if idea_id:
        idea_path = LAB_ROOT / "ideas" / f"{idea_id}.json"
        if idea_path.exists():
            idea = json.loads(idea_path.read_text(encoding="utf-8"))
            idea_signals = {s.get("id") for s in idea.get("linked_signals", []) if isinstance(s, dict)}
            candidate_ids.append((f"idea {idea_id}",
                                  [e for e in experiments if e.get("signal_id") in idea_signals]))

    cfg_period = (strategy.get("strategy_schema", {}).get("backtest_config") or {})
    for source, matched in candidate_ids:
        if not matched:
            continue
        prefer = [e for e in matched
                  if str(e.get("dataset_config_id", "")).startswith("ds_b1")
                  and e.get("period", {}).get("start") == cfg_period.get("start_date")
                  and e.get("period", {}).get("end") == cfg_period.get("end_date")]
        pool = prefer or matched
        return max(pool, key=lambda e: e.get("id", ""))
    return None


def universe_symbols(dataset_config_id: str | None) -> tuple[list[str], str, str | None]:
    """实验 dataset_config_id → (标的列表, 展示名, 告警)。未知数据集回落 B1 并告警。"""
    if dataset_config_id and not dataset_config_id.startswith("ds_b1"):
        warn = f"未知 dataset_config_id={dataset_config_id}，回落 B1 池（请确认口径）"
    else:
        warn = None
    return labdata.b1_pool(), "B1 池", warn


def export_one(strategy_id: str) -> dict:
    strategy = latest_strategy_json(strategy_id)
    if not strategy:
        return {"strategy_id": strategy_id, "skipped": "策略注册表无此策略"}
    if strategy.get("signal_type") != "factor_ranking":
        return {"strategy_id": strategy_id, "skipped": f"signal_type={strategy.get('signal_type')} 非因子排序，无横截面回测"}
    fs = strategy.get("factor_signal")
    if not fs:
        return {"strategy_id": strategy_id, "skipped": "缺 factor_signal 配置"}

    experiment = find_experiment(strategy)
    if not experiment:
        return {"strategy_id": strategy_id, "skipped": "未找到关联验证实验（signal_id/idea_id 均无匹配）"}
    period = experiment.get("period") or {}
    start, end = period.get("start"), period.get("end")
    if not start or not end:
        return {"strategy_id": strategy_id, "skipped": "实验 period 缺失"}

    symbols, universe_label, warn = universe_symbols(experiment.get("dataset_config_id"))
    benchmark = (strategy.get("strategy_schema", {}).get("backtest_config") or {}).get("benchmark") or "sh000905"
    benchmark_name = BENCHMARK_NAMES.get(benchmark, benchmark)

    factor = {"metric": fs.get("metric"), "args": fs.get("args", {})}
    filt = fs.get("filter") or None
    closes, opens, volumes, amounts, covered = labdata.load_universe(symbols, start, end)
    market = labdata.load_market_closes(benchmark)
    needed, notice_fields = factor_signal.collect_data_requirements(factor["metric"], filt)
    panels = labdata.load_financial_union(covered, start, end, needed, notice_fields)
    data = MarketData(closes, opens, volumes=volumes, market_closes=market,
                      pe_ttm_panel=panels.get("pe_ttm_panel"),
                      fscore_panel=panels.get("fscore_panel"),
                      fscore_raw=panels.get("fscore_raw"),
                      factor_raw=panels.get("factor_raw"),
                      balance_raw=panels.get("balance_raw"),
                      financials=panels.get("financials"))
    payload, result = bf._run_template(data, covered, start, end, factor,
                                       fs.get("rebalance", "monthly"), fs.get("top_n", 10),
                                       fs.get("order", "asc"), False, filt,
                                       benchmark, None)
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
        "strategy_id": strategy_id,
        "experiment_id": experiment.get("id"),
        "generated_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S+08:00"),
        "config": {
            "factor": factor, "filter": filt,
            "rebalance": fs.get("rebalance", "monthly"), "top_n": fs.get("top_n", 10),
            "order": fs.get("order", "asc"),
            "universe": f"{universe_label}（{len(covered)} 只）",
            "benchmark": benchmark, "benchmark_name": benchmark_name,
            "period": f"{points[0]['date']} ~ {points[-1]['date']}",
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
    out_dir = DATA_ROOT / "backtest" / strategy_id
    out_dir.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=out_dir, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(json.dumps(asset, ensure_ascii=False, allow_nan=False, indent=1) + "\n")
    os.replace(tmp, out_dir / "nav.json")
    note = f"；{warn}" if warn else ""
    return {"strategy_id": strategy_id, "experiment_id": experiment.get("id"),
            "points": len(points), "benchmark": f"{benchmark_name}({benchmark})",
            "annual_return": asset["metrics"]["annual_return"],
            "excess_t": asset["metrics"]["excess_t"], "note": note}


def discover() -> list[str]:
    index = LAB_ROOT / "strategies" / "index.json"
    ids = json.loads(index.read_text(encoding="utf-8")).get("strategies", []) if index.exists() else []
    out = []
    for sid in ids:
        strategy = latest_strategy_json(sid)
        if strategy and strategy.get("signal_type") == "factor_ranking":
            out.append(sid)
    return out


def main(argv: list[str]) -> dict:
    targets = argv or discover()
    results = [export_one(sid) for sid in targets]
    return {"exported": [r for r in results if "skipped" not in r],
            "skipped": [r for r in results if "skipped" in r]}


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1:]), ensure_ascii=False, indent=1))
