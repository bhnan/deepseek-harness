"""T1 个股横截面因子模板回测（spec docs/backtest-tools/spec.md）。

排序与筛选分离：factor={metric,args} 供排序；filter（可选 DSL 布尔）先筛后排。
频率=策略包装器：engine 保持逐日两阶段，调仓日换目标、其余日持仓不变。
save=true 时正式落盘 lab/runs + lab/evaluations（经 lifecycle/store.py，不可变）。
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime

import pandas as pd

from ._util import REPO_ROOT, DataError, ParamError
from . import labdata, stats
from .dates import latest
from .normalize import to_symbol
from backtest.data import MarketData
from backtest.dsl import DSLValidationError, validate
from backtest.engine import BacktestEngine
from backtest import factor_signal

REBALANCE = ("daily", "weekly", "monthly")
ORDERS = ("desc", "asc")


def _rebalance_days(days: pd.DatetimeIndex, rebalance: str) -> set:
    """调仓日集合：monthly/weekly 取每期最后一个交易日，daily 全部。"""
    if rebalance == "daily":
        return set(days)
    keys: dict = {}
    for d in days:  # 升序遍历 → 期末覆盖
        if rebalance == "weekly":
            iso = d.isocalendar()
            k = (iso[0], iso[1])
        else:
            k = (d.year, d.month)
        keys[k] = d
    return set(keys.values())


def _pick(view, factor: dict, symbols: list[str], top_n: int, order: str,
          pos_filter: bool, filter_expr: dict | None) -> list[str]:
    """因子值全池求值 → 过滤 → 排序 → TopN。NaN 不入池。

    iter2：实现迁移至 backtest/factor_signal.py（回测与每日扫描唯一共享实现），
    此处保留薄包装以兼容历史调用方。
    """
    return factor_signal.pick(view, factor, symbols, top_n, order,
                              pos_filter, filter_expr)


def _save(payload: dict, result, experiment_id: str) -> dict:
    """正式落盘 run + evaluation（经 lifecycle/store.py，不可变）。"""
    from lifecycle import store

    now = datetime.now()
    ts = now.strftime("%Y%m%d_%H%M")
    run_id = f"run_{ts}"
    eval_id = f"eval_{ts}"
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT,
                                capture_output=True, text=True, timeout=10).stdout.strip() or "local"
    except Exception:
        commit = "local"
    resolved = {"factor": payload["factor"], "rebalance": payload["rebalance"],
                "top_n": payload["top_n"], "order": payload["order"],
                "universe": payload["universe"], "pos_filter": payload["pos_filter"],
                "filter": payload["filter"], "period": payload["period"],
                "benchmark": payload["benchmark"]}
    m = payload["metrics"]
    strat = m.get("strategy", {})
    if any(strat.get(k) is None for k in ("annual_return", "sharpe", "max_drawdown")):
        raise DataError("metrics_insufficient: 数据不足以计算必填指标，拒绝落盘")
    run = {
        "id": run_id,
        "experiment_id": experiment_id,
        "started_at": now.isoformat(timespec="seconds"),
        "finished_at": now.isoformat(timespec="seconds"),
        "status": "success",
        "environment": {
            "engine": "pandas-backtester",
            "engine_version": "0.1.0",
            "code_commit": commit,
            "data_version": f"cn_stock_{payload['period']['end'].replace('-', '')}",
            "config_hash": hashlib.sha256(
                json.dumps(resolved, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16],
        },
        "resolved_config": resolved,
        "guardrails": result.guardrails,
    }
    evaluation = {
        "id": eval_id,
        "run_id": run_id,
        "evaluation_plan_id": "adhoc_default",
        "plan": {"metrics": ["annual_return", "excess_return", "sharpe", "max_drawdown"],
                 "segments": ["year"]},   # schema 枚举；样本内外放 segments_result
        "metrics": {
            "annual_return": m["strategy"]["annual_return"],
            "excess_return": m.get("excess_return"),
            "sharpe": m["strategy"]["sharpe"],
            "max_drawdown": m["strategy"]["max_drawdown"],
        },
        "segments_result": {k: m[k] for k in ("in_sample", "out_sample") if k in m},
    }
    from lifecycle.store import save_exec

    run_path = save_exec("backtest_run", run)
    eval_path = save_exec("evaluation", evaluation)

    def _rel(p: Path) -> str:
        try:
            return str(p.relative_to(REPO_ROOT))
        except ValueError:      # 测试注入的 LAB_ROOT 在仓库外
            return str(p)

    return {"run_id": run_id, "evaluation_id": eval_id,
            "paths": [_rel(run_path), _rel(eval_path)]}


def _run_template(data: MarketData, covered: list[str], start: str, end: str,
                  factor: dict, rebalance: str, top_n: int, order: str,
                  pos_filter: bool, filter_expr: dict | None,
                  benchmark: str, in_sample_end: str | None):
    """模板核心（数据已装载，可测试注入）。返回 (payload, engine_result)。"""
    idx = data.closes.index
    days = idx[(idx >= pd.Timestamp(start)) & (idx <= pd.Timestamp(end))]
    if len(days) < 3:
        raise DataError(f"period_no_data: {start}~{end} 仅 {len(days)} 个交易日")
    reb_days = _rebalance_days(days, rebalance)
    state = {"target": [], "empty_days": []}

    def strategy(view, day):
        if day in reb_days:
            state["target"] = _pick(view, factor, covered, top_n, order,
                                    pos_filter, filter_expr)
            if filter_expr is not None and not state["target"]:
                state["empty_days"].append(str(day.date()))
        return state["target"]

    engine = BacktestEngine(data)
    result = engine.run(strategy, days[0], days[-1])
    mkt = data.market_closes
    if mkt is None or mkt.empty:
        raise DataError(f"benchmark_not_found: {benchmark}")
    bench_full = mkt[(mkt.index >= days[0]) & (mkt.index <= days[-1])].iloc[:, 0]
    bench = bench_full / bench_full.iloc[0]
    summary = stats.summarize(result.equity, bench, in_sample_end)
    warnings: list[str] = []
    if state["empty_days"]:
        n = len(state["empty_days"])
        shown = ", ".join(state["empty_days"][:5]) + ("..." if n > 5 else "")
        warnings.append(f"filter 空集: {n} 个调仓日无股票通过（{shown}）；结果可能无意义，请核对 filter 与数据声明")
    payload = {
        "factor": factor, "rebalance": rebalance, "top_n": top_n, "order": order,
        "pos_filter": pos_filter, "filter": filter_expr,
        "universe": {"type": "template", "size": len(covered)},
        "period": {"start": str(days[0].date()), "end": str(days[-1].date()),
                   "trading_days": int(len(days))},
        "benchmark": benchmark,
        "metrics": summary,
        "guardrails": result.guardrails,
        "latest_holdings": state["target"],
        "warnings": warnings,
    }
    return payload, result


def run_backtest(factor, rebalance: str = "monthly", top_n: int = 5, order: str = "desc",
                 universe: str = "b1", pos_filter: bool = False, filter_expr=None,
                 start: str | None = None, end: str | None = None,
                 in_sample_end: str | None = None, benchmark: str = "sh000905",
                 save: bool = False, experiment_id: str = "adhoc",
                 required_fields=None) -> dict:
    """T1 因子模板回测主入口（装载真实数据 → 模板核心 → 可选落盘）。"""
    # ---- 入参规范化 ----
    try:
        factor = json.loads(factor) if isinstance(factor, str) else factor
        if filter_expr is not None and isinstance(filter_expr, str):
            filter_expr = json.loads(filter_expr)
        if required_fields is not None and isinstance(required_fields, str):
            required_fields = json.loads(required_fields)
    except json.JSONDecodeError as e:
        raise ParamError(f"bad_json: {e}") from e
    if not isinstance(factor, dict) or "operator" in factor or "metric" not in factor:
        raise ParamError("factor 必须是叶子 {metric, args}")
    if rebalance not in REBALANCE:
        raise ParamError(f"bad_rebalance: {rebalance}")
    if order not in ORDERS:
        raise ParamError(f"bad_order: {order}")
    if top_n is None or top_n <= 0:
        raise ParamError("top_n 必须为正整数")
    if filter_expr is not None:
        try:
            validate(filter_expr)
        except DSLValidationError as e:
            raise ParamError(f"bad_filter: {e}") from e
    # ---- 股票池 ----
    if universe == "b1":
        symbols = labdata.b1_pool()
    else:
        symbols = [to_symbol(s) for s in universe.split(",") if s.strip()]
    if not symbols:
        raise ParamError("empty_symbols")
    # ---- 区间缺省 = 最近一年（截至最近数据日）----
    if not end:
        end = latest()
    if not end:
        raise DataError("no_data")
    if not start:
        start = (pd.Timestamp(end) - pd.DateOffset(years=1)).strftime("%Y-%m-%d")
    # ---- 装载 + 核心 ----
    closes, opens, volumes, covered = labdata.load_universe(symbols, start, end)
    market = labdata.load_market_closes(benchmark)
    # iter2 细粒度按需取数：factor ∪ filter ∪ required_fields 决定装载哪些面板/列
    metrics, notice_fields = factor_signal.collect_data_requirements(
        factor.get("metric", ""), filter_expr)
    if required_fields:
        if isinstance(required_fields, list):
            metrics |= set(required_fields)
    panels = labdata.load_financial_union(covered, start, end, metrics, notice_fields)
    data = MarketData(closes, opens, volumes=volumes, market_closes=market,
                      pe_ttm_panel=panels.get("pe_ttm_panel"),
                      fscore_panel=panels.get("fscore_panel"),
                      fscore_raw=panels.get("fscore_raw"),
                      factor_raw=panels.get("factor_raw"),
                      balance_raw=panels.get("balance_raw"),
                      financials=panels.get("financials"))
    payload, result = _run_template(data, covered, start, end, factor, rebalance,
                                    top_n, order, pos_filter, filter_expr,
                                    benchmark, in_sample_end)
    payload["universe"] = {"type": "b1" if universe == "b1" else "list", "size": len(covered)}
    if save:
        payload["saved"] = _save(payload, result, experiment_id)
    return payload


from ._util import DataError, ParamError  # noqa: E402  （置底避免循环导入）
