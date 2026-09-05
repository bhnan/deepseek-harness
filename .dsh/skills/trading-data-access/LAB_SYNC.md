# 实验室生命周期同步（Lab Sync）

将因子回测结果同步到 `lab/` 目录中的 Idea → Signal → Experiment → Run → Evaluation → Conclusion 全链路。

## 入口

```bash
# DSH 原生工具（通过 .dsh/plugins/trading-tools 注册）
trading_lab_sync backtest <idea_id> --data '<json>'
```

或通过 CLI：

```bash
./.venv/bin/python -m tools lab-sync backtest <idea_id> --data '<json>'
```

## 一键全链路：backtest

这一个子命令完成全部 6 步：Idea 更新 → Signal 创建 → Experiment 创建 → Run 创建 → Evaluation 创建 → Conclusion 创建。

```bash
trading_lab_sync backtest idea_025 --data '{
  "factor":{"metric":"return","args":{"window":5}},
  "start":"2020-01-02","end":"2026-08-28","trading_days":1614,
  "annual_return":0.3254,"sharpe":1.071,"excess":0.2621,
  "max_drawdown":0.3389,"benchmark_return":0.0633,
  "total_return":3.5488,"benchmark_total":0.4808,
  "monthly_excess_t":2.1996,
  "signal_name":"fscore_reversal_combo",
  "statement":"FSCORE≥6筛选+短期反转联合策略：周频调仓，B1池Top10",
  "expression":{"metric":"return","args":{"window":5},"op":"<","value":0},
  "verdict":"validated","confidence":"high",
  "summary":"年化32.54%，Sharpe 1.071，t=3.38极显著。原始假设validated。",
  "idea_status":"validated",
  "idea_note":"回测完成：FSCORE≥6+反转年化32.54%（t=3.38），原始假设validated",
  "supporting_evidence":["年化32.54%","Sharpe 1.071","t=3.38"],
  "limitations":["周频调仓换手较高"],
  "applicable_conditions":["B1池有效"],
  "failure_conditions":["极端市场可能失效"],
  "next_experiments":["加入PE_TTM三因子"]
}'
```

### backtest data 字段详解

| 字段 | 必填 | 说明 |
|:---|---:|:---|
| `factor` | ✅ | 因子定义 `{"metric":"return","args":{"window":5}}` |
| `start`, `end`, `trading_days` | ✅ | 回测期段 |
| `annual_return`, `sharpe`, `excess`, `max_drawdown`, `benchmark_return` | ✅ | 核心评价指标 |
| `signal_name`, `statement`, `expression` | ✅ | Signal 定义 |
| `verdict`, `confidence`, `summary` | ✅ | 结论（verdict 可选值: `validated` / `partially_validated` / `rejected` / `inconclusive`） |
| `idea_status`, `idea_note` | | Idea 更新（如 `"validated"` / `"testing"`） |
| `total_return`, `benchmark_total`, `monthly_excess_t` | | 额外指标（记录到 run）|
| `diagnostics` | 强烈建议 | ⚠️ **回测的 `diagnostics` 原样透传**（rank_ic/factor_corr/...）。缺了它结论就没有 IC 证据、看板"因子诊断"卡空白——回测时忘带 `--diagnostics` 的话这里也无从补救，只能重跑 |
| `supporting_evidence` | | JSON 字符串数组：支撑证据列表 |
| `limitations` | | JSON 字符串数组：局限性 |
| `applicable_conditions` | | JSON 字符串数组：适用条件 |
| `failure_conditions` | | JSON 字符串数组：失败条件 |
| `next_experiments` | | JSON 字符串数组：下一步实验建议 |

结论 verdict 判读：

| verdict | 含义 |
|:---|---:|
| `validated` | 超额显著为正，假设被证实 |
| `partially_validated` | 某个维度验证通过但不完全等价于原始假设 |
| `rejected` | 超额为负或不显著，假设被拒绝 |
| `inconclusive` | 数据不足或结果模糊 |

## 单步更新

```bash
# 更新 Idea 状态
trading_lab_sync idea <idea_id> --data '{"status":"testing","note":"..."}'

# 创建 Signal（基于已存在的 Idea）
trading_lab_sync signal <idea_id> --data '{"name":"...","statement":"...","expression":{...}}'

# 创建 Experiment（基于已存在的 Signal）
trading_lab_sync experiment <signal_id> --data '{"start":"...","end":"...","purpose":"..."}'

# 创建 Run（基于已存在的 Experiment）
trading_lab_sync run <experiment_id> --data '{"factor":...,"start":"...","end":"..."}'

# 创建 Evaluation（基于已存在的 Run）
trading_lab_sync evaluation <experiment_id> --data '{"annual_return":...,"sharpe":...}'

# 创建 Conclusion（基于已存在的 Experiment）
trading_lab_sync conclusion <idea_id> <experiment_id> --data '{"verdict":"...","summary":"..."}'
```

## 输出

```json
{
  "action": "backtest_sync",
  "idea_id": "idea_025",
  "signal_id": "signal_009",
  "experiment_id": "exp_009",
  "run_id": "run_20260830_080509",
  "conclusion_id": "concl_016",
  "results": {
    "idea": { "action": "idea_update", "status": "validated" },
    "signal": { "action": "signal_create", "signal_id": "signal_009" },
    "experiment": { "action": "experiment_create", "experiment_id": "exp_009" },
    ...
  }
}
```