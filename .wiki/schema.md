# Wiki schema

页面类型与目录见 `config.json`（profile: research，6 类页面）。核心约定：**页面是节点，关系是主体**——每页正文必须写明上下游（证据从哪来、影响了什么决策），frontmatter 的 relations 供 Agent 机械遍历。

## 页面类型

| type | 目录 | 边界 | 正文强制小节 |
|---|---|---|---|
| `thread` | `threads/` | 一条研究主线的完整叙事（时间线 + 裁决链 + 未试方向）。主线的划分按因子/主题，不按策略。 | 演化时间线 / 现状盘点 / 未试方向 |
| `strategy` | `strategies/` | 一个注册/曾注册策略一页，对应 `lab/strategies/` 条目及其裁决链。 | 构成 / 证据 / 下游影响 |
| `lesson` | `lessons/` | 一类可迁移经验的**聚类页**（多条结论归并为一个模式，不逐条复述），frontmatter 自定义 `outcome`: success/failure/mixed。 | 上游证据 / 归因 / 下游影响 / 可迁移规则 |
| `principle` | `principles/` | 跨主线的元规律：陈述 + 适用条件 + 失效模式。是 idea 生成的主要依据（汇聚节点）。 | 陈述 / 适用条件 / 失效模式 / 佐证 / 启发 |
| `seed` | `seeds/` | 一个待讨论的新 idea（可行性讨论工作台）。frontmatter 自定义 `decision`: open/promoted/parked/rejected。 | Wiki 依据 / 初步可行性评估 / 演进建议 / 决议 |
| `topic` | `topics/` | 方法论与工作流（Agent 怎么用本 Wiki）。 | — |

## 状态与字段约定

- 允许 status（frontmatter 契约仅此六种）：proposed / accepted / implemented / released / superseded / unknown。本仓库映射：在役策略=`implemented`，已注销/退役=`superseded`，探索未注册=`proposed`，有证据的工作结论=`accepted`。
- **策略页一等字段 `verdict`**（对齐 lab 裁决词）：`validated` / `rejected` / `inconclusive` / `pending`（尚无结论）。status 回答「在不在役」，verdict 回答「研究裁决是什么」——被否决的策略靠 verdict 保持机器可检索，二者正交。
- **被否决即一等公民**：每个 verdict=rejected 的策略/假设页必须有「下游影响」小节，提炼教训并链接教训页；教训页以 `lesson → describes → strategy` 回链。拒绝不是终点，是教训的来源。
- `verified_at` 填**证据（结论）落盘日期**，不是页面撰写日期；无证据填 null。
- 教训页 `outcome`：success（成功经验）/ failure（失败教训）/ mixed。
- 种子页 `decision`：open（待讨论）/ promoted（已录入 lab/ideas）/ parked（暂缓）/ rejected（否决）。

## relations 惯用方向（只用标准六种）

- strategy → implements → principle（策略实现某规律）
- lesson → describes → strategy（教训来自某策略/某族尝试的经历）
- principle → verified_by → lesson（规律由教训佐证）
- strategy → supersedes / depends_on → strategy（版本迭代 / 组合依赖）
- thread → describes → strategy / lesson（主线串联节点）；lesson / principle → related → thread
- seed → related → principle / lesson / thread（种子的依据链）

## 与 lab 的一致性

- lab 是唯一事实源：`lab/conclusions/*.json` 的裁决与数字为准，Wiki 冲突时改 Wiki 并在 `log.md` 记一行。
- frontmatter `sources` 带 sha256 指纹，sync/validate 时用于检测源变化导致的页面过期。
- 正文引用 lab 文件用相对链接（如 `../../lab/conclusions/concl_009.json`）。
- 新结论落盘后的回写责任见 [Agent 工作流](topics/topic-agent-workflows.md)。
