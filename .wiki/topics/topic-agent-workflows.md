---
{"id":"topic-agent-workflows","type":"topic","title":"Agent 工作流：消化与可行性讨论","aliases":["工作流","怎么用本wiki"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-18","sources":[{"path":"README.md","sha256":"d4e6211594080843929b68708e164d6655d64e3789747ba2a78839cb30eb4b66"},{"path":"lab/conclusions/concl_041.json","sha256":"d3b4baa60cd8e4f856f30c0dff82a3fe3a7697e26d39806ac33a057e6879f49e"}],"relations":[{"type":"related","target":"thread-methodology"},{"type":"related","target":"thread-small-cap-size"},{"type":"related","target":"principle-attribution-discipline"},{"type":"related","target":"principle-execution-feasibility-first"},{"type":"related","target":"thread-macro-crossasset"}]}
---

# Agent 工作流：消化与可行性讨论

本 Wiki 的两条标准用法。共同前提：**lab 是唯一事实源**——Wiki 页面是导航层与蒸馏层，冲突时以 lab 为准。

## 开发侧知识（已移出本 Wiki）

仓库工具/管道/看板的**交付记录**在独立开发 Wiki（[.devwiki/](../../.devwiki/index.md)）：仓库架构与运行、数据访问接口层（tools CLI）、回测工具化与实验室写路径、组合台账与受控写入、事件/阈值驱动调仓框架、交易看板插件。本 Wiki 只保留策略侧工作流 A/B，不复制开发侧正文。

- 执行工作流 A/B 时要用仓库工具（取数/回测/组合/事件调仓）→ 见 [开发 Wiki topics/](../../.devwiki/index.md)
- 量化机制背景（美债传导与利率方向，定性）→ 本 Wiki [宏观/跨资产信号线](../threads/thread-macro-crossasset.md) 的「宏观背景机制」节

## 工作流 A｜消化：验证一个策略的前后

**验证前（设计约束）：**

1. 打开对应 [主线页](../threads/thread-small-cap-size.md)，读「现状盘点」与「未试方向」——确认不与已裁决命题重复。
2. 过一遍六页规律（[principles/](../principles/principle-attribution-discipline.md)），把命中条目变成回测设计约束：
   - 市值/反转正交实验排进计划（[principle-size-dominance-orthogonality](../principles/principle-size-dominance-orthogonality.md)）
   - 声明信号可知时点与执行时点（[principle-execution-feasibility-first](../principles/principle-execution-feasibility-first.md)）
   - 流量/份额类信号用相对量口径（[principle-b1-pool-boundary](../principles/principle-b1-pool-boundary.md) 同页检查池子边界声明）
3. 扫 [教训页](../lessons/lesson-momentum-family-failed.md) 的「可迁移规则」清单，逐条自查。

**验证后（回写责任）：**

1. 新结论落盘（`lab/conclusions/`）→ 当天更新对应主线页时间线一行。
2. 裁决改变了什么：更新受影响的 [策略页](../strategies/strategy-factor-small-cap-pure.md)（verdict/在役状态）与 [教训页](../lessons/lesson-attribution-before-conclusion.md)（新证据或新失效模式）。
3. 规律被加强或被打破 → 更新规律页的佐证/失效模式。
4. `log.md` 追加一行（日期 + 一句话 + 触碰的页面）。
5. 若结论推翻了既有裁决：遵循 lab 惯例——结论不可变，新增补充结论仲裁，Wiki 两侧页面同时加 pointer（参照 [lesson-window-sensitivity](../lessons/lesson-window-sensitivity.md) 的悬案格式）。

## 工作流 B｜可行性讨论：冒出一个新想法时

1. **一句话陈述**想法与机制猜想（先不加数据）。
2. **Wiki 三面检索**（写进种子页前必须完成）：
   - 支持面：哪些规律/validated 成分支持？沿 [overview 地图](../overview.md) 从规律页出发
   - 风险面：命中哪些教训/失效模式？扫 lessons/ 全目录的「教训一句话」
   - 差异面：与七连败、量比家族、估值误判等已死方向的本质区别是什么？查对应策略页
3. **落种子页**（[seeds/](../seeds/seed-heavy-volume-down-bounce.md)，用模板）：五段齐全（陈述/依据/初评/演进建议/决议），frontmatter `decision: open`。
4. **演进建议必须给出**：第一步实验设计（对照臂、护栏、决断点）——参照两个现存种子的格式。
5. 人参与讨论后改 `decision`：
   - `promoted` → 录入 `lab/ideas/`（走正常生命周期），种子页回链 idea 编号，`status: accepted`
   - `parked` → 写明重启条件
   - `rejected` → 写明理由，**理由反哺**：若产生了新的可迁移认识，同时更新教训页/规律页
6. 种子 promoted 后的实验结论，按工作流 A 的「验证后」回写。

## 反模式（不要做）

- ❌ 直接在种子页写回测数字——数字属于 lab，种子页只链接
- ❌ 跳过差异面检索直接立项（七连败与量比家族都有「看起来不一样」的新瓶旧酒前科）
- ❌ 在 Wiki 页面里重算/改写 lab 的裁决词（validated/rejected 只能从结论文件来）
- ❌ 把「注册在役」当成「已验证」（[风格轮动线](../threads/thread-style-rotation.md) 的教训：verdict=pending 的策略没有证据地位）

## 来源

工作流本身是本 Wiki 的设计约定，无 lab 来源；证据规范见 [schema.md](../schema.md)、[purpose.md](../purpose.md)
