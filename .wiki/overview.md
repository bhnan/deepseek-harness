# Overview — 策略知识网络地图

本页是整张网络的入口。读法：先看「一眼总览」，再按需求进入三个视图，最后落到页面。

## 一眼总览

截至 2026-09-16：**59 条结论（13 validated / 26 rejected / 18 inconclusive / 1 partially_validated / 1 空文件不可读）蒸馏为 6 条主线、13 个策略锚点（10 在役，含 09-14 注册的 M4 与 09-16 注册的 3 个 B1 限定策略）、11 条教训、6 条规律、2 个开放种子、1 个外部候选池页**。docs/ 侧：QuantML 无训练方法评估已消化为候选池页（B 级 8 项已测 6 项，3 个策略落地注册）；4 个工具/交付 topic 页已移入独立开发 Wiki（[.devwiki](../.devwiki/index.md)）。

一句话版本：**A 股 B1 池当前已验证的三个强效应是「小盘溢价」（t>4.3 六配置，长期持有有效、短期 regime 主导）、「短期反转（周频，质量过滤增强）」（t=2.2~3.4，但仅限 B1 池——全市场推广 2026-09-13 已被证伪）与「隔夜动量 5 日」（长窗 t=3.67，B1 限定，2026-09-16 注册）**；长窗动量全家族、纯估值/质量单因子、板块资金流延续、缩量/量价增强类全部被否；在役的风格轮动策略群证据最薄（verdict 全部 pending）。

## 视图一：策略谱系与状态

```
factor-small-cap-pure (Top20, 85.2%, t=5.32) ──变体──> factor-small-cap-top10 (Top10, 90.3%, t=4.89)
        │                                        └──变体──> factor-small-cap-fscore4 (fscore≥4, 83.3%, t=5.24)
        │                                                母假设 idea_014 validated（2026-09-04 定案）
factor-fscore-reversal (FSCORE≥6×反转5d 周频, 32.5%, t=3.38) ── 母假设 idea_025 validated
        └──⚠️ 2026-09-13 全市场证伪：B1 +33% / 全市场 -38% / 剔除微盘 -49% ──> 仅限 B1 池
event-m4-volume-price（M4 量价配合）── 2026-09-14 注册 validated（长窗 t=2.82）──> 事件载体首个 validated 应用
strategy_001 20日动量演示 ──rejected(-63%)──> 拉开动量七连败
factor-pe-ttm-value (PE_TTM) ──勘误──> rejected + 注销 ──归因──> 其超额实为小盘暴露
style-rotation-emerging-leader-v3 / pair-discovery v2 ──在役扫描但 verdict=pending（证据薄）
style-rotation-semiconductor-to-healthcare ──未注册观察件
factor-overnight-return-5d（隔夜 MIF, 长窗 t=3.67, **validated**）──2026-09-16 注册，B1 限定
factor-acf-shortmid（ACF 短中窗, 长窗 t=2.36, testing）──2026-09-16 注册，B1 限定
factor-ma60-lowvol（MA60×低量能, 长窗 t=2.10, testing）──2026-09-16 注册，B1 限定
        （QuantML 候选池首批闭环：B1 长窗显著 + 样本外稳健 + 全市场证伪 → [候选池页](topics/topic-quantml-trainingfree-candidates.md)）
```

锚点页：[strategies/ 目录](index.md) 逐页链接 10 个策略。

## 视图二：失败模式聚类（教训层）

| 失败模式 | 教训页 | 命中的已死方向 |
|---|---|---|
| 动量家族系统性无效 | [动量七连败](lessons/lesson-momentum-family-failed.md) | 普涨延续/板块/52周高点/6M/残差（含行业中性重测）/时序/一致性 |
| 归因不净（伪装效应） | [归因不净误判链](lessons/lesson-attribution-before-conclusion.md) | PE 估值效应、亏损股困境反转、**Amihud 非流动性=小盘通道（2026-09-15）** |
| 过滤器负增量 | [量比过滤与复现纪律](lessons/lesson-volume-filter-no-increment.md) | 缩量下跌反弹、量比增强 |
| 显著但不可执行 | [当日防御效应](lessons/lesson-significant-but-untradeable.md) | 银行↔科技跷跷板（当日腿） |
| 资金集中≠动量 | [集中度教训](lessons/lesson-concentration-not-momentum.md) | 板块动量追高 |
| 频率错配 | [反转频率敏感](lessons/lesson-reversal-needs-frequency.md) | 月频反转 |
| 窗口敏感未仲裁 | [区间敏感性](lessons/lesson-window-sensitivity.md) | 缩量上涨（悬案）+ 小盘短窗口噪音（2026-09-13） |
| 池子边界 | [B1 池生存偏差](lessons/lesson-b1-pool-survivorship.md) | 所有跨池外推；**FSCORE+反转全市场证伪（2026-09-13）** |

正面经验：[资金流相对量口径](lessons/lesson-fundflow-relative-basis.md)（成功）、[质量过滤器](lessons/lesson-quality-as-filter.md)、[防守因子回撤价值](lessons/lesson-defensive-factors-value.md)（两面）。

## 视图三：有效成分复用图（规律层 → 种子区）

```
已验证成分                          未试组合（种子）
─────────────                      ─────────────
小盘溢价 (t>4.3) ──────┐
短期反转 (t=2.2~3.4) ──┼─ 已复合 → factor-fscore-reversal ✓
质量过滤器 (fscore) ───┘        └─ 提议中 → [FSCORE+反转+低波三重复合](seeds/seed-fscore-reversal-lowvol-combo.md)（进攻×防守）
放量下跌象限证据 (+100bp, 全期口径) ── 提议中 → [放量下跌反弹](seeds/seed-heavy-volume-down-bounce.md)（需先仲裁区间分歧）
ETF 双动量 (Sharpe 0.44, 未走完生命周期) ── 候选：板块落地的唯一正证据资产
小盘+反转复合 ── 候选（前置：先清反转的市值正交账）
隔夜动量（validated, 与长窗动量/反转低相关）── 低相关组合的新成分（候选池页）
协整配对（Sharpe 1.41/回撤 -7.0%, partially_validated）── 低回撤高夏普通道候选（未注册）
```

规律页（新 idea 的依据层）：[反转主导](principles/principle-reversal-over-momentum.md) · [市值正交纪律](principles/principle-size-dominance-orthogonality.md) · [先归因后下结论](principles/principle-attribution-discipline.md) · [质量过滤器](principles/principle-quality-as-filter.md) · [可执行性优先](principles/principle-execution-feasibility-first.md) · [B1 池边界](principles/principle-b1-pool-boundary.md)

## 主线入口

1. [小市值/规模因子线](threads/thread-small-cap-size.md) —— 最强已验证效应 + 归因事故链
2. [动量与反转线](threads/thread-momentum-reversal.md) —— 证据最对称的对照结构
3. [估值与基本面质量线](threads/thread-value-quality.md) —— 单因子全军覆没 + 过滤器价值
4. [板块轮动与资金流线](threads/thread-sector-fundflow.md) —— 四连败 + 三条方法论沉淀
5. [风格轮动与在役策略线](threads/thread-style-rotation.md) —— 证据薄区，最需补验证
6. [方法论与护栏线](threads/thread-methodology.md) —— 五次事故 → 软规则清单

## 新 idea 起点路线

- 想提新 idea → [Agent 工作流 B](topics/topic-agent-workflows.md) → 三面检索 → 落 [seeds/](seeds/seed-fscore-reversal-lowvol-combo.md)
- 要验证/回写 → [Agent 工作流 A](topics/topic-agent-workflows.md)
- 只想快速查「某个想法死过没有」 → 视图二失败模式表 → 命中则读对应教训页的「可迁移规则」

## 机制页与候选池（docs/ 消化）

- 机制：[美债传导与利率方向](topics/topic-market-mechanics-rates.md)（五通道 + 加息/降息对照 + AI 高估值现状）
- 候选池：[无训练量化方法候选池（QuantML 评估）](topics/topic-quantml-trainingfree-candidates.md)（A/B/C/D 分级 + 六条元规律 + 候选落地总账：B 级 8 项已测 6 项）
- 证据档案：[评估记录对账档案（eval↔run 审计）](topics/topic-eval-run-ledger.md)（12 份 evaluations ↔ 实验 ↔ 结论对账；run 快照记录事故审计：exp_005/008/009/011 口径漂移与 run id 撞号）

> 工具与交付记录（数据访问 / 回测工具与 lab-sync / 组合台账 / 事件驱动调仓框架）已移入独立开发 Wiki：[.devwiki](../.devwiki/index.md)。
