"""T1 个股横截面因子模板回测（spec docs/backtest-tools/spec.md）。

排序与筛选分离：factor={metric,args} 供排序；filter（可选 DSL 布尔）先筛后排。
频率=策略包装器：engine 保持逐日两阶段，调仓日换目标、其余日持仓不变。
save=true 时正式落盘 lab/runs + lab/evaluations（经 lifecycle/store.py，不可变）。
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import time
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

REBALANCE = ("daily", "weekly", "monthly", "quarterly")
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
        elif rebalance == "monthly":
            k = (d.year, d.month)
        else:  # quarterly：取每季度最后一个交易日
            k = (d.year, (d.month - 1) // 3 + 1)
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
    resolved = {}
    if "event" in payload:          # 事件驱动模式：记录 event 配置，无 factor 组
        resolved["event"] = payload["event"]
    else:
        resolved.update({"factor": payload["factor"], "rebalance": payload["rebalance"],
                         "top_n": payload["top_n"], "order": payload["order"],
                         "pos_filter": payload["pos_filter"], "filter": payload["filter"]})
    resolved.update({"universe": payload["universe"], "period": payload["period"],
                     "benchmark": payload["benchmark"]})
    for k in ("required_fields", "quantiles", "in_sample_end",
              "industry_mode", "ic_horizons"):
        if payload.get(k) is not None:
            resolved[k] = payload[k]
    # diagnostics 是布尔开关参数（resolved 记录布尔；dict 输出在 run 根）
    resolved["diagnostics"] = bool(payload.get("_diagnostics_flag", False))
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
    # iter2 输出丰富化：扩展字段（全可选）写入 run JSON 根（schema 已放行）
    for k in ("holdings_history", "monthly_returns", "quantile_groups", "turnover",
              "timings", "warnings", "trigger_log", "required_fields"):
        if payload.get(k) is not None:
            run[k] = payload[k]
    # diagnostics 键冲突（布尔参数 vs object 输出）：仅当输出为 dict 时写入根
    if isinstance(payload.get("diagnostics"), dict):
        run["diagnostics"] = payload["diagnostics"]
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


FEES_TOTAL = 0.00031 + 0.00031 + 0.0005   # 买卖佣金 + 印花税（与引擎 DEFAULT_EXECUTION 对齐）


def _one_way_turnover(prev: list[str], cur: list[str]) -> float:
    """单边换手率：最大单侧变化数 / max(两份清单长度)。空仓→空仓记 0。"""
    if not prev and not cur:
        return 0.0
    n = max(len(prev), len(cur))
    if n == 0:
        return 0.0
    p, c = set(prev), set(cur)
    return max(len(p - c), len(c - p)) / n


def _monthly_returns(equity: pd.Series, bench: pd.Series | None) -> dict | None:
    """月末净值 → 月收益序列 {dates, portfolio, benchmark}。基准缺失只给 portfolio。"""
    def _to_monthly(eq: pd.Series):
        if eq is None or eq.empty:
            return None
        m = eq.resample("ME").last()
        return m.pct_change().dropna() if len(m) >= 2 else None
    p = _to_monthly(equity)
    if p is None:
        return None
    b = _to_monthly(bench) if bench is not None else None
    idx = p.index if b is None else p.index.intersection(b.index)
    out: dict = {"dates": [d.strftime("%Y-%m") for d in idx],
                 "portfolio": [round(float(v), 6) for v in p.loc[idx]]}
    if b is not None:
        out["benchmark"] = [round(float(v), 6) for v in b.loc[idx]]
    return out


def _run_template(data: MarketData, covered: list[str], start: str, end: str,
                  factor: dict, rebalance: str, top_n: int, order: str,
                  pos_filter: bool, filter_expr: dict | None,
                  benchmark: str, in_sample_end: str | None,
                  quantiles: int | None = None,
                  diagnostics: bool = False,
                  industry_mode: str = "none",
                  ic_horizons=None,
                  industry_map: dict | None = None):
    """模板核心（数据已装载，可测试注入）。返回 (payload, engine_result)。

    iter2 扩展（全可选，向后兼容）：
      holdings_history / turnover / monthly_returns / timings / warnings /
      quantile_groups / diagnostics（rank-IC + 因子相关 + 行业中性化）
    """
    import time as _t

    idx = data.closes.index
    days = idx[(idx >= pd.Timestamp(start)) & (idx <= pd.Timestamp(end))]
    if len(days) < 3:
        raise DataError(f"period_no_data: {start}~{end} 仅 {len(days)} 个交易日")
    reb_days = _rebalance_days(days, rebalance)
    state = {"target": [], "empty_days": [], "history": [], "prev": []}
    factor_s = 0.0

    def strategy(view, day):
        nonlocal factor_s
        if day in reb_days:
            t0 = _t.perf_counter()
            cur = _pick(view, factor, covered, top_n, order, pos_filter, filter_expr)
            factor_s += _t.perf_counter() - t0
            state["target"] = cur
            if filter_expr is not None and not cur:
                state["empty_days"].append(str(day.date()))
            turnover = _one_way_turnover(state["prev"], cur)
            n = max(len(state["prev"]), len(cur))
            state["history"].append({
                "date": str(day.date()),
                "symbols": [{"symbol": s, "weight": round(1.0 / n, 6)} for s in cur] if n else [],
                "turnover": round(turnover, 6),
                # 成本估算：单边换手率 × 全仓费率（与引擎费用模型同口径，TradeRecord 无数量，标注估算）
                "cost_est": round(turnover * FEES_TOTAL, 8),
            })
            state["prev"] = cur
        return state["target"]

    t0 = _t.perf_counter()
    engine = BacktestEngine(data)
    result = engine.run(strategy, days[0], days[-1])
    backtest_s = _t.perf_counter() - t0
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
    # 换手/成本汇总（年化 = 每次调仓均值 × 年调仓次数）
    tos = [h["turnover"] for h in state["history"]]
    annual_turnover = None
    if tos and len(days):
        years = max(len(days) / 252.0, 1e-9)
        annual_turnover = round(sum(tos) / len(tos) * (len(tos) / years), 4)
    quantile_groups = None
    if quantiles is not None and quantiles > 1:
        tq = _t.perf_counter()
        quantile_groups, q_warn = _quantile_groups(data, covered, days, reb_days, factor,
                                                   quantiles, bench)
        warnings.extend(q_warn)
        warnings.append(f"quantile_groups: {quantiles} 组引擎跑耗时 {round(_t.perf_counter() - tq, 1)}s")
    payload = {
        "factor": factor, "rebalance": rebalance, "top_n": top_n, "order": order,
        "pos_filter": pos_filter, "filter": filter_expr,
        "universe": {"type": "template", "size": len(covered)},
        "period": {"start": str(days[0].date()), "end": str(days[-1].date()),
                   "trading_days": int(len(days))},
        "benchmark": benchmark,
        "in_sample_end": in_sample_end,
        "quantiles": quantiles,
        "industry_mode": industry_mode,
        "ic_horizons": list(ic_horizons) if ic_horizons else None,
        "metrics": summary,
        "guardrails": result.guardrails,
        "latest_holdings": state["target"],
        "warnings": warnings,
        "holdings_history": state["history"],
        "monthly_returns": _monthly_returns(result.equity, bench),
        "turnover": {"annual_turnover": annual_turnover,
                     "avg_cost_drag": round(sum(h["cost_est"] for h in state["history"]) / len(state["history"]), 8) if state["history"] else None},
        "timings": {"load_s": None, "factor_s": round(factor_s, 3), "backtest_s": round(backtest_s, 3)},
    }
    if quantile_groups is not None:
        payload["quantile_groups"] = quantile_groups
    payload["_diagnostics_flag"] = diagnostics
    if diagnostics:
        from tools.diagnostics import run_diagnostics
        tdiag = _t.perf_counter()
        payload["diagnostics"] = run_diagnostics(
            data, covered, days, reb_days, factor,
            industry_map=industry_map or {}, industry_mode=industry_mode,
            ic_horizons=list(ic_horizons) if ic_horizons else [1, 5, 20])
        warnings.append(f"diagnostics 耗时 {round(_t.perf_counter() - tdiag, 1)}s")
    req_metrics, _ = factor_signal.collect_data_requirements(
        factor.get("metric", ""), filter_expr)
    payload["required_fields"] = sorted(req_metrics) if req_metrics else None
    return payload, result


def _run_event_template(data: MarketData, covered: list[str], start: str, end: str,
                        event: dict, benchmark: str,
                        in_sample_end: str | None = None) -> tuple[dict, object]:
    """事件驱动模板核心（数据已装载，可测试注入）。返回 (payload, engine_result)。

    run JSON 复用现有顶层字段，新增 ``event``（配置回显）+ ``trigger_log``（触发审计）。
    holdings_history 仅记录目标变化的触发日（稀疏）；换手口径 = 单边变化率（与日历模式一致）。
    """
    import time as _t
    from backtest.event_strategy import EventStrategy

    idx = data.closes.index
    days = idx[(idx >= pd.Timestamp(start)) & (idx <= pd.Timestamp(end))]
    if len(days) < 3:
        raise DataError(f"period_no_data: {start}~{end} 仅 {len(days)} 个交易日")
    ev = EventStrategy(event, covered)
    state: dict = {"prev": [], "history": [], "trigger_days": 0}
    factor_s = 0.0

    def strategy(view, day):
        nonlocal factor_s
        t0 = _t.perf_counter()
        cur = ev(view, day)
        factor_s += _t.perf_counter() - t0
        if list(cur) != state["prev"]:
            turnover = _one_way_turnover(state["prev"], list(cur))
            n = max(len(state["prev"]), len(cur))
            state["history"].append({
                "date": str(pd.Timestamp(day).date()),
                "symbols": [{"symbol": s, "weight": round(1.0 / n, 6)} for s in cur] if n else [],
                "turnover": round(turnover, 6),
                "cost_est": round(turnover * FEES_TOTAL, 8),
            })
            state["trigger_days"] += 1
            state["prev"] = list(cur)
        return cur

    t0 = _t.perf_counter()
    engine = BacktestEngine(data)
    result = engine.run(strategy, days[0], days[-1])
    backtest_s = _t.perf_counter() - t0
    mkt = data.market_closes
    if mkt is None or mkt.empty:
        raise DataError(f"benchmark_not_found: {benchmark}")
    bench_full = mkt[(mkt.index >= days[0]) & (mkt.index <= days[-1])].iloc[:, 0]
    bench = bench_full / bench_full.iloc[0]
    summary = stats.summarize(result.equity, bench, in_sample_end)
    warnings_ev: list[str] = []
    if ev.empty_pool_days:
        n_empty = len(ev.empty_pool_days)
        shown = ", ".join(ev.empty_pool_days[:5]) + ("..." if n_empty > 5 else "")
        warnings_ev.append(f"universe 空池: {n_empty} 个交易日无股票通过（{shown}）；"
                           f"请核对 universe 表达式与数据覆盖")
    tos = [h["turnover"] for h in state["history"]]
    annual_turnover = None
    if tos and len(days):
        years = max(len(days) / 252.0, 1e-9)
        annual_turnover = round(sum(tos) / len(tos) * (len(tos) / years), 4)
    payload = {
        "event": event,
        "universe": {"type": "template", "size": len(covered)},
        "period": {"start": str(days[0].date()), "end": str(days[-1].date()),
                   "trading_days": int(len(days))},
        "benchmark": benchmark,
        "in_sample_end": in_sample_end,
        "metrics": summary,
        "guardrails": result.guardrails,
        "latest_holdings": list(ev.target),
        "warnings": warnings_ev,
        "holdings_history": state["history"],
        "monthly_returns": _monthly_returns(result.equity, bench),
        "turnover": {"annual_turnover": annual_turnover,
                     "avg_cost_drag": (round(sum(h["cost_est"] for h in state["history"]) / len(state["history"]), 8)
                                       if state["history"] else None)},
        "timings": {"load_s": None, "factor_s": round(factor_s, 3),
                    "backtest_s": round(backtest_s, 3)},
        "trigger_log": ev.trigger_log,
    }
    req_metrics, _ = factor_signal.collect_event_data_requirements(
        event.get("universe"), event.get("entry"), event.get("exit"))
    weakest = event.get("weakest")
    if isinstance(weakest, dict) and isinstance(weakest.get("metric"), str):
        req_metrics.add(weakest["metric"])
    payload["required_fields"] = sorted(req_metrics) if req_metrics else None
    return payload, result


def run_event_backtest(event, universe: str = "b1", start: str | None = None,
                       end: str | None = None, in_sample_end: str | None = None,
                       benchmark: str = "sh000905", save: bool = False,
                       experiment_id: str = "adhoc") -> dict:
    """事件/阈值驱动回测主入口（spec docs/001-event-driven-rebalance/spec.md）。

    与 run_backtest 并行走线：event = {universe, entry, exit, max_positions,
    overflow, weakest, cooldown_days}；产物字段兼容现有 run JSON。
    """
    from backtest.event_strategy import EventStrategy, EventStrategyError

    try:
        event = json.loads(event) if isinstance(event, str) else event
    except json.JSONDecodeError as e:
        raise ParamError(f"bad_json: {e}") from e
    if not isinstance(event, dict):
        raise ParamError("event 必须是对象 {universe,entry,exit,max_positions,overflow,weakest,cooldown_days}")
    try:
        EventStrategy(event, [])   # 配置校验（表达式/参数合法性），symbols 空即可
    except EventStrategyError as e:
        raise ParamError(f"bad_event: {e}") from e

    if universe == "b1":
        symbols = labdata.b1_pool()
    else:
        symbols = [to_symbol(s) for s in universe.split(",") if s.strip()]
    if not symbols:
        raise ParamError("empty_symbols")
    if not end:
        end = latest()
    if not end:
        raise DataError("no_data")
    if not start:
        start = (pd.Timestamp(end) - pd.DateOffset(years=1)).strftime("%Y-%m-%d")
    # ---- 装载 + 核心 ----
    t_load = time.perf_counter()
    closes, opens, volumes, amounts, covered = labdata.load_universe(symbols, start, end)
    market = labdata.load_market_closes(benchmark)
    metrics, notice_fields = factor_signal.collect_event_data_requirements(
        event.get("universe"), event.get("entry"), event.get("exit"))
    weakest = event.get("weakest")
    if isinstance(weakest, dict) and isinstance(weakest.get("metric"), str):
        metrics.add(weakest["metric"])
    panels = labdata.load_financial_union(covered, start, end, metrics, notice_fields)
    data = MarketData(closes, opens, volumes=volumes, amounts=amounts, market_closes=market,
                      pe_ttm_panel=panels.get("pe_ttm_panel"),
                      fscore_panel=panels.get("fscore_panel"),
                      fscore_raw=panels.get("fscore_raw"),
                      factor_raw=panels.get("factor_raw"),
                      balance_raw=panels.get("balance_raw"),
                      financials=panels.get("financials"))
    load_s = time.perf_counter() - t_load
    payload, result = _run_event_template(data, covered, start, end, event,
                                          benchmark, in_sample_end)
    payload["timings"]["load_s"] = round(load_s, 3)
    payload["universe"] = {"type": "b1" if universe == "b1" else "list",
                           "size": len(covered)}
    payload["required_fields"] = sorted(metrics) if metrics else None
    if save:
        payload["saved"] = _save(payload, result, experiment_id)
    return payload


def _quantile_groups(data: MarketData, covered: list[str], days, reb_days: set,
                     factor: dict, n: int, bench: pd.Series) -> tuple[dict, list[str]]:
    """因子分位组回测：每个调仓日按因子值分 n 组（等权持有组内全部），每组独立跑引擎。

    耗时：n 次引擎调用（约等于 n 倍单次回测；market_cap 类因子单次 ~300s，勿轻用）。
    返回 ({n, groups, qN_minus_q1}, warnings)。
    """
    import time as _t
    from backtest.engine import BacktestEngine

    warnings: list[str] = []
    results: dict[int, pd.Series] = {}
    counts: dict[int, list[int]] = {q: [] for q in range(1, n + 1)}
    engine_proto = BacktestEngine(data)

    for q in range(1, n + 1):
        state = {"target": [], "cnt": []}

        def strategy(view, day):
            if day in reb_days:
                # 单次全池 rank（与主回测同一 factor_signal 实现），按分位切片
                ranked = factor_signal.rank(view, factor, covered, len(covered), "desc")
                ordered = [s for s, _ in ranked]
                lo = (q - 1) * len(ordered) // n
                hi = q * len(ordered) // n
                members = ordered[lo:hi] or (ordered[-1:] if q == n else [])
                state["target"], state["cnt"] = members, len(members)
            return state["target"]

        res = engine_proto.run(strategy, days[0], days[-1])
        results[q] = res.equity
    # 组表现
    def _ann(eq: pd.Series) -> float | None:
        if eq is None or len(eq) < 2 or eq.iloc[0] == 0:
            return None
        years = len(eq) / 252.0
        return float((eq.iloc[-1] / eq.iloc[0]) ** (1 / years) - 1)
    b_ann = _ann(bench)
    groups = []
    for q in range(1, n + 1):
        eq = results[q]
        avg = _ann(eq)
        groups.append({"q": q, "avg_ret": avg,
                       "excess": (avg - b_ann) if (avg is not None and b_ann is not None) else None,
                       "n_stocks": int(len(covered) / n)})
    spread = {}
    if n >= 2 and len(results[1]) and len(results[n]):
        # 组间收益差（最高组 - 最低组，全期累计差）+ 月度超额 t（样本不足时 t=null）
        try:
            spread_value = round((results[n].iloc[-1] / results[n].iloc[0])
                                 / (results[1].iloc[-1] / results[1].iloc[0]) - 1, 4)
        except Exception:
            spread_value = None
        from tools.stats import monthly_excess_t
        met = monthly_excess_t(results[n], results[1])
        spread = {"value": spread_value, "t": (met.get("t") if met else None)}
    return {"n": n, "groups": groups, f"q{n}_minus_q1": spread}, warnings


def run_backtest(factor, rebalance: str = "monthly", top_n: int = 5, order: str = "desc",
                 universe: str = "b1", pos_filter: bool = False, filter_expr=None,
                 start: str | None = None, end: str | None = None,
                 in_sample_end: str | None = None, benchmark: str = "sh000905",
                 save: bool = False, experiment_id: str = "adhoc",
                 required_fields=None, quantiles: int | None = None,
                 diagnostics: bool = False, industry_mode: str = "none",
                 ic_horizons=None) -> dict:
    """T1 因子模板回测主入口（装载真实数据 → 模板核心 → 可选落盘）。

    quantiles: N≥2 时额外跑因子分位组回测（N 次引擎调用，耗时 ≈ N×单次回测；
    返回 payload.quantile_groups）。缺省 None 不跑。
    diagnostics: True 时计算 rank-IC/因子相关/行业中性化（payload.diagnostics）。
    industry_mode: none|industry_rank|industry_neutral（行业中性化形态）。
    ic_horizons: rank-IC 前瞻期列表（缺省 [1,5,20]）。
    """
    # ---- 入参规范化 ----
    try:
        factor = json.loads(factor) if isinstance(factor, str) else factor
        if filter_expr is not None and isinstance(filter_expr, str):
            filter_expr = json.loads(filter_expr)
        if required_fields is not None and isinstance(required_fields, str):
            required_fields = json.loads(required_fields)
        if ic_horizons is not None and isinstance(ic_horizons, str):
            ic_horizons = json.loads(ic_horizons)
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
    if industry_mode not in ("none", "industry_rank", "industry_neutral"):
        raise ParamError(f"bad_industry_mode: {industry_mode}（允许 none/industry_rank/industry_neutral）")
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
    t_load = time.perf_counter()
    closes, opens, volumes, amounts, covered = labdata.load_universe(symbols, start, end)
    market = labdata.load_market_closes(benchmark)
    # iter2 细粒度按需取数：factor ∪ filter ∪ required_fields 决定装载哪些面板/列
    metrics, notice_fields = factor_signal.collect_data_requirements(
        factor.get("metric", ""), filter_expr)
    if required_fields:
        if isinstance(required_fields, list):
            metrics |= set(required_fields)
    if diagnostics:
        # 诊断的参考因子（factor_corr 对照系）也要并入装载（spec §10 规则 3）
        from tools.diagnostics import REF_FACTORS
        for rf in REF_FACTORS:
            rf_metrics, _ = factor_signal.collect_data_requirements(
                rf.get("metric", ""), None)
            metrics |= rf_metrics
    panels = labdata.load_financial_union(covered, start, end, metrics, notice_fields)
    data = MarketData(closes, opens, volumes=volumes, amounts=amounts, market_closes=market,
                      pe_ttm_panel=panels.get("pe_ttm_panel"),
                      fscore_panel=panels.get("fscore_panel"),
                      fscore_raw=panels.get("fscore_raw"),
                      factor_raw=panels.get("factor_raw"),
                      balance_raw=panels.get("balance_raw"),
                      financials=panels.get("financials"))
    load_s = time.perf_counter() - t_load
    industry_map = labdata.industry_mapping(covered) if (diagnostics and industry_mode in ("industry_rank", "industry_neutral")) else None
    payload, result = _run_template(data, covered, start, end, factor, rebalance,
                                    top_n, order, pos_filter, filter_expr,
                                    benchmark, in_sample_end, quantiles=quantiles,
                                    diagnostics=diagnostics, industry_mode=industry_mode,
                                    ic_horizons=ic_horizons, industry_map=industry_map)
    payload["timings"]["load_s"] = round(load_s, 3)
    payload["universe"] = {"type": "b1" if universe == "b1" else "list", "size": len(covered)}
    if save:
        payload["saved"] = _save(payload, result, experiment_id)
    return payload


from ._util import DataError, ParamError  # noqa: E402  （置底避免循环导入）
