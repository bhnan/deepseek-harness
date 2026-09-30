# plan.md — 事件/阈值驱动调仓框架

> 需求目录：docs/001-event-driven-rebalance/ ｜ Status: completed（2026-09-13 定稿）
>
> 完成证据：事件单测 18 + 鲁棒性 14 + 全量回归 250 条 OK；独立评审（2严重/7中等/13轻微）修复闭环并复审；
> 实测三层链路（B1/全市场 A/B + 真实信号卡合并 + 组合 pending→settle 链）；策略层量化验收未达标已如实记录（见 §6）。
> 上游：intent.md（confirmed）、spec.md（confirmed）

## 1. 目标

实现 spec 定义的"事件/阈值驱动"：一个**有状态的事件策略**（universe/entry/exit 三角色 + max_positions/overflow/cooldown），接入**回测、信号、组合**三层，产出字段与现有 schema 兼容。

## 2. 代码勘察结论（关键事实）

- `backtest/engine.py::run(strategy, start, end)`：每日收盘调用 `strategy(view, day) -> list[str]`（目标持仓清单），**次日开盘按 diff 执行**（卖不在目标、买在目标未持），已含 T+1/涨跌停/停牌/泄漏护栏。**引擎无需改动**——事件驱动 = 有状态 strategy 输出目标清单。
- `backtest/dsl.py`：已有 `scan(expr, view, symbols)`（全池扫满足条件）与 `evaluate(expr, view, symbol, universe)`、`validate`、`factor_value`。三角色即三个表达式，**dsl.py 无需改动**。
- `tools/backtest_factor.py::_run_template`（≈L180-282）：内置 `strategy` 闭包 + `state{target,history,turnover,empty_days}`，此处新增"事件模式"并行走线，复用 `stats.summarize`/`_monthly_returns`/`labdata` 装载。
- `backtest/factor_signal.py`：`collect_data_requirements(metric, filter_expr)` 递归收集 metric，需泛化到"三个表达式"。
- 组合层：`pipeline/portfolio_book.py::queue_strategy()` + `settle()` 已是"排队单→次日开盘成交"，事件触发只需驱动"何时 queue_strategy"。composition JSON schema 零新增。

## 3. 实现步骤（每步含验证点）

### 步骤 1：事件策略核心（新文件 `backtest/event_strategy.py`）
- `class EventStrategy`：`__init__(event, symbols, weakest_fn=None)` 解析 `{universe,entry,exit,max_positions,overflow,weakest,cooldown_days}`；维护 `target` 集合、`cooldown` 映射、`trigger_log`。`weakest` 为 DSL 叶子参数（缺省 `{"metric":"return","args":{"window":5}}`），`weakest_fn` 为插件接口（`(view, candidates) -> list[str]`，最弱在前），传入时优先。
- `__call__(view, day) -> list[str]` 逐日转移：
  1. `pool = scan(universe, view, symbols)`（universe 为空则全池）；
  2. exit：`target` 内满足 `exit` 者 → 移出 + 记冷却；
  3. entry：非 target、超冷却、满足 `entry` 者入候选；按 `max_positions` + `overflow` 规则（`skip` 不建仓超额 / `replace_weakest` 替换最弱持仓）落地；
  4. 返回 `list(target)`（无触发则原样，引擎自然"不动"）。
- **最弱语义（可定制）**：`replace_weakest` 的"最弱"排序键 = `weakest` 参数（DSL 叶子，缺省 `return(5)`），并经 `weakest_fn` 插件接口可完全自定义；`weakest_fn` 传入时优先于参数。策略层拿不到真实 pnl%（成本在引擎），若后续要精确 pnl%，通过 `weakest_fn` 与引擎回传成本对接（接口已预留）。
- ✅ 验证：单测路径（首次进入/无触发不动/exit/冷却阻止重入/满仓 skip/满仓 replace（含自定义 `weakest` 参数与 `weakest_fn` 插件两态）/空池/NaN 跳过）。

### 步骤 2：数据需求收集（`backtest/factor_signal.py`）
- 新增 `collect_event_data_requirements(universe, entry, exit) -> set[str]`：复用现有 `walk` 递归，合并三个表达式的叶子 metric。
- ✅ 验证：对含 fscore/volume_ratio/return 的复合事件，返回 `{fscore, volume_ratio, return}`。

### 步骤 3：回测层 CLI + 模板（`tools/backtest_factor.py` + `tools/cli.py`）
- 新增 `run_event_backtest(event, universe, start, end, benchmark, ...)`：装载（复用 `load_universe` + `load_financial_union`，metric 来自 `collect_event_data_requirements`）→ 建 `EventStrategy` → `engine.run` → 复用 `stats.summarize` 出 metrics、`_monthly_returns` 出月度收益。
- 产出 run JSON：复用现有顶层字段；新增 `event`（配置回显）+ `trigger_log`（`[{date,symbol,action,reason}]`）；`turnover` 由 `trigger_log`/目标 diff 计算（非调仓日口径）。
- `tools/cli.py`：`backtest-factor` 加 `--event '<json>'`（与 `--factor/--rebalance/--top-n/--order` 互斥路由到事件模式）。
- ✅ 验证：H1/H2 示例事件跑 B1 → 全市场，护栏全过，`event`/`trigger_log` 字段存在、顶层键与日历模式一致。

### 步骤 4：信号层（`pipeline/collect_signals.py`）
- 复用 `EventStrategy` 的逐日求值逻辑，输出信号卡 `derived.dsl_rules = {universe, entry, exit, max_positions, overflow, cooldown_days}`，`constituents` = 当前触发持仓，`change_pct`/`performance_curve` 沿用现有计算。
- ✅ 验证：某日信号 JSON 中该策略 `dsl_rules` 为三角色结构，字段不破坏看板消费。

### 步骤 5：组合层（`tools/portfolio.py` + `pipeline/portfolio_book.py`）
- 事件触发 → 生成与当前持仓的差异单 → `queue_strategy()`（写 `pending_order`）→ 次日 `settle()` 成交。受控写入边界沿用：有 pending 不重复下单、`_supersede_stale_pending` 归档、`near_stop`/`close`/`remove` 不变。
- ✅ 验证：端到端触发 → `pending_order` 落盘 → 次日 `settle` → `positions/transactions/nav_history` 更新；保留命令输出。

## 4. 测试策略

1. **单元**：`event_strategy` 状态机 8 路径；`collect_event_data_requirements`。
2. **A/B 回测**（验收对照）：H1 缩量超跌 / H2 深度超跌阈值，B1 → 全市场，vs 日历周频基线（**换手 45.94x、全市场年化 -38.13%、t=-1.478、B1 +33.17%**）。
3. **护栏**：`guardrails.{as_of,t_plus_1_execution,leak_check}` 全 true。
4. **字段兼容**：三层产出 schema 校验（不新增破坏性字段）。
5. **组合端到端**：触发→下单→成交全链路，命令输出留档。

## 5. 风险与回滚

- **引擎零改动**，事件走新路径；日历模式完全保留，`--event` 缺省关闭 → 回滚 = 去掉 `--event` 即可。
- 泄漏风险：`EventStrategy` 只能经 `view.as_of(day)` 取数，现有 `leak_check` 兜底 fail-fast。
- 内存：沿用串行装载；全市场事件回测单进程内完成，监控瞬时 RSS。
- 已知偏离：`replace_weakest` 的"最弱"用 return(5) 而非 pnl%（见步骤 1），已记录。

## 6. 验收对照（对应 intent §4）

| 验收 | 对表 | 结果 |
|---|---|---|
| 换手 ≤10x | `turnover.annual_turnover` | ❌ 36.9x（H1 首参触发过频） |
| 全市场月度超额 t ≥ +2 | `metrics.monthly_excess_t.t`（基准中证500，5550 池） | ❌ -0.95（H1 证伪） |
| 护栏全过 | `guardrails.*` 全 true | ✅ |
| 字段兼容 | 三层 schema 校验通过 | ✅ |

> **验收结果（定稿说明）**：框架交付与系统完整性/鲁棒性验证全部完成（250 条测试 OK、独立评审修复闭环、三层链路实测）；策略层量化验收未达标系 H1 首参数证伪，用户 2026-09-13 指示"不关心策略迭代、优先验证系统完整性"——策略迭代另开研究轮次，不阻塞本需求交付。

## 7. Status 与进度

`Status: completed`（2026-09-13 定稿；证据：事件单测 18 + 鲁棒性 14 + 全量 250 条 OK、独立评审修复闭环、三层链路实测）

| 步骤 | 状态 | 证据 |
|---|---|---|
| 1 事件策略核心 `backtest/event_strategy.py` | ✅ 完成 | 单测（unittest）：首次进入/无触发/exit/冷却开与关/满仓 skip/replace/自定义 weakest/插件 weakest_fn/空池/配置校验/出池清仓/清仓单端到端等 |
| 2 数据需求收集 `factor_signal.collect_event_data_requirements` | ✅ 完成 | 单测 + 既有 65 条回归全过（walk 重构无破坏） |
| 3 回测层 `_run_event_template` + `run_event_backtest` + CLI `--event` | ✅ 完成 | 模板单测过；**CLI 实测 H1（B1 池 2025-09~2026-09）**：顶层键=日历模式全集+event+trigger_log，护栏全过，trigger_log 308 条 |
| 4 信号层 `_scan_event_driven` + 状态持久化 | ✅ 完成 | 冒烟单测（真实 B1 数据 + FakeBook + 临时状态目录）：dsl_rules 三角色、状态文件落盘、触发才排队 |
| 5 组合层 | ✅ 完成（复用既有设施） | `queue_strategy` 原生支持再平衡（supersede 僵尸单）；日管道 `run_daily_pipeline.py` 已调 `settle()`；handler 内已接 queue_strategy（冒烟测试验证） |
| 6 全市场 A/B（验收对照） | ✅ 完成 | 同池（mc30 4231 只）同 fscore 池对照：**事件 H1 -30.49%/t=-0.95/换手 36.9x** vs **日历周频 -49.33%/t=-1.90/45.4x**——结构改善（亏损收窄 18.8pp、t 改善、换手降 19%）但仍为负；**intent §4 量化验收（≤10x、t≥+2）未达标** |
| 7 独立评审 | ✅ 完成 | 只读评审（子代理）：2 严重 + 7 中等 + 13 轻微，结论"需修复后合并" |
| 8 评审修复 | ✅ 完成 | S1 出池强制清仓（left_universe，防飞刀核心）、S2 清仓单（queue_strategy/_settled_state 支持空候选=只卖不买）、M1 live/zombie pending 区分、M2 状态文件原子写+损坏显式 error、M3 dsl_to_text 兜底+个股 metric 中文模板、M4 required_fields、M5 空池 warnings、M6 schema 扩 trigger_log/required_fields、M7 回看窗口按 max(window) 推导、L2 被替换记冷却、L7 CLI 互斥、L8 未知键 fail-fast、L9 文件名白名单、L11 决策日入 note、L12 weakest_fn 返回校验；spec 同步回写（S1/S2/L1/L3/L5/L6）。轻微项 L10/L13 记录不改 |
| 9 最终验证 | ✅ 完成 | 事件单测 18 条全过；全量回归 236 条 OK |
| 10 系统完整性/鲁棒性验证（优先项） | ✅ 完成 | 新增 `tests/test_event_robustness.py` 14 条：A 不变量 fuzz（5 seed×5 配置×200 日随机游走：目标⊆池/去重/≤上限/冷却间隔）、B 数据病态（全 NaN/常量/停牌缺口/3 日极短）、C 状态持久化（dump/load 分段推进≡连续推进、损坏状态文件显式 error）、D 引擎交互（涨停拒买→次日自愈、500 日长跑护栏全过）、E CLI/配置（互斥/双缺/坏 JSON/未知键/空池）、F schema（事件 run JSON 过 lifecycle 强校验）。**另修呈现层完整性缺陷：看板只渲染 fatigue/repair/pairing 三槽 → `_event_rules_text` 映射三槽 + 保留结构化键（零客户端改动）**。全量 250 条 OK |