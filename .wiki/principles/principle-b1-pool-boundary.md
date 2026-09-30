---
{"id":"principle-b1-pool-boundary","type":"principle","title":"B1 池结论边界：偏差声明与外推纪律","aliases":["池子边界"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-13","sources":[{"path":"lab/ideas/idea_014.json","sha256":"ef22ef4c96bc22e82adb0b2dce680a6ce66502e2dece216d21c69c01c801eedc"},{"path":"lab/conclusions/concl_033.json","sha256":"4aac03eb2b9f08ab97f5a3d01749268df4290597a02e2d92461df4e6c3e7150f"},{"path":"docs/trading analysis/2026-09-13_FSCORE短期反转策略验证总结.md","sha256":"a6df5a450ed08fb60fa87c4a82e757b7dee293ee553c27e53a13d569845d7467"}],"relations":[{"type":"verified_by","target":"lesson-b1-pool-survivorship"},{"type":"related","target":"thread-small-cap-size"},{"type":"related","target":"thread-methodology"},{"type":"related","target":"strategy-factor-fscore-reversal"}]}
---

# B1 池结论边界：偏差声明与外推纪律

## 规律陈述

本仓库全部 41 条结论中绝大多数以 B1 池（499 只现存股票，已滤 ST）为验证环境——**所有效应量级都被这个池子的生存偏差与风格暴露染色**。外推规则：B1 池结论默认只对 B1 池（及结构类似的中小盘域）负责；对外（全市场、大盘域、未来池子成分）引用时必须声明边界。

## 适用条件

- 引用任何 lab 结论做决策/对比/新 idea 依据时
- 受影响最大的结论类别：小盘类（正向夸大）、亏损/困境类（退市尾部未计）、窄样本类（缩量条件）

## 失效模式

- 偏差不是常数：全面注册制+退市执行收紧会系统性压缩「小票不死」的历史经验（concl_033/039 failure_conditions）
- 池子成分定期调整——「同一个 B1 池」在时间轴上不是同一个样本集；跨期比较结论时注意
- **池外失效可能不是"温和衰减"而是"彻底反向"**：2026-09-13 FSCORE+反转全市场证伪（B1 +33% → 全市场 -38% → 剔除微盘 -49%）说明精选池内的正 alpha 放进含垃圾的全市场可能直接转负——边界不是"降级使用"，而是"不能使用"（见 [lesson-b1-pool-survivorship](../lessons/lesson-b1-pool-survivorship.md)）

## 佐证

[lesson-b1-pool-survivorship](../lessons/lesson-b1-pool-survivorship.md)（含 2026-09-04 知情豁免决策记录）、[concl_041](../../lab/conclusions/concl_041.json)（对照实验有效的前提=同池同参）、[2026-09-13 全市场证伪](../../docs/trading%20analysis/2026-09-13_FSCORE短期反转策略验证总结.md)（池内/池外对照的直接反例）

## 对新 idea 的启发

1. 新 idea 的验证设计问卷：「B1 池结论对这个 idea 是支持还是只是同池偏差？」——跨池差异本身就是可验证假设（全市场复验）。
2. 引用结论时连边界一起引用：「小盘溢价 +84%（B1 池，生存偏差未除）」是完整引用；「小盘溢价 +84%」是失真引用。
3. 若新 idea 依赖「效应在池外成立」，先立项池外验证，再立项策略本身。
4. 对"跌幅/反弹"类（反转、超跌）idea，池外验证尤其不可省——池子过滤的不仅是微盘，还有跌停/退市飞刀。

## 来源

[idea_014 裁定记录](../../lab/ideas/idea_014.json) / [concl_033](../../lab/conclusions/concl_033.json) / [concl_037](../../lab/conclusions/concl_037.json) / [concl_039](../../lab/conclusions/concl_039.json) / [2026-09-13 全市场证伪](../../docs/trading%20analysis/2026-09-13_FSCORE短期反转策略验证总结.md)
