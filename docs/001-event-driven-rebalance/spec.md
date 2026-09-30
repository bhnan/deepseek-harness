# spec.md — 事件/阈值驱动调仓框架（首用于短期反转）

> 需求目录：docs/001-event-driven-rebalance/ ｜ Status: confirmed（设计定稿，进入 Build）
> 上游：intent.md（confirmed）

本 spec 定义"事件/阈值驱动"在**回测层、信号层、组合层**三层的行为、接口、规则与边界，并给出**产出字段兼容表**（契合现有呈现形式，最小扩展）。

---

## 1. 事件 DSL（三角色）

一个事件策略由三个**布尔表达式**组成，均复用 `backtest/dsl.py` 现有原语（叶子 `{metric, op, value, args?}` + `{operator:AND/OR/NOT, conditions:[...]}`，及信号层已有的分位/斜率/阳线数/回撤修复/放量比等）：

| 角色 | 何时求值 | 语义 |
|---|---|---|
| `universe` | 调仓日全池 | 可交易池约束（always-on，防飞刀：剔 ST/退市/微盘/低流动性，可含 fscore） |
| `entry` | 对**未持有**的池内股票 | 买入触发条件（如缩量超跌/深度超跌） |
| `exit` | 对**已持有**股票 | 卖出触发条件（如反弹 X% / 站回 MA20 / 止损） |

- 任意角色可为空；`universe` 为空 = 不约束；`exit` 为空 = 永不主动卖出（仅持有上限/冷却约束）。
- 三个表达式属于**同一表达式语言、不同角色标签**，不另立语法。
- **可定制约定**：所有策略性指标（含 `weakest` 等排序/判定键）一律以 DSL 叶子 `{metric,args}` 作配置参数表达；需要超越 DSL 的定制逻辑时，通过 **Python 插件接口**注入（v0 提供 `weakest_fn(view, candidates) -> list[str]` 插槽，传入时优先于 `weakest` 参数；后续同类策略参数沿用此约定）。

## 2. 状态机（触发式进出，B 档）

核心模型：**选股只发生一次（`universe` 池约束，低频、防飞刀）；此后事件阶段只做"持续监测 + 触发进出"，不再二次排序、不再掐 Top N。**

事件配置对象（`event`）：

| 字段 | 取值 | 说明 |
|---|---|---|
| `universe` / `entry` / `exit` | DSL 表达式 | 三角色（见 §1） |
| `max_positions` | 正整数 | 同时最多持仓数（风控上限，非每期目标） |
| `overflow` | `skip` / `replace_weakest` | 满仓策略，**默认 `replace_weakest`** |
| `weakest` | DSL 叶子 `{metric,args}` 或插件函数 | `replace_weakest` 的"最弱"排序键，缺省 `return(5)` |
| `cooldown_days` | 非负整数（**自然日**） | 出场后重入冷却天数，`0`=关闭（1/2/3…任取；跨周末实际间隔交易日更少） |

- 每只股票状态：`IDLE → HELD → IDLE`。
- **逐日监测（持续）**：每个交易日收盘后统一求值——持有股测 `exit`，池内未持有股测 `entry`；只有触发才动作，不触发则持仓原封不动。
- **Entry**：对 `universe` 内、未持有、且 `entry` 为真的股票**全部建仓**（等权），**不做排序、不掐 Top N**；受 `max_positions` 约束。
- **满仓策略 `overflow`**：新触发导致超限时——`skip`=不建仓超额部分（**按池序取前 slots 个，不按任何指标排序**）；`replace_weakest`=按 `weakest` 指标**升序**替换最弱持仓。`weakest` 可定制（DSL 叶子参数，缺省 `return(5)`），并预留插件函数接口（见下）。默认 `replace_weakest`。**未满仓但候选数超过剩余空位时，同样按 needed=候选−空位 先替换再进（口径写死）。**
- ⚠️ `entry` 缺省（无门槛）＋ `overflow=replace_weakest` 的组合＝每日全量换仓的"换手脚枪"，生产配置必须显式给出 entry 条件。
- **Exit**：持有股票满足 `exit` 为真 → 次日平仓。
- **执行时点**：信号日 T 收盘决定，**T+1 开盘成交**（与现有 `next-open` 一致，护栏 `t_plus_1_execution` 保持 true）。
- **冷却/重入 `cooldown_days`**（非负整数）：`exit` 后回到 `IDLE`，冷却期内不再次被 `entry` 触发；`0`=关闭。

## 3. 产出字段兼容（核心约束，契合现有呈现）

原则：**复用现有 JSON 字段，事件驱动只做最小新增，不破坏看板/消费方。**

### 3.1 回测层（run JSON）

复用全部现有顶层字段（`factor/rebalance/top_n/order/filter/universe/period/metrics{strategy,benchmark,excess_return,monthly_excess_t}/guardrails/latest_holdings/warnings/holdings_history/monthly_returns/turnover/timings/diagnostics/required_fields`）。

最小新增：

| 新增字段 | 位置 | 说明 |
|---|---|---|
| `event` | 顶层 | 事件配置回显：`{universe, entry, exit, max_positions, overflow, weakest, cooldown_days}` |
| `trigger_log` | 顶层 | `[{date, symbol, action:"entry"/"exit"/"replace", reason}]`（审计触发行为；reason 含 `exit_event`/`left_universe`/`replace_weakest`；已入库 lifecycle backtest_run schema） |

`holdings_history` 在事件驱动下天然稀疏（仅触发日变化），沿用现有 `{date, symbols:[{symbol,weight}], turnover, cost_est}` 结构不变。

### 3.2 信号层（信号卡）

复用 `derived.{signal_note, constituents[{symbol,name,weight}], dsl_status, change_pct, performance_curve[{t,v}]}`。

`dsl_rules` 由现有 `{fatigue,repair,pairing}` 扩展为事件三角色：

```
dsl_rules: { universe: "...", entry: "...", exit: "...", max_positions: N }
```

（保持 `dsl_status` 徽标语义：`executed / legacy / 失败`。）

### 3.3 组合层（composition JSON + PortfolioBook）

**schema 零新增**。事件驱动只驱动"何时调用 `pipeline/portfolio_book.py::queue_strategy()` → `settle()`"：

- 触发 → 生成与当前持仓的差异调仓单 → `queue_strategy`（写 `pending_order{candidates, signal_date, execution_date}`）；
- **空候选单合法（清仓语义）**：目标清空时下 `candidates=[]` 的单，settle 时只卖不买、现金入账（`queue_strategy`/`_settled_state` 已支持）；
- 次日 `settle()` 按开盘成交，进入 `transactions` + `positions` + `nav_history`；
- 受控写入边界不变：live pending 不重复排队；僵尸单由 `_supersede_stale_pending` 归档；`near_stop`/`close`/`remove` 权限沿用。

## 4. 三层改动清单（实现面）

| 层 | 改动 | 文件 |
|---|---|---|
| 回测 | 事件 DSL 解析（三角色）+ 触发式状态机执行路径（与日历调仓并存，供 A/B） | `backtest/dsl.py`、`backtest/engine.py` |
| 回测 | `--event '<json>'` CLI 参数 + run JSON 的 `event`/`trigger_log` 输出 | `tools/backtest_factor.py`、`tools/cli.py` |
| 信号 | 共享事件求值（回测/扫描同一实现）；信号卡 `dsl_rules` 三角色化 | `backtest/factor_signal.py`、`pipeline/collect_signals.py` |
| 组合 | 事件触发 → `queue_strategy` 的适配器（受控写入） | `tools/portfolio.py`、`pipeline/portfolio_book.py` |

## 5. 边界与失败情形

| 情形 | 行为 |
|---|---|
| 无触发日 / 触发集为空 | 持仓不动；新策略空仓等待 |
| **持仓掉出 universe 池（有数据）** | **强制清仓（reason=left_universe）——防飞刀核心语义：出池即清** |
| 持仓无数据（停牌/退市无行） | 冻结不动（避免数据缺口抖动清仓） |
| 因子数据缺失（NaN/空集） | 该股票跳过（沿用现有 NaN 不入池规则）；universe 空池日计入 warnings |
| 成交日涨停/停牌 | 沿用现有护栏：无法成交 → 挂单失败/跳过，不伪造成交 |
| `max_positions` 已满又来新 entry | 按 `overflow` 配置：`skip` 不建仓超额 / `replace_weakest` 替换最弱持仓 |
| exit 与 entry 同股同日 | 先 exit 后按冷却判定是否 re-entry |
| 组合层已有 live pending（execution_date>今日） | 不重复排队；目标不一致时 note"明日按最新目标重排" |
| 组合层遗留僵尸单（execution_date 已过） | 视为不存在，直接重排（由 supersede 归档自愈） |
| **目标清空（全部 exit）** | **向组合层下空候选清仓单（queue_strategy 支持空候选=只卖不买、现金入账）** |

## 6. 验收对照（映射 intent §4）

- 换手 ≤10x：`turnover.annual_turnover` 直接对表。
- 全市场月度超额 t ≥ +2：`metrics.monthly_excess_t.t` 对表（基准中证500，全市场 5550 池）。
- 护栏全过：`guardrails.{as_of,t_plus_1_execution,leak_check}` 全 true。
- 字段兼容：三层产出经 schema 校验不新增破坏性字段（消费方可读）。

## 7. 验证方式（Test 阶段预告）

1. 事件 DSL 单元求值（三角色、AND/OR/NOT、NaN）。
2. 状态机路径：IDLE→HELD→IDLE、冷却、max_positions、无触发空仓、退出。
3. H1（缩量超跌）/H2（深度超跌阈值）作示例事件：B1 → 全市场，对比日历周频的 `turnover` / `excess` / `t`。
4. 组合层端到端：触发 → pending_order → 次日 settle → positions/nav 校验，保留命令输出。

## 8. 待设计评审确认的点（开放）

均已确认：`overflow` 支持 `skip`/`replace_weakest` 双选，默认 `replace_weakest`；`cooldown_days` 为非负整数（0=关闭，任意天数可配）。设计定稿。