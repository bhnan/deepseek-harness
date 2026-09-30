# Wiki index

按目录的页面总清单（细节与关系走 [overview 地图](overview.md)）。

## threads/ 主线叙事

- [小市值/规模因子线](threads/thread-small-cap-size.md)
- [动量与反转线](threads/thread-momentum-reversal.md)
- [估值与基本面质量线](threads/thread-value-quality.md)
- [板块轮动与资金流线](threads/thread-sector-fundflow.md)
- [风格轮动与在役策略线](threads/thread-style-rotation.md)
- [方法论与护栏线](threads/thread-methodology.md)

## strategies/ 策略锚点（在役 10 + 退役 3）

在役：[factor-small-cap-pure](strategies/strategy-factor-small-cap-pure.md) · [factor-small-cap-top10](strategies/strategy-factor-small-cap-top10.md) · [factor-small-cap-fscore4](strategies/strategy-factor-small-cap-fscore4.md) · [factor-fscore-reversal](strategies/strategy-factor-fscore-reversal.md) · [event-m4-volume-price](strategies/strategy-event-m4-volume-price.md) · [style-rotation-emerging-leader-v3](strategies/strategy-style-rotation-emerging-leader-v3.md) · [style-rotation-pair-discovery](strategies/strategy-style-rotation-pair-discovery.md) · [factor-overnight-return-5d](strategies/strategy-factor-overnight-return-5d.md) · [factor-acf-shortmid](strategies/strategy-factor-acf-shortmid.md) · [factor-ma60-lowvol](strategies/strategy-factor-ma60-lowvol.md)

> 后三个为 2026-09-16 注册的 **B1 限定策略**（QuantML 候选池首批闭环：隔夜 MIF validated / ACF 参数翻案 / MA60 趋势×低量能；详见 [候选池页](topics/topic-quantml-trainingfree-candidates.md)）

退役/未注册：[factor-pe-ttm-value（注销）](strategies/strategy-factor-pe-ttm-value.md) · [strategy_001 动量演示（退役）](strategies/strategy-momentum-demo-001.md) · [semi-to-health（未注册观察）](strategies/strategy-style-rotation-semi-to-health.md)

## lessons/ 教训聚类

失败：[动量七连败](lessons/lesson-momentum-family-failed.md) · [归因不净误判链](lessons/lesson-attribution-before-conclusion.md) · [量比过滤与复现纪律](lessons/lesson-volume-filter-no-increment.md) · [显著但不可执行](lessons/lesson-significant-but-untradeable.md) · [集中度≠动量](lessons/lesson-concentration-not-momentum.md)

两面：[反转频率敏感](lessons/lesson-reversal-needs-frequency.md) · [质量过滤器价值](lessons/lesson-quality-as-filter.md) · [防守因子回撤价值](lessons/lesson-defensive-factors-value.md) · [B1 池生存偏差](lessons/lesson-b1-pool-survivorship.md) · [区间敏感性](lessons/lesson-window-sensitivity.md)

成功：[资金流相对量口径](lessons/lesson-fundflow-relative-basis.md)

## principles/ 规律

[反转主导](principles/principle-reversal-over-momentum.md) · [市值正交纪律](principles/principle-size-dominance-orthogonality.md) · [先归因后下结论](principles/principle-attribution-discipline.md) · [质量过滤器](principles/principle-quality-as-filter.md) · [可执行性优先](principles/principle-execution-feasibility-first.md) · [B1 池边界](principles/principle-b1-pool-boundary.md)

## seeds/ 种子缓冲区

- [FSCORE+反转+低波三重复合](seeds/seed-fscore-reversal-lowvol-combo.md)（decision: open）
- [放量下跌反弹对照假设](seeds/seed-heavy-volume-down-bounce.md)（decision: open）

## topics/ 工作流与机制页

- [Agent 工作流：消化与可行性讨论](topics/topic-agent-workflows.md)（本 Wiki 的两条标准用法）
- [市场机制：美债传导与利率方向](topics/topic-market-mechanics-rates.md)（宏观机制；2026-09 复盘与 AI 展望消化）
- [无训练量化方法候选池（QuantML 评估）](topics/topic-quantml-trainingfree-candidates.md)（102 个无训练方法分级 + 六条元规律 + 候选落地总账；B 级 8 项已测 6 项）
- [评估记录对账档案（eval↔run 审计）](topics/topic-eval-run-ledger.md)（首批 12 份 evaluations 合并对账 + run 快照记录事故审计 + 空文件披露；2026-08-17~09-02）

> 开发侧知识（工具/管道/看板交付记录）已移入独立开发 Wiki：[.devwiki/](../.devwiki/index.md)；docs/ 需求链（`001-event-driven-rebalance`、`backtest-tools`、`data-access`、`plans/` 组合台账等）由 .devwiki 各 topic 页消化，本 Wiki 侧以 [工作流页](topics/topic-agent-workflows.md) 作委托指针。

## 阅读路径建议

- 新接手的 Agent：[purpose](purpose.md) → [overview 地图](overview.md) → 两条主线（小市值、动量反转）→ [工作流页](topics/topic-agent-workflows.md)
- 提新 idea 前：[工作流 B](topics/topic-agent-workflows.md) → 规律 6 页 → 教训「可迁移规则」清单 → 查重 strategies/
- 快速查证某结论出处：从教训/策略页 frontmatter 的 sources 指纹直达 lab 原始 JSON
- 要用仓库工具（取数/回测/组合/事件策略）或查交付记录：见开发 Wiki（[.devwiki/](../.devwiki/index.md)）；需求文档在 [docs/](../docs/README.md) 按需求分目录（intent → spec → plan → change）
