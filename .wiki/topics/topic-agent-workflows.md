---
{"id":"topic-agent-workflows","type":"topic","title":"Agent 工作流：消化与可行性讨论","aliases":["工作流","怎么用本wiki"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-18","sources":[{"path":"README.md","sha256":"d4e6211594080843929b68708e164d6655d64e3789747ba2a78839cb30eb4b66"},{"path":"lab/conclusions/concl_041.json","sha256":"d3b4baa60cd8e4f856f30c0dff82a3fe3a7697e26d39806ac33a057e6879f49e"},{"path":"docs/README.md","sha256":"69e537e1ac685ac17dd0dd2d85e6f83a1be6fc4f620ae974e48209d7850ee1d3"},{"path":"docs/001-event-driven-rebalance/change.md","sha256":"198e435f7c5ba337e4dab41771db35a2980639c66a51cf3303211185503e0378"},{"path":"docs/001-event-driven-rebalance/intent.md","sha256":"4458a6e1852cc400ffc01c8500e98462014dd8cbb39370d58b1ed65ee00571a1"},{"path":"docs/001-event-driven-rebalance/plan.md","sha256":"043447edc39968963b32ec7c209d5134dfd9d018054c23a32a78b41821298a2b"},{"path":"docs/001-event-driven-rebalance/spec.md","sha256":"a50c0a421a7fce81caf25161d55df0a7a1ee4b52ee01101ac593e4e1f8bafed3"},{"path":"docs/backtest-tools/change.md","sha256":"2f980ee2bedadb2c7075e056a5f5f520e71c6709d6c2af0520c754f64267a07b"},{"path":"docs/backtest-tools/intent.md","sha256":"e646572f2a3ffe12b1c961e0378d1f63666902fbe167b478e106f0e3ad584e3c"},{"path":"docs/backtest-tools/iter2-intent.md","sha256":"a40953744ad3457858c53b396709415127c8465b2e3b08af7c493b8119a9187f"},{"path":"docs/backtest-tools/iter2-plan.md","sha256":"b444ce0293140216ee39dbbcc08dac6a22492fdab107d2b1bb7cb7fc632b6fa1"},{"path":"docs/backtest-tools/iter2-spec.md","sha256":"23eeb77e93be2c37d122a494a654fbcdbf1a43dadc58cc934a9704ed1b748d27"},{"path":"docs/backtest-tools/plan.md","sha256":"543170dbb5818af449b5baee0f4c02d1f6066997f0a979cea70f61d9403e7b0f"},{"path":"docs/backtest-tools/spec.md","sha256":"08523bf879517c734ffd69ea4eb1f8ca3f6e205338f5d0028eba0ea25ec8c02e"},{"path":"docs/backtest-tools/t1-factor-gap.md","sha256":"40bac8bf255eb387709068cba902a7020c2a8a1a7bb67205430b0e0dfe849c45"},{"path":"docs/data-access/data-interfaces.md","sha256":"9269caa58251733960f589e5f0e82a6a3bac1fe7fc6daec0b17cf2490a80c37f"},{"path":"docs/data-access/intent.md","sha256":"50fe764fd115049ea5cd017a0c1ee9cae1ed1cc7108956bef8f68eddd45d82f8"},{"path":"docs/data-access/plan.md","sha256":"685c558b2cf773a58d7fc371cd1d0529bc2b7a555fd27094b9bba5efceaa0131"},{"path":"docs/data-access/spec.md","sha256":"279e85b58cbb01b4f6f8b7d906a33b619948b7d3df3e5cde2deced68cc4d77fe"},{"path":"docs/plans/2026-09-01-composition-book-design.md","sha256":"8e34425fa6a4aa7f73020a97a34aa099dd789efa165a777ae8a675b8e08756eb"},{"path":"docs/plans/2026-09-01-composition-book-implementation.md","sha256":"0e364173c825b38ef7116b01002031a3778f5e63108b993504e1064a43a02e85"}],"relations":[{"type":"related","target":"thread-methodology"},{"type":"related","target":"thread-small-cap-size"},{"type":"related","target":"principle-attribution-discipline"},{"type":"related","target":"principle-execution-feasibility-first"},{"type":"related","target":"topic-market-mechanics-rates"}]}
---

# Agent 工作流：消化与可行性讨论

本 Wiki 的两条标准用法。共同前提：**lab 是唯一事实源**——Wiki 页面是导航层与蒸馏层，冲突时以 lab 为准。

## 开发侧知识（已移出本 Wiki）

仓库工具/管道/看板的**交付记录已移入独立开发 Wiki**（[.devwiki/](../../.devwiki/index.md)），本页只保留策略侧工作流 A/B。docs/ 需求链（intent → spec → plan → change）的消化归属如下——查某需求直接进对应 .devwiki 页：

| docs/ 源目录 | 本 Wiki 侧归属 | 内容消化页（.devwiki） |
|---|---|---|
| `docs/001-event-driven-rebalance/`（intent/spec/plan/change） | 委托（指针） | [事件/阈值驱动调仓框架](../../.devwiki/topics/topic-event-driven-rebalance.md) |
| `docs/backtest-tools/`（intent/spec/plan/change/t1-factor-gap/iter2-intent/iter2-spec/iter2-plan） | 委托（指针） | [回测工具化与实验室写路径](../../.devwiki/topics/topic-tools-backtest.md) |
| `docs/data-access/`（intent/plan/spec/data-interfaces） | 委托（指针） | [数据访问接口层](../../.devwiki/topics/topic-tools-data-access.md) |
| `docs/plans/2026-09-01-composition-book-design/implementation.md`（组合台账） | 委托（指针） | [组合台账与受控写入](../../.devwiki/topics/topic-portfolio-book.md) |

- 执行工作流 A/B 时要用仓库工具（取数/回测/组合/事件调仓）→ 见 [开发 Wiki topics/](../../.devwiki/index.md)
- `docs/001-event-driven-rebalance/change.md` 最近变更（2026-09-18 sync 核对）：新增 **C1 — 回测引擎 `quarterly` 调仓档位**（`backtest-factor --rebalance quarterly`，对 daily/weekly/monthly 零影响，已接受）。策略侧无动作，交付细节消化在开发 Wiki 对应页
- 需求文档组织约定：`docs/` 按需求分目录（intent → spec → plan → change 链，[docs/README.md](../../docs/README.md)），跨需求引用写全路径；源内容只读，改需求走 ai-native-sdlc 的 change.md 流程
- 量化机制背景（美债/利率）仍在本 Wiki：[topic-market-mechanics-rates](topic-market-mechanics-rates.md)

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
