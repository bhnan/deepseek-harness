---
{"id":"topic-portfolio-book","type":"topic","title":"组合台账与受控写入（PortfolioBook）","aliases":["组合账本","portfolio book","composition"],"status":"implemented","freshness":"fresh","verified_at":"2026-09-15","sources":[{"path":"docs/plans/2026-09-01-composition-book-design.md","sha256":"8e34425fa6a4aa7f73020a97a34aa099dd789efa165a777ae8a675b8e08756eb"},{"path":"docs/plans/2026-09-01-composition-book-implementation.md","sha256":"0e364173c825b38ef7116b01002031a3778f5e63108b993504e1064a43a02e85"},{"path":"docs/backtest-tools/change.md","sha256":"2f980ee2bedadb2c7075e056a5f5f520e71c6709d6c2af0520c754f64267a07b"}],"relations":[{"type":"related","target":"topic-tools-backtest"},{"type":"related","target":"topic-tools-data-access"}]}
---

# 组合台账与受控写入（PortfolioBook）

## 一句话

用**一份可追溯的组合台账**统一策略信号、模拟盘、真实持仓、交易看板与 DSH 工具：`pipeline/portfolio_book.py`（PortfolioBook）是唯一拥有组合生命周期的模块（建仓/排队/结算/每日估值），每个组合一个 JSON 文件，策略信号排队 T+1 开盘成交；写入只经受控工具（创建类工具 + 生命周期 close/remove），读侧（看板/查询）只读台账。

## 是什么（交付记录摘要）

- 需求链：[design](../../docs/plans/2026-09-01-composition-book-design.md) → [implementation](../../docs/plans/2026-09-01-composition-book-implementation.md)（2026-09-01 计划，7 个 Task，含 Skill 文档与看板改造）。
- **组合文件结构**：`definition`（id/名称/类型/资金/仓位规则/定价规则/策略来源）、`pendingOrder`（信号日/候选/计划成交日）、`positions`（名称/代码/权重/数量/成交日/成本/当前估值）、`cash`、`transactions`（建仓与调仓成交记录）、`navHistory`（逐日组合净值 + 基准净值）。
- **类型**：`holding`（真实持仓，显式数量初始化，成本=指定 cost_date 收盘价）与 `simulation`（模拟盘，注入 1,000,000 元，等权全多头）。
- **成交规则（模拟盘）**：策略 T 日收盘产候选 → 保存 pending（成交日=下一交易日）→ 成交日用**今开**作成本价 → 目标金额=可投资资产/候选数 → 100 股一手向下取整、残差留现金 → 任一股票缺开盘价/代码无效/一手超目标 → **整笔失败不写部分状态**。策略因子分数只用于选股，不是资金权重，不做空头。
- **生命周期操作**：`create_manual`（手工持仓）/ `queue_strategy`（按策略信号排队）/ `settle`（结算待成交单）/ `mark_to_market`（每日估值 + 净值）。同一策略固定对应一个模拟盘，新信号替换 pending。
- **DSH 工具面**：`trading_create_composition`（显式真实持仓）、`trading_create_composition_from_strategy`（把已落盘策略信号转模拟盘，拒绝任意股票/权重）、`trading_signals`（只读信号查看）；生命周期工具 `trading_close_composition` / `trading_remove_composition`（close=冻结保留账本，remove=归档后删除，pending 存在时拒绝）。
- **后续演进**（见 [backtest-tools/change.md](../../docs/backtest-tools/change.md)）：CHG-002 生命周期工具注册、CHG-004 基准净值入账本、CHG-007 僵尸 pending 自愈（`_supersede_stale_pending`）、CHG-009 基准迟到自愈回填、CHG-010 账本逐日开/收净值 + 开收净值 K 线、CHG-011 信号详情用策略组合真实净值 K 线、CHG-012 回测净值通用导出。

## 边界（受控写入纪律）

- 写路径只经 `PortfolioBook` + 受控 DSH 工具，**禁止直接写组合 JSON**；所有写入先完整校验再原子替换。
- `pending` 不是持仓：信号 ≠ 成交，看板明确区分状态（active / pending / near_stop 警示）。
- 每日管道与 DSH 工具都调用 `PortfolioBook`，不允许各自计算数量/成本/净值。

## 相关

- [回测工具与实验室写路径](topic-tools-backtest.md)（信号 → 组合的上一环）
- [数据访问接口层](topic-tools-data-access.md)（universe 集合统计消费组合成分）
- [Agent 工作流（策略 Wiki）](../../.wiki/topics/topic-agent-workflows.md)（策略 Wiki 工作流 A：组合回写责任）

## 来源

[docs/plans/2026-09-01-composition-book-design.md](../../docs/plans/2026-09-01-composition-book-design.md) · [2026-09-01-composition-book-implementation.md](../../docs/plans/2026-09-01-composition-book-implementation.md)
