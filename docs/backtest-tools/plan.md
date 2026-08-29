# Plan — 回测工具化（T1 因子模板 + DSL 扩展 + 正式落盘）

> **Build 阶段产物（v0.1，待批准）**。输入：`docs/backtest-tools/intent.md` + `docs/backtest-tools/spec.md`。
> **计划批准前不写实现代码**。分支 `feat/backtest-tools`，按里程碑提交。

## 1. 范围与"不动"清单

**新建**：
```
tools/backtest_factor.py   # T1 模板编排（频率包装器/因子排序/统计调度）
tools/labdata.py           # 数据装载：B1 池日线(closes/opens/volumes) + 市场序列 + 预热窗口
tools/stats.py             # 统计口径唯一实现（CAGR/超额/夏普/回撤/月度t）
tests/test_dsl_factors.py      # 新 metric 已知答案测试（构造序列手工验算）
tests/test_backtest_factor.py  # 模板 golden 回测 + 落盘校验
scripts/collect_valuation_pool.py  # 估值扩采 B1 全池 + 增量（断点续传）
```

**修改（纯加法）**：
- `backtest/dsl.py`：ALLOWED_METRICS +6、求值分支 +6、新增公开函数 `factor_value(expression, view, symbol, universe)`（供模板取因子值——现有 `scan` 是布尔语义，不适用排序）
- `backtest/data.py`：MarketData/AsOfView 增加 volumes + market_closes 装载与访问
- `tools/cli.py`：+`backtest-factor` 子命令
- `~/.dsh/plugins/trading-tools/lib/index.js`：COMMANDS 表 +1（`trading_backtest_factor`，timeout 单独 120s）
- `data/cron/tasks.json`：+估值增量任务条目（additive 配置）

**不动**：`backtest/engine.py`（护栏核心）、`pipeline/`、看板、既有 scripts、`schemas/`（run/evaluation 结构已兼容：resolved_config 自由、metrics 四项必填齐）。

**复用**：`backtest/` 全包、`lifecycle/store.py`（`save_exec("backtest_run"/"evaluation")`）、`pipeline/collect_stock.daily_path`、既有测试模式（构造序列已知答案）。

## 2. 已核实的关键事实

- 引擎接口：`BacktestEngine(data).run(strategy, start, end)`，策略签名 `strategy(view, day) -> list[str]`；`BacktestResult{equity, trades, guardrails, access_log}`
- 落盘入口：`store.save_exec("backtest_run"/"evaluation", data)`；schema 已核对（run 必需 environment 四件套+guardrails；evaluation 必填 metrics 四项；`experiment_id`/`resolved_config` 自由）
- 个股 hfq.parquet 自带 `volume/amount/outstanding_share`；市场序列在 `index_daily.parquet`
- 全池年回测实测 10s 级（run_001）；测试用构造序列不依赖真实数据变动

## 3. 实现顺序（里程碑）

| 里程碑 | 内容 | 验证 |
|---|---|---|
| **M1** DSL+数据层 | dsl.py +6 metric 与 `factor_value()`；data.py 加 volumes/market_closes；`tests/test_dsl_factors.py`（6 个构造序列已知答案） | 新旧 DSL 测试全绿 |
| **M2** 装载+统计 | `tools/labdata.py`（B1 池装载+预热窗口+市场序列）、`tools/stats.py`（口径表）；单测（构造小池 golden） | stats 与手算一致 |
| **M3** 模板+落盘 | `tools/backtest_factor.py`（频率包装器/排序/pos_filter/统计调度）+ CLI + save 落盘（store.py 校验+不可变拒绝）；`tests/test_backtest_factor.py` | golden 回测比对；落盘过 schema+check_integrity+重复写被拒 |
| **M4** 工具注册 | trading-tools 插件 +1（timeout 120s）；headless 端到端 | Agent 调工具完成一次回测 |
| **M5** 数据工程+收尾 | 估值扩采脚本（断点续传）+ cron 任务条目；全量回归；真实抽查（idea_017 完整链路落盘） | run_all_tests 全绿；run/evaluation 落盘可查 |

## 4. 关键实现决策

- **频率包装器**：`make_rebalanced(inner, rebalance)`——调仓日返回 `inner(view, day)` 新目标；非调仓日返回上次目标（engine 差集为空=无交易）。调仓日定义：monthly=每月最后交易日、weekly=每周最后交易日、daily=每日。
- **因子求值**：调仓日对全池调 `dsl.factor_value(factor, view, symbol)`；NaN 不入池。
- **筛选顺序**：`pos_filter`（因子值>0）→ `filter`（DSL 布尔）→ 排序 → TopN。
- **市场序列**：`market_closes` 缺省装载 `sh000905`（=基准），beta/残差的 r_m 与基准同源。
- **统计**：全期 + `in_sample_end` 分段；月度超额 t 按自然月聚合（口径表见 spec §5）。
- **落盘**：`save=true` → run（id=`run_YYYYMMDD_HHMM`，environment 四件套：engine/code_commit=git rev-parse/data_version=数据截止日/config_hash=sha256(resolved_config)）+ evaluation（metrics 四项必填 + monthly_t/分段进 segments_result）；`experiment_id` 缺省 `adhoc`。
- **环境**：全部经 `./.venv/bin/python`（pandas 依赖）。

## 5. 验证方案

1. 已知答案：6 个新 metric 各一个构造序列用例（手算断言）
2. golden 回测：固定 3 只股票 × 10 日小池，模板结果与手算比对（含 asc/desc、pos_filter、weekly/monthly）
3. 落盘校验：save 产出过 `store.validate` + `check_integrity`；重复写断言被拒
4. 全量回归：`run_all_tests.sh` 全绿
5. 端到端：headless Agent 完成 idea_017（时序动量）验证并落盘，核对 run/evaluation

## 6. 风险点与对策

| 风险 | 对策 |
|---|---|
| 全池 DataFrame 内存/耗时 | exp001 已验证 499 只×1 年 10s 级；模板预热窗口按最大 lookback 控制 |
| 新 metric 引入未来函数 | 全部经 AsOfView（≤day 物理隔离）+ 已知答案测试先写 |
| 月度边界（月末非交易日） | 调仓日=当月最后一个**有数据**交易日，测试覆盖 |
| 估值扩采 1497 次调用耗时（~25min+限速） | 一次性脚本 + 断点续传（已完成股票跳过）+ 失败清单 |
| run id 秒级冲突 | id 到分钟；同分钟重跑 → store 不可变拒绝，提示换 experiment_id |
| 引擎护栏被误改 | M1 只改 dsl.py/data.py；known-answers 全套回归守护 |

## 7. 本阶段明确不做

- T2/T3 模板（文档保留，后续立项）
- ROA/资产增长/FSCORE（待三大报表采集立项）
- 估值自算（用百度）；全市场覆盖（B1 池为准）
- ideas/signals/strategies/conclusions 的写能力
- data/ 写入（估值扩采是采集侧独立脚本，产出 data/pit_valuation，属数据管道范畴）

## 8. 待批准

文件清单、里程碑顺序、关键实现决策、验证方案、风险对策——批准后从 M1 开始。

## 9. 追加（M6，2026-08-27 批准：全市场数据底座）

用户确认一次性采集全市场（~5,400 只，含北交所；退市股不管；无每日增量）：

| 任务 | 脚本 | 源 | 预计 |
|---|---|---|---|
| M6a 全市场名单 | 生成 `data/reference/all_a_codes.json` | stock_info_a_code_name | 秒级 |
| M6b 全市场日线 | `scripts/collect_daily_all.py`（fetch_daily + 独立进度文件，不动 b1_state） | 新浪 | ~2-3h |
| M6c 三大报表 | `scripts/collect_financial_sheets_all.py`（利润/资产负债/现金流，断点续传） | 东财 | ~5-9h |
| M6d 全市场估值 | `collect_valuation_pool.py --symbols-file`（复用既有） | 百度 | ~4-9h（等 B1 估值任务完成后再跑，避免同源限速） |

M6b/M6c 并行（不同源），M6d 在 B1 估值任务完成后启动。各自断点续传+失败清单，中断重跑即可恢复。
