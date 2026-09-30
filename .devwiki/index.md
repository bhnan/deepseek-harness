# Wiki index

按目录的页面总清单（细节与关系走 [overview 地图](overview.md)）。本 Wiki 只收**项目开发知识**；量化策略知识见策略 Wiki [.wiki](../.wiki/index.md)。

## topics/ 交付记录（docs/ 需求链消化）

- [仓库架构与运行（三层 + 目录导览）](topics/topic-repo-architecture.md)——管道 → lab 生命周期 → 消费端的整体分层（README.md）
- [数据访问接口层（tools CLI）](topics/topic-tools-data-access.md)——只读取数层，层 1/2/3 统一口径（docs/data-access）
- [回测工具化与实验室写路径](topics/topic-tools-backtest.md)——backtest-factor / lab-sync / lineage（docs/backtest-tools）
- [组合台账与受控写入](topics/topic-portfolio-book.md)——PortfolioBook 生命周期（docs/plans）
- [事件/阈值驱动调仓框架](topics/topic-event-driven-rebalance.md)——universe/entry/exit 三角色事件 DSL（docs/001-event-driven-rebalance）

## concepts/ 开发约定

- [docs/ 需求链组织约定（intent → spec → plan → change）](concepts/concept-docs-requirement-chain.md)——需求目录/变更记录/引用路径三条硬约定（docs/README.md）

## entities/ 模块知识

- [交易看板插件（trading-dashboard）](entities/entity-trading-dashboard-plugin.md)——8 页签只读看板 + 三层接线与改动生效规则（AGENTS.md）

## 开发约定（external）

- 需求文档组织：`docs/` 按需求分目录（intent → spec → plan → change，[docs/README.md](../docs/README.md)），跨需求引用写全路径
- 插件三层接线与改动生效规则：见仓库根 [AGENTS.md](../AGENTS.md)（本库已消化为 [看板插件页](entities/entity-trading-dashboard-plugin.md)）
- 策略侧怎么用这些工具：策略 Wiki [Agent 工作流](../.wiki/topics/topic-agent-workflows.md)

## 阅读路径建议

- 新接手的开发 Agent：[purpose](purpose.md) → [overview 地图](overview.md) → 对应需求 topic 页 → docs/ 原始需求链
- 改某模块前：查该模块 topic 页「边界」小节 + [AGENTS.md](../AGENTS.md) 的生效规则
- 想确认「某能力交付没有」：先扫 topics/ 清单，再进对应页看验收/状态
