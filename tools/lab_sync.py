"""lab-sync — 回测结果 → 实验室生命周期同步 CLI。

用法：
  python -m tools lab-sync idea <idea_id> --data '<json>'
  python -m tools lab-sync signal <idea_id> --data '<json>'
  python -m tools lab-sync experiment <signal_id> --data '<json>'
  python -m tools lab-sync run <experiment_id> --data '<json>'
  python -m tools lab-sync evaluation <experiment_id> --data '<json>'
  python -m tools lab-sync conclusion <idea_id> <experiment_id> --data '<json>'
  python -m tools lab-sync backtest <idea_id> --data '<json>'

--data JSON 包含该动作需要的所有参数。backtest 为全链路一键同步。
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
LAB_ROOT = REPO_ROOT / "lab"


# ── 工具函数 ────────────────────────────────────────────────────────────────

def _ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+08:00")


def _ts_compact() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def _next_id(prefix: str, directory: Path, fmt: str = "%03d") -> str:
    """生成下一个可用 ID（数值最大 +1）。"""
    max_n = 0
    if directory.is_dir():
        for p in directory.iterdir():
            name = p.stem  # 去掉 .json
            if name.startswith(prefix):
                try:
                    n = int(name[len(prefix):])
                    if n > max_n:
                        max_n = n
                except ValueError:
                    pass
    return f"{prefix}{fmt % (max_n + 1)}"


def _git_commit() -> str:
    try:
        r = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=REPO_ROOT, capture_output=True, text=True, timeout=10,
        )
        return r.stdout.strip() or "local"
    except Exception:
        return "local"


def _data_version(end_date: str) -> str:
    return f"cn_stock_{end_date.replace('-', '')}"


def _config_hash(resolved: dict) -> str:
    import hashlib
    return hashlib.sha256(
        json.dumps(resolved, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()[:16]


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data.setdefault("updated_at", _ts())
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(data, ensure_ascii=False, indent=1, allow_nan=False),
        encoding="utf-8",
    )
    tmp.replace(path)


def _load_idea(idea_id: str) -> dict:
    p = LAB_ROOT / "ideas" / f"{idea_id}.json"
    if not p.exists():
        raise FileNotFoundError(f"Idea 文件不存在: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


# ── 子命令 ──────────────────────────────────────────────────────────────────

def cmd_idea(idea_id: str, data: dict) -> dict:
    """更新 Idea。允许合并的字段白名单：status/note/verdict/updated_at/title/description/
    validation_summary/linked_signals/linked_strategies。其余字段忽略（防误写）。"""
    idea = _load_idea(idea_id)
    allowed = {
        "status", "note", "verdict", "updated_at", "title", "description",
        "validation_summary", "linked_signals", "linked_strategies",
    }
    merged = []
    for key in allowed:
        if key in data:
            idea[key] = data[key]
            merged.append(key)
    _write_json(LAB_ROOT / "ideas" / f"{idea_id}.json", idea)
    return {
        "action": "idea_update",
        "idea_id": idea_id,
        "status": idea.get("status"),
        "merged_fields": merged,
    }


def cmd_signal(idea_id: str, data: dict) -> dict:
    """创建 Signal。"""
    from lifecycle import store

    sig_id = _next_id("signal_", LAB_ROOT / "signals", "%03d")
    sig = {
        "id": sig_id,
        "version": 1,
        "idea_id": idea_id,
        "name": data.get("name", f"proxy_{idea_id}"),
        "statement": data.get("statement", f"{idea_id} 验证"),
        "expression": data.get("expression", {"metric": "return", "args": {"window": 20}, "op": ">", "value": 0}),
        "frequency": data.get("frequency", "monthly"),
    }
    if data.get("description"):
        sig["description"] = data["description"]
    if data.get("parameters"):
        sig["parameters"] = data["parameters"]
    if data.get("required_fields"):
        sig["required_fields"] = data["required_fields"]
    if data.get("lookback_period"):
        sig["lookback_period"] = data["lookback_period"]

    # 走 lifecycle/store.py 的 schema 校验 + 版本化管理
    store.save_definition("signal", sig)

    # 反向索引：把新 signal 追加进 idea.linked_signals（保持单一事实来源为 signal.idea_id，
    # linked_signals 仅为看板展示维护；已存在则跳过）
    idea_path = LAB_ROOT / "ideas" / f"{idea_id}.json"
    if idea_path.exists():
        idea = _load_idea(idea_id)
        linked = idea.setdefault("linked_signals", [])
        if not any(isinstance(e, dict) and e.get("id") == sig_id for e in linked):
            linked.append({"id": sig_id, "name": sig.get("name"), "status": "active"})
            _write_json(idea_path, idea)

    return {"action": "signal_create", "signal_id": sig_id, "idea_id": idea_id, "version": 1}


def cmd_experiment(signal_id: str, data: dict) -> dict:
    """创建 Experiment。"""
    from lifecycle import store

    exp_id = _next_id("exp_", LAB_ROOT / "experiments", "%03d")
    period = {"start": data["start"], "end": data["end"]}
    if data.get("in_sample_end"):
        period["in_sample_end"] = data["in_sample_end"]

    exp = {
        "id": exp_id,
        "signal_id": signal_id,
        "signal_version": data.get("signal_version", 1),
        "purpose": data.get("purpose", "signal_validation"),
        "dataset_config_id": data.get("dataset", "ds_b1_v1"),
        "period": period,
        "evaluation_plan_id": data.get("evaluation_plan_id", "eval_default"),
        "status": data.get("status", "completed"),
    }
    if data.get("parameter_overrides"):
        exp["parameter_overrides"] = data["parameter_overrides"]

    store.save_exec("experiment", exp)
    return {"action": "experiment_create", "experiment_id": exp_id, "signal_id": signal_id}


def cmd_run(experiment_id: str, data: dict) -> dict:
    """创建 Run 记录（不可变）。"""
    from lifecycle import store

    run_id = f"run_{_ts_compact()}"
    resolved = {
        "factor": data.get("factor"),
        "rebalance": data.get("rebalance", "monthly"),
        "top_n": data.get("top_n", 10),
        "order": data.get("order", "desc"),
        "universe": data.get("universe", {"type": "b1"}),
        "period": {"start": data["start"], "end": data["end"],
                    "trading_days": data.get("trading_days", 0)},
        "benchmark": data.get("benchmark", "sh000905"),
    }
    end_date = data.get("end", "")
    run = {
        "id": run_id,
        "experiment_id": experiment_id,
        "started_at": _ts(),
        "finished_at": _ts(),
        "status": "success",
        "environment": {
            "engine": data.get("engine", "pandas-backtester"),
            "engine_version": data.get("engine_version", "0.1.0"),
            "code_commit": _git_commit(),
            "data_version": _data_version(end_date),
            "config_hash": _config_hash(resolved),
        },
        "resolved_config": resolved,
        "guardrails": {
            "as_of": data.get("guardrail_as_of", True),
            "t_plus_1_execution": data.get("guardrail_t1", True),
            "leak_check": data.get("guardrail_leak", True),
        },
    }
    store.save_exec("backtest_run", run)
    return {"action": "run_create", "run_id": run_id, "experiment_id": experiment_id}


def cmd_evaluation(experiment_id: str, data: dict) -> dict:
    """创建 Evaluation（不可变）。"""
    from lifecycle import store

    run_id = data.get("run_id", f"run_{_ts_compact()}")
    eval_id = f"eval_{_ts_compact()}"
    metrics = {}
    for k in ("annual_return", "excess_return", "sharpe", "max_drawdown",
              "benchmark_return", "calmar", "win_rate", "turnover",
              "t_stat", "p_value", "annual_benchmark_return"):
        if k in data and data[k] is not None:
            metrics[k] = float(data[k])

    eval_obj = {
        "id": eval_id,
        "run_id": run_id,
        "evaluation_plan_id": data.get("evaluation_plan_id", "eval_default"),
        "plan": {
            "metrics": ["annual_return", "excess_return", "sharpe", "max_drawdown"],
            "segments": data.get("segments", ["year"]),
        },
        "metrics": metrics,
    }

    store.save_exec("evaluation", eval_obj)
    return {"action": "evaluation_create", "evaluation_id": eval_id, "run_id": run_id,
            "experiment_id": experiment_id}


def cmd_conclusion(idea_id: str, experiment_id: str, data: dict) -> dict:
    """创建 Conclusion（不可变）。"""
    from lifecycle import store

    concl_id = _next_id("concl_", LAB_ROOT / "conclusions", "%03d")
    concl = {
        "id": concl_id,
        "experiment_id": experiment_id,
        "idea_id": idea_id,
        "verdict": data.get("verdict", "inconclusive"),
        "confidence": data.get("confidence", "medium"),
        "summary": data["summary"],
        "created_at": _ts(),
    }
    if data.get("backtest_path"):
        concl["backtest_path"] = data["backtest_path"]
    for arr_field in ("supporting_evidence", "limitations",
                      "applicable_conditions", "failure_conditions",
                      "next_experiments"):
        if data.get(arr_field):
            val = data[arr_field]
            if isinstance(val, str):
                val = [val]
            concl[arr_field] = val

    store.save_exec("conclusion", concl)
    return {"action": "conclusion_create", "conclusion_id": concl_id,
            "experiment_id": experiment_id, "idea_id": idea_id}


def cmd_backtest(idea_id: str, data: dict) -> dict:
    """全链路一键同步：Idea → Signal → Experiment → Run → Evaluation → Conclusion。"""
    results = {}

    # ⚠️ 兜底提醒（与 skill BACKTESTING.md 同款）：验证类回测应带 diagnostics，
    # 漏传则结论链路里没有 rank-IC，事后无法补算只能重跑
    has_ic = any(k in data for k in ("rank_ic", "diagnostics", "ic"))
    results["reminder"] = (
        None if has_ic
        else "本次同步数据缺 rank_ic/diagnostics——回测时漏传 --diagnostics 了吧？"
             "假设验证建议带诊断重跑（trading_backtest_factor --diagnostics），否则结论无 IC 证据"
    )

    # 1) Update Idea
    idea_data = {}
    if data.get("idea_status"):
        idea_data["status"] = data["idea_status"]
    if data.get("idea_note"):
        idea_data["note"] = data["idea_note"]
    if idea_data:
        results["idea"] = cmd_idea(idea_id, idea_data)

    # 2) Create Signal
    signal_data = {
        "name": data.get("signal_name", f"proxy_{idea_id}"),
        "statement": data.get("statement", f"{idea_id} 因子回测代理验证"),
        "expression": data.get("expression", {"metric": "return", "args": {"window": 20}, "op": ">", "value": 0}),
        "frequency": data.get("frequency", "monthly"),
    }
    if data.get("description"):
        signal_data["description"] = data["description"]
    if data.get("parameters"):
        signal_data["parameters"] = data["parameters"]
    sig_result = cmd_signal(idea_id, signal_data)
    results["signal"] = sig_result
    signal_id = sig_result["signal_id"]

    # 3) Create Experiment
    exp_data = {
        "signal_version": 1,
        "purpose": data.get("purpose", "signal_validation"),
        "dataset": data.get("dataset", "ds_b1_v1"),
        "start": data["start"],
        "end": data["end"],
        "parameter_overrides": {
            "factor": data.get("factor"),
            "rebalance": data.get("rebalance", "monthly"),
            "top_n": data.get("top_n", 10),
            "universe": data.get("universe", "b1"),
            "benchmark": data.get("benchmark", "sh000905"),
        },
    }
    if data.get("in_sample_end"):
        exp_data["in_sample_end"] = data["in_sample_end"]
    exp_result = cmd_experiment(signal_id, exp_data)
    results["experiment"] = exp_result
    experiment_id = exp_result["experiment_id"]

    # 4) Create Run
    run_data = {
        "factor": data.get("factor"),
        "rebalance": data.get("rebalance", "monthly"),
        "top_n": data.get("top_n", 10),
        "order": data.get("order", "desc"),
        "universe": {"type": data.get("universe", "b1")},
        "start": data["start"],
        "end": data["end"],
        "trading_days": data.get("trading_days", 0),
        "benchmark": data.get("benchmark", "sh000905"),
    }
    if data.get("in_sample_end"):
        run_data["in_sample_end"] = data["in_sample_end"]
    if data.get("diagnostics"):
        # iter2：诊断证据透传（rank_ic/factor_corr/...），结论弹窗的"因子诊断"卡读这里
        run_data["diagnostics"] = data["diagnostics"]
    run_result = cmd_run(experiment_id, run_data)
    results["run"] = run_result
    run_id = run_result["run_id"]

    # 5) Create Evaluation
    eval_data = {
        "run_id": run_id,
        "annual_return": data.get("annual_return"),
        "excess_return": data.get("excess"),
        "sharpe": data.get("sharpe"),
        "max_drawdown": data.get("max_drawdown"),
        "benchmark_return": data.get("benchmark_return"),
    }
    eval_result = cmd_evaluation(experiment_id, eval_data)
    results["evaluation"] = eval_result

    # 6) Create Conclusion
    concl_data = {
        "verdict": data.get("verdict", "inconclusive"),
        "confidence": data.get("confidence", "medium"),
        "summary": data.get("summary", f"{idea_id} 回测完成"),
        "backtest_path": f"lab/runs/{experiment_id}/{run_id}.json",
    }
    for arr_field in ("supporting_evidence", "limitations",
                      "applicable_conditions", "failure_conditions",
                      "next_experiments"):
        if data.get(arr_field):
            concl_data[arr_field] = data[arr_field]
    concl_result = cmd_conclusion(idea_id, experiment_id, concl_data)
    results["conclusion"] = concl_result

    out = {
        "action": "backtest_sync",
        "idea_id": idea_id,
        "signal_id": signal_id,
        "experiment_id": experiment_id,
        "run_id": run_id,
        "conclusion_id": concl_result["conclusion_id"],
        "results": results,
    }
    if results.get("reminder"):
        out["reminder"] = results["reminder"]   # 顶层醒目：缺诊断证据
    return out


# ── 主入口 ──────────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m tools lab-sync")
    sub = p.add_subparsers(dest="action", required=True)

    # idea
    sp = sub.add_parser("idea", help="更新 Idea 状态/备注")
    sp.add_argument("idea_id")
    sp.add_argument("--data", required=True, help='JSON: {"status":"testing","note":"..."}')

    # signal
    sp = sub.add_parser("signal", help="创建 Signal")
    sp.add_argument("idea_id")
    sp.add_argument("--data", required=True, help='JSON: {"name":"...","statement":"...","expression":...}')

    # experiment
    sp = sub.add_parser("experiment", help="创建 Experiment")
    sp.add_argument("signal_id")
    sp.add_argument("--data", required=True, help='JSON: {"start":"...","end":"...","purpose":"..."}')

    # run
    sp = sub.add_parser("run", help="创建 Run 记录")
    sp.add_argument("experiment_id")
    sp.add_argument("--data", required=True, help='JSON: {"factor":...,"start":"...","end":"..."}')

    # evaluation
    sp = sub.add_parser("evaluation", help="创建 Evaluation")
    sp.add_argument("experiment_id")
    sp.add_argument("--data", required=True, help='JSON: {"annual_return":...,"sharpe":...}')

    # conclusion
    sp = sub.add_parser("conclusion", help="创建 Conclusion")
    sp.add_argument("idea_id")
    sp.add_argument("experiment_id")
    sp.add_argument("--data", required=True, help='JSON: {"verdict":"...","summary":"..."}')

    # backtest（全链路）
    sp = sub.add_parser("backtest", help="全链路一键同步：Idea→Signal→Experiment→Run→Evaluation→Conclusion")
    sp.add_argument("idea_id")
    sp.add_argument("--data", required=True, help="JSON: 含所有回测参数 + 结论参数")

    return p


def dispatch_cmd(args) -> dict:
    """根据 argparse 解析结果执行命令，返回结果 dict（不打印）。"""
    data = json.loads(args.data)

    if args.action == "idea":
        return cmd_idea(args.idea_id, data)
    elif args.action == "signal":
        return cmd_signal(args.idea_id, data)
    elif args.action == "experiment":
        return cmd_experiment(args.signal_id, data)
    elif args.action == "run":
        return cmd_run(args.experiment_id, data)
    elif args.action == "evaluation":
        return cmd_evaluation(args.experiment_id, data)
    elif args.action == "conclusion":
        return cmd_conclusion(args.idea_id, args.experiment_id, data)
    elif args.action == "backtest":
        return cmd_backtest(args.idea_id, data)
    else:
        raise ValueError(f"未知 action: {args.action}")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = dispatch_cmd(args)
        print(json.dumps(result, ensure_ascii=False, indent=1))
        return 0
    except Exception as e:
        print(json.dumps({"error": str(e), "action": args.action}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    sys.exit(main())