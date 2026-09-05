# Spec — 回测工具化（T1 因子模板 + DSL 扩展 + 正式落盘）

> **Design 阶段产物 v0.1（评审稿）**。输入：`docs/backtest-tools/intent.md`（已确认）。
> 上游资产：`backtest/` 包（护栏核心，不改动其逻辑）、`docs/data-access/spec.md`（tools CLI 既有模式）。

## 1. 设计决策（固化 intent §10 已确认项 + 实现决策）

1. **实现位置**：回测模板与数据装载放 `tools/` 包内（`tools/backtest_factor.py` + `tools/labdata.py`），复用 `backtest/` 包；CLI 加 `backtest-factor` 子命令；trading-tools 插件注册 `trading_backtest_factor` 工具。不新建独立插件。
2. **DSL 扩展为纯加法**：`ALLOWED_METRICS` 增补 + 求值分支，不动护栏逻辑（as_of/两阶段/T+1/泄漏自检）。
3. **频率实现 = 策略包装器**：engine 保持逐日两阶段；包装器按 `rebalance` 在调仓日返回新目标、其余日返回当前持仓（差集为空 = 无交易）。
   - `monthly`：每月**最后一个交易日**收盘出信号（engine 次日开盘 = 次月首日执行）
   - `weekly`：每周**最后一个交易日**收盘出信号
   - `daily`：每交易日
4. **执行口径**：统一走 engine（t+1 开盘成交、收盘计净值）——不引入"收盘建仓"第二口径（与历史脚本口径差异记录在结果 metadata 中）。
5. **排序与筛选分离**：
   - `factor` = `{metric, args}`（叶子，**不含 op/value**）→ 模板对全池求因子值 → 按 `order`（desc=动量/asc=反转）排序取 TopN
   - `filter` = 可选完整 DSL 布尔表达式 → 先筛后排（如 AND 组合条件）
6. **估值数据**：百度股市通（不自算）；扩采 B1 全池 + 每日增量任务。
7. **落盘**：`save=true` 时写 `lab/runs/{experiment_id}/` + `lab/evaluations/{id}.json`，走 `lifecycle/store.py`；缺省 `save=false` 只返回结果（试算）。

## 2. 架构与数据流

```
Agent → trading_backtest_factor 工具 / tools backtest-factor（CLI）
  → tools/backtest_factor.py（模板编排）
      ├─ tools/labdata.py：数据装载
      │    ├─ 个股日线：data/stock/daily/{sym}/hfq.parquet → closes/opens/volumes
      │    ├─ 市场序列：data/market/index_daily.parquet → market_closes（beta/残差/基准）
      │    └─ 估值序列（可选 pb/pe/mcap 因子）：data/pit_valuation/{metric}/{code}.csv
      ├─ backtest.data.MarketData（扩展：volumes + market_closes）
      ├─ backtest.dsl（扩展后的 metric 求值）
      └─ backtest.engine.BacktestEngine（护栏执行，不改）
  → 结果 JSON（试算） / lab/runs + lab/evaluations（save=true，经 lifecycle/store.py）
```

## 3. DSL 新增 metric（精确定义）

统一约定：日收益 `r_t = close_t/close_{t-1} − 1`；历史不足返回 `NaN`（信号不成立，对齐现有语义）；窗口必须正整数（未来引用拦截，沿用现有校验）。

| metric | 公式 | 值域 | 服务 idea |
|---|---|---|---|
| `volatility(N)` | N 日日收益率的总体标准差（ddof=0） | ≥0 | 005/018 |
| `high_gap(N)` | `close_t / max(close, 近N日含当日) − 1` | (−1, 0]，越近 0 越接近新高 | 008 |
| `pos_ratio(N)` | 近 N 日中 `r_t > 0` 的天数 / N | [0,1] | 020 |
| `volume_ratio(N)` | 近 N 日均量 / 近 4N 日均量（对齐板块 `amount_ratio` 口径） | >0 | 028 |
| `beta(N)` | `cov(r_i, r_m) / var(r_m)`，N 日窗口，r_m=基准日收益 | 实数 | 016 |
| `resid_momentum(N)` | `β̂=cov/var`（N 日）；`ε_t = r_i,t − β̂·r_m,t`；`Π(1+ε_t) − 1` | 实数 | 019 |

**AsOfView/MarketData 扩展**（加法）：
- `MarketData(..., volumes=None, market_closes=None)`
- `AsOfView.volumes()` → ≤day 的量矩阵；`AsOfView.market_prices()` → ≤day 的基准收盘（date × 1）
- 现有方法签名与行为不变

## 4. backtest_factor 模板接口

### 4.1 参数表

| 参数 | 类型 | 必填 | 缺省 | 说明 |
|---|---|---|---|---|
| `factor` | JSON | ✅ | — | `{metric, args}` 叶子（不含 op/value），排序依据 |
| `rebalance` | enum | — | `monthly` | daily / weekly / monthly |
| `top_n` | number | — | 5 | 持有只数 |
| `order` | enum | — | `desc` | desc=动量 / asc=反转 |
| `universe` | string | — | `b1` | `b1`（B1 全池）或逗号分隔代码 |
| `pos_filter` | bool | — | false | 只持因子值 > 0（全负则空仓） |
| `filter` | JSON | — | — | 可选 DSL 布尔筛选（先筛后排）；iter2 起支持单叶或 `{operator:AND/OR/NOT, conditions:[...]}` 组合 |
| `required_fields` | JSON 数组 | — | 自动推导 | iter2：显式数据需求声明（缺省按 factor∪filter 推导） |
| `quantiles` | number | — | 不跑 | iter2：因子分位组回测组数 N≥2（耗时 ≈ N×单次回测） |
| `diagnostics` | bool | — | false | iter2：rank-IC / 因子相关 / 行业中性化诊断 |
| `industry_neutral` | enum | — | `none` | iter2：none / industry_rank / industry_neutral |
| `ic_horizons` | JSON 数组 | — | `[1,5,20]` | iter2：rank-IC 前瞻期 |
| `start` / `end` | string | — | 最近一年 | 回测区间 |
| `in_sample_end` | string | — | — | 样本内外分段（可选） |
| `benchmark` | string | — | `sh000905` | 基准指数（index_daily 内代码） |
| `experiment_id` | string | — | `adhoc` | 落盘目录名 |
| `save` | bool | — | false | true = 正式写 lab/runs + lab/evaluations（含 iter2 丰富输出字段，见 iter2-spec §6） |

iter2 输出扩展（run JSON 可选字段）：`holdings_history` / `monthly_returns` / `quantile_groups` / `turnover` / `diagnostics` / `timings` / `warnings`，结构见 `docs/backtest-tools/iter2-spec.md` §6。

### 4.2 流程

```
1. 装载：B1 池（或显式列表）日线 + 基准指数；预热窗口 = max(factor windows) × 2
2. 逐调仓日：dsl 求值全池因子值（NaN 不入池）→ pos_filter/filter 筛选 → order 排序 → TopN
3. engine 执行：t+1 开盘、涨跌停/停牌/T+1 护栏、费用
4. 统计：§5 口径（全期 + 样本内外）
5. save=true → 写 run + evaluation（§6）
```

## 5. 统计口径（唯一实现，放模板内）

| 指标 | 口径 |
|---|---|
| 日收益 | `equity_t / equity_{t-1} − 1` |
| 年化 CAGR | `(end/start)^(252/n_trading_days) − 1` |
| 超额 | `CAGR(策略) − CAGR(基准)`（基准同期同口径） |
| 夏普 | `mean(r) / std(r, ddof=0) × √252`（rf=0，对齐 eval_001） |
| 最大回撤 | `max(1 − equity/cummax(equity))`（负值） |
| 月度超额 t | 按自然月聚合策略与基准收益，`t = mean(d) / (std(d, ddof=1)/√n)` |
| 样本内外 | `in_sample_end` 拆段分别计算上述全部 |

## 6. 落盘对象结构（对齐 schemas/lifecycle）

- **run**（`lab/runs/{experiment_id}/run_YYYYMMDD_HHMM.json`，对齐 `backtest_run.json`）：
  - `id`：`run_YYYYMMDD_HHMM`（匹配 `^run_\w+$`）
  - `experiment_id`：参数（缺省 `adhoc`）
  - `environment`：`{engine:"pandas-backtester", engine_version, code_commit:git rev-parse HEAD, data_version:数据截止日, config_hash:sha256(resolved_config)}`
  - `resolved_config`：完整入参快照（factor/universe/rebalance/top_n/order/period/benchmark/pos_filter）
  - `guardrails`：engine 三项盖章原样
- **evaluation**（`lab/evaluations/eval_YYYYMMDD_HHMM.json`，对齐 `evaluation.json`）：
  - `metrics`：`{annual_return, excess_return, sharpe, max_drawdown}` 必填 + `monthly_t` 进 `metrics` 扩展、样本内外分段进 `segments_result`
  - `plan.segments`：schema 枚举限 `["year"]`（时间分段），样本内外放 `segments_result.in_sample/out_sample`
- 写入走 `lifecycle/store.py`（不可变 + schema 校验）；id 冲突 → 拒绝并提示

## 7. trading-tools 注册

新增工具 `trading_backtest_factor`（参数 = §4.1 表），handler 调 `python -m tools backtest-factor ...`；timeout 提高（全池年回测 10s 级 × 参数矩阵不适用——单次单参数，60s 够）。CLI 同步加 `backtest-factor` 子命令。

## 8. 必守规则

- **data/ 只读**：估值扩采属采集侧（独立脚本/任务），回测工具本身不写 data/
- **lab 写边界**：只写 `lab/runs`、`lab/evaluations`；且必须经 `lifecycle/store.py`（不可变 + 校验），禁止直写 JSON
- **护栏不绕过**：策略/因子求值只能经 `AsOfView`；新 metric 的求值同样走视图
- **口径单点**：统计检验只在模板实现；新 metric 求值只在 `dsl.py`
- **结果诚实**：护栏任一 false → 结果标 `invalid`；历史不足 → NaN 不伪造

## 9. 边界与异常

- 因子历史不足标的：NaN → 不入池（非错误）
- 全池因子值均 NaN（如区间太短）：返回空持仓 + 明确提示
- 股票池为空 / benchmark 不在 index_daily：参数错误（退出码 2）
- 落盘 id 冲突：拒绝（不可变），提示换 experiment_id 或时间戳
- 数据滞后（日线截至日 < end）：按实际覆盖计算，结果 metadata 标注实际起止

## 10. 验证方式

1. **已知答案扩展**：新 metric 构造序列手工验算（volatility/high_gap/pos_ratio/volume_ratio/beta/resid_momentum 各一）
2. **golden 回测**：固定小池 + 固定窗口，模板结果与手算/既有脚本比对（exp001 动量口径对齐）
3. **落盘校验**：save 路径产出的 run/evaluation 过 store.py 校验 + `check_integrity()`；重复写被拒
4. **全量回归**：run_all_tests.sh 全绿
5. **端到端**：headless Agent 用 `trading_backtest_factor` 完成 idea_017（时序动量）验证 → 落盘 → 汇报结论
