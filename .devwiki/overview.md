# Overview — 项目开发知识地图

本页是开发侧知识网络的入口。**与策略 Wiki 的分工**：量化研究（lab/、策略/教训/规律）在 [.wiki](../.wiki/index.md)；本库只收 tools / backtest / pipeline / 看板等开发交付与约定。

## 一眼总览

截至 2026-09-30：**7 页**——5 个交付/架构页（仓库架构 / 数据访问 tools / 回测工具化 / 组合台账 / 事件调仓框架）、1 个开发约定页（[docs 需求链组织](concepts/concept-docs-requirement-chain.md)）、1 个模块实体页（[交易看板插件](entities/entity-trading-dashboard-plugin.md)）；全部 `status: implemented`，来源均为仓库内文档（`docs/` 需求链 + `README.md` / `AGENTS.md`）。

**来源归属边界**：本库只绑**开发侧文档**——`docs/` 需求链（含 `docs/README.md` 约定）与 `README.md` / `AGENTS.md`；`docs/trading analysis/**` 是研究侧文档（非 SDLC），不在本库辖区，已在 `config.json` 的 `exclude` 中显式排除，研究知识归策略 Wiki [.wiki](../.wiki/index.md)。

工具链关系（读 → 写 → 组合 → 事件）：

```
data-access（只读取数，层1/2/3）
      │
      ▼
tools-backtest（横截面回测 + lab-sync 写 lab/runs、evaluations；lineage 检索）
      │
      ▼
portfolio-book（信号排队 T+1 成交，组合台账唯一写路径）
      │
      ▼
event-driven-rebalance（universe/entry/exit 事件 DSL，接入回测/信号/组合三层）
```

## 交付状态

| 交付 | 需求链 | 状态 | 验收要点 |
|---|---|---|---|
| 仓库架构与运行 | README.md | implemented | 三层架构（管道 → lab 生命周期 → 消费端）+ 目录职责 + 落盘唯一路径 |
| 数据访问接口层 | docs/data-access | implemented | 只读红线 + 规范化唯一入口 + 聚合口径单点 |
| 回测工具化与实验室写路径 | docs/backtest-tools（+iter2） | implemented | 250 测试 OK、护栏全过、写路径 lab/runs+evaluations |
| 组合台账 PortfolioBook | docs/plans | implemented | 受控写入纪律、pending≠持仓 |
| 事件/阈值驱动调仓框架 | docs/001-event-driven-rebalance | implemented | 框架验收 250 测试 OK；H1 示例参数被证伪，M4 为其首个 validated 应用；交付后变更 C1 = quarterly 档位 |

> 每个交付的边界/下游影响见对应 topic 页；变更历史（CHG-001~012 等）以各需求 change.md 为准，页面只记 accepted 条目。

## 跨库边界

- 研究结论（如「事件载体取决于信号类型」「日历周频是稳健载体」）属策略 Wiki：事件框架页内以跨库链接指向 [strategy-event-m4-volume-price（策略 Wiki）](../.wiki/strategies/strategy-event-m4-volume-price.md) 与 [动量与反转线（策略 Wiki）](../.wiki/threads/thread-momentum-reversal.md)。
- 开发侧工具在策略侧的用法：策略 Wiki [Agent 工作流](../.wiki/topics/topic-agent-workflows.md)。
