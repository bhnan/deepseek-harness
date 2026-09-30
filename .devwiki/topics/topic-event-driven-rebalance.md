---
{"id":"topic-event-driven-rebalance","type":"topic","title":"事件/阈值驱动调仓框架（event-driven）","aliases":["事件驱动","事件调仓","event-driven rebalance"],"status":"implemented","freshness":"fresh","verified_at":"2026-09-15","sources":[{"path":"docs/001-event-driven-rebalance/intent.md","sha256":"4458a6e1852cc400ffc01c8500e98462014dd8cbb39370d58b1ed65ee00571a1"},{"path":"docs/001-event-driven-rebalance/spec.md","sha256":"a50c0a421a7fce81caf25161d55df0a7a1ee4b52ee01101ac593e4e1f8bafed3"},{"path":"docs/001-event-driven-rebalance/plan.md","sha256":"043447edc39968963b32ec7c209d5134dfd9d018054c23a32a78b41821298a2b"},{"path":"docs/001-event-driven-rebalance/change.md","sha256":"198e435f7c5ba337e4dab41771db35a2980639c66a51cf3303211185503e0378"}],"relations":[{"type":"related","target":"topic-tools-backtest"},{"type":"related","target":"topic-portfolio-book"}]}
---

# 事件/阈值驱动调仓框架（event-driven）

## 一句话

为「条件满足才动作」的策略提供端到端执行：**universe/entry/exit 三角色事件 DSL + 触发式状态机**，接入回测、信号、组合三层（产出字段最小扩展、兼容现有消费方）。框架已交付（2026-09-13 completed，250 条测试 OK）；首个应用对象（短期反转 H1）量化验收未达标（换手 36.9x、全市场月度超额 t=-0.95），但 **2026-09-14 起 M4「量价配合高抛低吸」成为框架下第一个 validated 的事件策略**（[strategy-event-m4-volume-price（策略 Wiki）](../../.wiki/strategies/strategy-event-m4-volume-price.md)）——事件载体的适用性取决于信号类型。

## 动机（为什么做）

- 回测/信号/组合三层原先**只支持日历驱动调仓**（daily/weekly/monthly），无法表达"条件满足才动作"。
- 2026-09 反转验证暴露痛点：纯日历周频反转①换手失控（年化 45x+）；②全市场抓到"跌停/退市式飞刀"（年化 -38%，剔除微盘后更差 -49%）。根源是"跌幅最大"无法区分「错杀」与「崩坏」。

## 事件 DSL 三角色（[spec §1](../../docs/001-event-driven-rebalance/spec.md)）

| 角色 | 何时求值 | 语义 |
|---|---|---|
| `universe` | 调仓日全池 | 可交易池约束（always-on，防飞刀：剔 ST/退市/微盘/低流动性，可含 fscore） |
| `entry` | 对未持有的池内股票 | 买入触发条件（如缩量超跌/深度超跌） |
| `exit` | 对已持有股票 | 卖出触发条件（如反弹 X% / 站回 MA20 / 止损） |

- 复用 `backtest/dsl.py` 既有原语（叶子 + AND/OR/NOT 组合），不另立语法；`weakest` 排序键可定制（DSL 叶子或 Python 插件 `weakest_fn`）。
- 状态机：`IDLE → HELD → IDLE`；**选股只发生一次（universe 池约束）**，此后只做"持续监测 + 触发进出"，不再二次排序、不掐 Top N；`max_positions` 风控上限、`overflow`（skip / replace_weakest 默认）、`cooldown_days`（自然日冷却）；信号日 T 收盘决定、T+1 开盘成交（护栏保持）。

## 验收结果（[plan §6](../../docs/001-event-driven-rebalance/plan.md)）

| 验收 | 目标 | 实际 |
|---|---|---|
| 换手 | ≤10x | ❌ 36.9x（H1 首参触发过频） |
| 全市场月度超额 t | ≥+2 | ❌ -0.95（H1 证伪） |
| 护栏全过 | 全 true | ✅ |
| 字段兼容 | 三层 schema 校验 | ✅ |

> A/B 对照（同池 mc30 4231 只）：事件 H1 -30.49%/t=-0.95/换手 36.9x **vs** 日历周频 -49.33%/t=-1.90/45.4x——结构改善（亏损收窄 18.8pp、t 改善、换手降 19%）但仍为负。**框架机制有效，H1 示例参数被证伪。**

## 交付后变更（[change.md](../../docs/001-event-driven-rebalance/change.md)）

| 条目 | 日期 | 变更 | 状态 |
|---|---|---|---|
| C1 | 2026-09-13 | 回测引擎新增 `quarterly` 调仓档位：`backtest-factor --rebalance quarterly` 取每季度末交易日调仓，对既有 daily/weekly/monthly **零影响** | accepted（保留） |

- 落点：`tools/backtest_factor.py`（REBALANCE 元组 + `_rebalance_days` 季度分支）、`tools/cli.py`（choices）；验证 = 季度实测（同窗口月/季对照）+ 全量回归 OK。
- 实施背景：C1 实施于本需求立项前的频率 A/B 期间（用户要求回测「周级别以及季度级别」频率），用户确认保留。
- change.md 遗留项：代码评审轻微项 L10（`avg_cost_drag` 口径）、L13（文档计数/缩进风格）记录不改，不影响行为。

## 后续研究轮次（2026-09-13/14，idea_033/034，testing）

框架交付后的研究结论：**事件触发-持有形态整体难产正 alpha，日历周频重排才是稳健载体**——框架价值转向"池约束 × 日历重排"组合。

- [idea_033 箱体/震荡特征池 × 事件形态](../../lab/ideas/idea_033.json)：低吸高抛/顺势突破/下沿入场各形态在两窗口（短窗 2025-10~2026-09、长窗 2020-01~2026-08）均难产正 alpha；唯一长窗不亏的"突破+回踩确认"仅 +3.8%（t=-0.30 不显著）。"高波动=震荡"在此下跌窗口是接飞刀（-35.9%，t=-2.63 显著为负），非箱体。
- [idea_034 日历周频反转 + 涨幅≤200% 池约束](../../lab/ideas/idea_034.json)：日历 weekly 反转 Top10 长窗 +29.1%/y（t=3.04 显著）；叠加 fscore≥6+涨幅≤200% 短窗 +40.9%（t=1.17），但长窗反降 -2.0pp——涨幅过滤是**条件性增强**（仅震荡/拥挤瓦解期有效），round3 候选为 regime 条件过滤自适应开关。

## 边界与语义要点（防飞刀核心）

- **持仓掉出 universe 池（有数据）→ 强制清仓（reason=left_universe）**；持仓无数据（停牌/退市无行）→ 冻结不动（避免数据缺口抖动清仓）。
- **目标清空（全部 exit）→ 组合层下空候选清仓单**（只卖不买、现金入账），组合层 schema 零新增。
- 边界：无触发日持仓不动、NaN/空集跳过、涨停/停牌无法成交不伪造成交、max_positions 满时按 overflow 处理、exit 与 entry 同股同日先 exit 后按冷却判定重入。
- 事件驱动以**最小扩展**对接现有呈现：回测 run JSON 新增 `event`/`trigger_log`，信号卡 `dsl_rules` 三角色化（看板三槽映射），组合层复用 queue_strategy→settle（C1 呈现层兼容、C3 实验室补链 idea_031/signal_034、C4 quarterly 档位）。

## 相关

- [动量与反转线（策略 Wiki）](../../.wiki/threads/thread-momentum-reversal.md)（本框架首用于短期反转，悬账：换手与飞刀）
- [回测工具与实验室写路径](topic-tools-backtest.md)（事件 DSL 经 backtest/factor_signal.py 共享实现）
- [组合台账与受控写入](topic-portfolio-book.md)（事件触发 → queue_strategy → settle）

## 来源

[docs/001-event-driven-rebalance/intent.md](../../docs/001-event-driven-rebalance/intent.md) · [spec.md](../../docs/001-event-driven-rebalance/spec.md) · [plan.md](../../docs/001-event-driven-rebalance/plan.md) · [change.md](../../docs/001-event-driven-rebalance/change.md)
