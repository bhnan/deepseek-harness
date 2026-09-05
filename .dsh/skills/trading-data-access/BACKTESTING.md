# 因子回测（Backtesting）

T1 模板：对 B1 池（或自定义池）做横截面因子排序，持 top N 股票，回测引擎含 t+1 成交 + 涨跌停/停牌/护栏。

> ⚠️ **假设验证必带 `--diagnostics`（最容易忘的一步）**
> 给用户做假设验证 / 因子有效性判断时，回测命令**必须加 `--diagnostics`**（建议再带 `--ic-horizons '[5,20]'`、`--industry-neutral industry_rank`）。
> 不加就没有 rank-IC / 因子相关 / 行业中性化——**run JSON 里不会补算**，忘了一次就要整段重跑（全池回测很耗时）。
> 判断标准：这次回测的结论要不要写进 lab（lab-sync）？要 → 必带。

## 基本用法

```bash
# 动量：20 日收益排序，买强者（desc），月频，基准中证500
tools backtest-factor --factor '{"metric":"return","args":{"window":20}}' \
    --rebalance monthly --top-n 5 --order desc

# 反转：同 metric + --order asc（买弱者）
tools backtest-factor --factor '{"metric":"return","args":{"window":5}}' \
    --rebalance weekly --top-n 10 --order asc

# ⭐ 假设验证标准姿势（带诊断，结论可写进 lab）
tools backtest-factor --factor '{"metric":"return","args":{"window":5}}' \
    --order asc --top-n 10 --diagnostics --ic-horizons '[5,20]' \
    --industry-neutral industry_rank --save --experiment-id idea_xxx
```

## 全部参数

| 参数 | 缺省 | 说明 |
|:---|---:|:---|
| `--factor '<json>'` | 必填 | 因子定义 `{"metric":"...","args":{...}}` |
| `--order` | `desc` | `desc`=动量/高估值优先, `asc`=反转/低估值优先 |
| `--top-n` | `5` | 持股数 |
| `--rebalance` | `monthly` | `daily` / `weekly` / `monthly` |
| `--universe` | `b1` | `b1` 或逗号分隔代码列表 |
| `--filter '<json>'` | null | 前置筛选 DSL；iter2 起支持单叶或组合：`{operator:AND/OR/NOT, conditions:[叶子\|组合]}` |
| `--pos-filter` | false | 仅持因子值 > 0 的股票 |
| `--required-fields '<json>'` | 自动推导 | 显式数据需求声明（缺省按 factor∪filter 推导，一般不用传） |
| `--quantiles '<n>'` | 不跑 | 因子分位组回测组数 N≥2（耗时 ≈ N×单次回测，慎用） |
| `--diagnostics` | false | **假设验证必带**：rank-IC / 因子相关 / 行业中性化 |
| `--industry-neutral` | `none` | `industry_rank`（组内百分位）/ `industry_neutral`（组内去均值） |
| `--ic-horizons '<json>'` | `[1,5,20]` | rank-IC 前瞻期 |
| `--benchmark` | `sh000905` | 基准指数 |
| `--start` / `--end` | 数据首尾 | 回测区间 |
| `--in-sample-end` | null | 样本内/外分段点 |
| `--save` | false | `true`=正式落盘 `lab/runs/`（不可变） |
| `--experiment-id` | `adhoc` | 落盘目录名 |

## 可用 Metric

| metric | args | 含义 |
|:---|---:|:---|
| `return` | `{"window":5}` | N 日收益率 |
| `volatility` | `{"window":20}` | N 日波动率 |
| `ma_ratio` | `{"fast":5,"slow":20}` | 快/慢均线比 |
| `high_gap` | `{"window":252}` | 距 N 日高点距离 |
| `pos_ratio` | `{"window":20}` | N 日正收益天数占比 |
| `volume_ratio` | `{"window":20}` | N 日均量比 |
| `beta` | `{"window":120}` | N 日市场 beta |
| `resid_momentum` | `{"window":120}` | 残差动量（剔除 beta）|
| `pe_ttm` | `{}` | 市盈率（PE_TTM 估值因子）|
| `fscore` | `{}` | Piotroski F-score（0-9 基本面评分）|
| `market_cap` | `{}` | 总市值（亿）——**规模/小盘因子**（`--order asc` = 持最小市值，小盘溢价；`desc` = 持最大市值）|
| `roa` | `{}` | 总资产收益率（ROA，PIT 最新披露）|
| `asset_growth` | `{}` | 总资产同比增速（资产增长效应）|

## 可用 Filter

与 `--factor` 同 DSL 语法，用于前置筛选。典型用法：

```bash
# 只买 FSCORE ≥ 6 且短期超跌的
tools backtest-factor \
    --factor '{"metric":"return","args":{"window":5}}' \
    --filter '{"metric":"fscore","op":">=","value":6,"args":{}}' \
    --top-n 10 --order asc
```

## 输出字段

```json
{
  "metrics": {
    "strategy": { "annual_return": ..., "sharpe": ..., "max_drawdown": ..., "total_return": ... },
    "benchmark": { "annual_return": ..., "sharpe": ..., "max_drawdown": ..., "total_return": ... },
    "excess_return": ...,                          // 年化超额
    "monthly_excess_t": { "t": ..., "n": ..., "mean_monthly_excess": ... }  // 月度超额 t 检验
  },
  "guardrails": { "as_of": true, "t_plus_1_execution": true, "leak_check": true },
  "latest_holdings": ["sh600519", ...],
  "warnings": ["filter 空集: N 个调仓日无股票通过（...）"],   // 非空 = 结果要警惕
  "holdings_history": [{ "date": "...", "symbols": [{"symbol":"...","weight":0.1}], "turnover": 0.3, "cost_est": 0.0003 }],
  "monthly_returns": { "dates": ["2024-01", ...], "portfolio": [...], "benchmark": [...] },
  "timings": { "load_s": ..., "factor_s": ..., "backtest_s": ... },
  "diagnostics": {
    "rank_ic": { "h5": { "mean": -0.03, "std": 0.18, "ir": -0.19, "pos_ratio": 0.43,
                          "mean_p": 0.16, "sig_ratio": 0.61, "n_periods": 23 },
                 "h20": { ... } },
    "factor_corr": { "names": ["return(5)","return(20)","volatility(20)","market_cap","pe_ttm"],
                     "matrix": [[1.0, 0.45, ...], ...] },
    "industry_rank": { "na_count": 0 }
  }
}
```

### diagnostics 判读（假设验证时向用户报告）

| 指标 | 含义 | 经验参考 |
|:---|:---|:---|
| `rank_ic.hN.mean` | 因子值与未来 N 日收益的秩相关均值 | \|mean\| ≥ 0.03 有择股信息；方向与 `--order` 一致才有效 |
| `rank_ic.hN.ir` | IC 均值/标准差（ICIR） | \|IR\| ≥ 0.5 较稳健；< 0.2 噪声大 |
| `rank_ic.hN.sig_ratio` | p<0.05 的期数占比 | ≥ 0.6 显著性较好（scipy Spearman） |
| `factor_corr` | 与 return20/volatility/market_cap/pe_ttm 的相关 | 与小盘/反转相关 > 0.6 → 可能是小盘溢价/反转的影子（非独立 alpha） |
| `industry_rank.na_count` | 无行业归属的股票数 | 仅提示覆盖度 |

## 判读规则

| 条件 | 结论 |
|:---|---:|
| 护栏任一 `false` | **作废**——设计有泄漏 |
| 超额为正 + t > 2.0 | 支持假设 ✅ |
| 超额为正但 t < 1.5 | 趋势方向吻合但统计不显著（不确定） |
| 超额为负 | 假设被拒绝 ❌ |

**全部回测默认启用护栏**：as_of（未来不可见）+ t+1_execution（信号日次晨开盘成交）+ leak_check（财报 PIT 对齐）。

## 正式落盘

```
tools backtest-factor ... --save --experiment-id idea_025
```

落盘后写 `lab/runs/<experiment_id>/<run_id>.json`（不可变记录），不可覆盖。后续通过 `tools lab-sync` 同步到生命周期。

## 分阶段验证工作流（必须遵守）

因子验证不是一步到位。必须按以下**四阶段流水线**推进，每阶段完成后停下来向用户报告，等审批才能进入下一阶段。

```
B1池回测 → 报告+审批 → 全市场回测 → 报告+审批 → 策略注册 → 报告+审批 → 模拟组合
```

### 阶段一：B1 池验证（默认入口）

1. 用 `--universe b1`（默认值）执行 `trading_backtest_factor`，**必带 `--diagnostics`**（⚠️ 最容易忘——没有它结论里就没有 rank-IC），加上 `--save` 落盘。
2. 用 `trading_lab_sync backtest <idea_id> --data '...'` 记录到生命周期，idea_status 保持 `testing` 或 `draft`（**不要直接设为 validated**）。
3. 向用户报告 B1 结果（年化/超额/t值/夏普/回撤），说明局限性（B1仅499只 ≠ 全市场）。
4. **等待用户审批**。用户拒绝 → 归档 idea（结论 `rejected`）；用户批准 → 进入阶段二。

### 阶段二：全市场验证

1. 用 `--universe all`（或逗号分隔全 A 股代码列表）执行 `trading_backtest_factor`。
2. 报告全市场结果，**重点说明差异**：B1 vs 全市场的收益/超额/回撤变化。
3. **等待用户审批**。用户拒绝 → 维持 B1 有效但不上信号；用户批准 → 进入阶段三。

### 阶段三：注册策略 → 每日信号

1. 按 [SIGNAL_DASHBOARD.md](./SIGNAL_DASHBOARD.md) 在 `lab/strategies/<strategy_id>/versions/v001/strategy.json` 写入策略配置。
2. 在 `lab/strategies/index.json` 注册 strategy_id。
3. 告知用户策略已注册，下一个交易日盘后 pipeline 会自动扫描，结果出现在看板「信号」页。
4. **等待用户审批**是否要创建模拟组合。

### 阶段四：创建模拟组合

1. 确认 pipeline 已跑完当日信号（`trading_signals` 返回该策略的 `derived.constituents`）。
2. 执行 `trading_create_composition_from_strategy --strategy-id <id> --signal-date <date>`。
3. 告知用户组合 ID、执行日期、候选数量，下个交易日开盘成交、收盘估值。

### 在各阶段中 idea_status 的管理规则

| 阶段结束时 | idea_status | verdict（结论） |
|:---|---:|:---|
| B1 验证通过，等审批 | `testing` | `inconclusive`（全市场未确认）|
| B1 验证不通过，放弃 | `rejected` 或 `archived` | `rejected` |
| 全市场验证通过 | `validated` | `validated` |
| 已注册为策略 | `validated`（不变）| `validated`（不变）|
| 用户审批拒绝 | 维持当前状态不变 | — |

例外：仅在 B1 阶段就**看不见超额方向**（t 极低或超额为负）时，可以直接拒掉（`rejected`），无需等审批后再决定。但如果 B1 阶段方向为正但不显著（如 t 在 1.0-2.0 之间），Idea 应保持 `draft`/`testing`，**必须由用户决定**是否值得投入全市场资源。

### 判读规则（判据本身不变）

| 条件 | 结论 |
|:---|---:|
| 护栏任一 `false` | **作废**——设计有泄漏 |
| 超额为正 + t > 2.0 | 支持假设 ✅ |
| 超额为正但 t < 1.5 | 趋势方向吻合但统计不显著（不确定） |
| 超额为负 | 假设被拒绝 ❌ |