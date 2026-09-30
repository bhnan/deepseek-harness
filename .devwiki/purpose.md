# Wiki purpose

本 Wiki 是 A 股量化研究仓库（trading）的**项目开发知识网络**：把 `docs/` 需求链（intent → spec → plan → change）与各模块（tools / backtest / pipeline / plugins / schemas / lifecycle）的交付记录、边界约定、消费关系，组织成可检索的开发知识库。**与策略知识分工：量化研究（lab/、策略/教训/规律）归 [.wiki](../.wiki/index.md)，本库只收开发侧知识。**

核心主张：交付记录是有生命周期的——每个页面都要写明「从哪个需求来（上游）、改了什么行为（交付）、约束了谁（下游消费方）」，Agent 开发新需求或改代码前沿关系游走，才能复用既有实现、不破坏既有消费方。

## 目标读者与用途

- **Agent（主要读者）**：①开发新需求前，查「某能力是否已交付、在哪个需求里、边界是什么」；②改模块前，查其消费方与受控写入红线；③写需求文档前，读 [docs/README.md](../docs/README.md) 的组织约定。
- **开发者（人类）**：沿需求链回顾交付历史与设计决策。

## 范围

- `docs/` 全部需求链的交付记录摘要（data-access / backtest-tools / 001-event-driven-rebalance / plans/ 等），含 change.md 的 accepted 变更。
- 模块实体知识（tools CLI、backtest 护栏、PortfolioBook、事件 DSL、看板/插件接线等）——按需以 entity/concept 页沉淀。
- 开发约定：受控写入纪律、护栏红线、`docs/` 需求文档组织方式、插件三层接线（见 [AGENTS.md](../AGENTS.md)）。

## 排除范围

- **量化研究知识**（lab/ 生命周期对象、策略/教训/规律/种子、交易分析文档）→ 策略 Wiki [.wiki](../.wiki/index.md)。本库 topic 页引用研究结论时用跨库相对链接，不复制研究正文。
- 不复制源码与原始数据（`tools/`、`pipeline/`、`data/` 留在原处，正文用相对链接引用）。
- 不记录每日盘后行情/复盘（`data/`、看板的职责）。

## 本 Wiki 应能回答的问题

1. 某能力（取数/回测/组合/事件调仓/看板）已交付吗？在哪个需求、验收如何？→ topic 页
2. 改某个模块会影响哪些消费方？写路径受什么约束？→ topic 页「边界」小节 + [AGENTS.md](../AGENTS.md)
3. 需求文档怎么组织、变更怎么记？→ [docs/README.md](../docs/README.md) 约定页
4. 量化策略侧怎么用这些工具？→ 跨库指到策略 Wiki 的 [Agent 工作流](../.wiki/topics/topic-agent-workflows.md)
