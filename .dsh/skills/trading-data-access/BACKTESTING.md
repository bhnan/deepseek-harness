# 因子回测（Backtesting）

T1 模板：对 B1 池（或自定义池）做横截面因子排序，持 top N 股票，回测引擎含 t+1 成交 + 涨跌停/停牌/护栏。

## 基本用法

```bash
# 动量：20 日收益排序，买强者（desc），月频，基准中证500
tools backtest-factor --factor '{"metric":"return","args":{"window":20}}' \
    --rebalance monthly --top-n 5 --order desc

# 反转：同 metric + --order asc（买弱者）
tools backtest-factor --factor '{"metric":"return","args":{"window":5}}' \
    --rebalance weekly --top-n 10 --order asc
```

## 全部参数

| 参数 | 缺省 | 说明 |
|:---|---:|:---|
| `--factor '<json>'` | 必填 | 因子定义 `{"metric":"...","args":{...}}` |
| `--order` | `desc` | `desc`=动量/高估值优先, `asc`=反转/低估值优先 |
| `--top-n` | `5` | 持股数 |
| `--rebalance` | `monthly` | `daily` / `weekly` / `monthly` |
| `--universe` | `b1` | `b1` 或逗号分隔代码列表 |
| `--filter '<json>'` | null | 前置筛选 DSL：`{"metric":"fscore","op":">=","value":6,"args":{}}` |
| `--pos-filter` | false | 仅持因子值 > 0 的股票 |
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
  "latest_holdings": ["sh600519", ...]
}
```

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