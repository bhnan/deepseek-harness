---
{"id":"seed-fscore-reversal-lowvol-combo","type":"seed","title":"FSCORE+反转+低波三重复合（进攻×防守）","aliases":["三因子复合"],"status":"proposed","freshness":"unknown","verified_at":null,"decision":"open","sources":[{"path":"lab/conclusions/concl_016.json","sha256":"3be466e745d2a6b25880d9498791524af8bd1c231ffeec49c07b872dfabb4d81"},{"path":"lab/conclusions/concl_020.json","sha256":"93906d946251da223d59f6569612036f3f526f440393f63a05d5dc1164f640e4"},{"path":"lab/conclusions/concl_029.json","sha256":"b675de59ce5f89560915676c5da9631c5104e1c1e1a2f5ce3c6a0cc3d701c64d"}],"relations":[{"type":"related","target":"principle-quality-as-filter"},{"type":"related","target":"principle-reversal-over-momentum"},{"type":"related","target":"lesson-defensive-factors-value"},{"type":"related","target":"lesson-reversal-needs-frequency"},{"type":"related","target":"thread-momentum-reversal"},{"type":"related","target":"thread-value-quality"}]}
---

# FSCORE+反转+低波三重复合（进攻×防守）

## 想法陈述

在 [factor-fscore-reversal](../strategies/strategy-factor-fscore-reversal.md)（FSCORE≥6 × 5日反转，周频）基础上叠加低波动条件——「好公司 + 跌多了 + 跌得安静」。机制猜想：低波子集的超跌更可能是流动性/情绪出清而非基本面恐慌，反弹质量更高；低波成分同时把组合回撤进一步压低（低波单独回撤 21% vs 基准 42%）。

## Wiki 依据

- **支持面**：
  - 反转成立且需高频（[principle-reversal-over-momentum](../principles/principle-reversal-over-momentum.md)、[lesson-reversal-needs-frequency](../lessons/lesson-reversal-needs-frequency.md)）——母策略 t=3.38
  - 质量作过滤器有真实增量（[principle-quality-as-filter](../principles/principle-quality-as-filter.md)）——本 seed 是同一模式的第二次应用
  - 低波回撤优势两次独立复测（[concl_020](../../lab/conclusions/concl_020.json)/[concl_029](../../lab/conclusions/concl_029.json)：回撤 20~21%）
- **风险面**：
  - **过滤器叠加的历史胜率并不好**：量比<0.8 过滤把显著策略劣化成不显著（[lesson-volume-filter-no-increment](../lessons/lesson-volume-filter-no-increment.md)）——低波过滤必须先证明增量
  - 过滤过强牺牲收益（fscore6 版 85→70%，concl_035）；三重过滤后池子可能过窄、周频空集风险
  - 母策略自身的未清账（市值正交、成本标定）会原样继承
- **差异面**：与量比过滤失败案例的本质区别——低波与反转是**正交维度**（波动率 vs 短期收益），而量比与跌幅同源（量价家族）；低波有独立两次复测的防守证据，量比没有

## 初步可行性评估

**有条件可行（置信度：中）**。最大风险：三重过滤后剩余池太小，周频调仓时时常空集/高换手；以及低波条件把「V 型急跌反弹」的主力票排除——急跌本身就是高波事件，低波过滤可能与反转信号天然冲突。**这个机制冲突是立项前必须先想清楚的一点**：或者把低波从硬过滤改成排序副键（软性），或者接受这是一次可能失败的机制检验。

## 演进建议

1. 第一步（零回测）：用历史数据统计「fscore≥6 ∩ r5 跌幅 Top50 ∩ vol20 最低三分位」的交集规模与重叠度——池子 <20 只则直接降级为排序副键方案。
2. 第二步：三臂同参对照（A=纯反转 / B=FSCORE+反转 / C=B+低波副键排序），C≥B 才算增量——照搬 concl_041 的对照框架。
3. 护栏：全矩阵全报、周频、成本敏感性 ±10/20/30bp；同时给 B 臂补市值正交（顺手清母策略的账）。
4. 决断点：C 臂回撤改善 ≥5pp 且 t 不降 → promoted；否则归档并把结果写进 [lesson-quality-as-filter](../lessons/lesson-quality-as-filter.md) 的失效模式。

## 决议

open（2026-09-12 建档，等待讨论）

## 来源

依据链见 Wiki 依据各链接；母策略证据 [concl_016](../../lab/conclusions/concl_016.json)、低波证据 [concl_020](../../lab/conclusions/concl_020.json)/[concl_029](../../lab/conclusions/concl_029.json)
