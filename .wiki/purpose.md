# Wiki purpose

本 Wiki 是 A 股量化研究仓库（trading）的**策略知识网络**：把 `lab/` 生命周期对象（Idea → Signal → Experiment → Run → Evaluation → Conclusion）中沉淀的策略、成功/失败经验、跨策略规律，组织成**以关系为主体的可检索知识库**。来源辖区只有 `lab/` + `README.md`——开发侧文档归独立开发 Wiki [.devwiki](../.devwiki/index.md)。

核心主张：孤立的事实卡片没有价值——每条经验都要写明「从哪些证据来（上游）、改变了哪些后续决策（下游）」，Agent 提新 idea 时沿关系游走，才能避开已死路径、复用已验证成分。

## 目标读者与用途

- **Agent（主要读者）**：①提出新 idea 前，按「规律页 → 教训页 → 主线页」检索，做可行性初评并落种子页；②验证策略前，用失败模式清单做设计约束；③验证后，回写主线/教训/规律。
- **研究者（人类）**：沿主线叙事回顾策略谱系与裁决历史；在种子页参与可行性讨论。

## 范围

- 6 条研究主线（小市值/动量反转/估值质量/板块资金流/风格轮动/方法论）的完整叙事与裁决链。
- 全部 59 条结论（`lab/conclusions/`，13 validated / 26 rejected / 18 inconclusive / 1 partially_validated；`concl_011.json` 为空文件不可读不计）+ 已录入 idea 的蒸馏；signals/experiments/evaluations/tracking/configs 等过程性文件默认不逐条消化，仅在页面正文需要时链接。
- 13 个注册/曾注册策略（10 在役 + 3 退役/未注册）的锚点页，覆盖全部在役与退役注册条目。

## 排除范围

- 不复制原始数据与回测产物（`lab/backtests/`、`lab/runs/` 留在原处，正文用相对链接引用）。
- 不替代 `lab/` 写入：新 idea 仍录入 `lab/ideas/`，种子页 promoted 后回链 idea 编号。
- 不记录每日盘后行情/复盘（`data/`、看板的职责）。
- 不记录项目开发知识（tools/管道/看板/需求交付记录）——已移入独立开发 Wiki（[.devwiki](../.devwiki/index.md)）。

## 本 Wiki 应能回答的问题

1. 某类因子/轮动思路以前试过吗？结论、置信度、局限是什么？→ 主线页 + 教训页
2. 哪些失败模式反复出现？新想法命中了哪几条？→ 教训页聚类 + 规律页失效模式
3. 已验证策略的有效成分是什么？哪些组合还没试过？→ 规律页 + 主线页「未试方向」+ 种子区
4. 一个新 idea 从提出到裁决要走哪些步骤？→ [Agent 工作流](topics/topic-agent-workflows.md)
