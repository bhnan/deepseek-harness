---
{"id":"principle-size-dominance-orthogonality","type":"principle","title":"市值主导：新因子必须过市值正交检验","aliases":["小盘主导","正交纪律"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-04","sources":[{"path":"lab/conclusions/concl_038.json","sha256":"953f8b324ae0b3b2409d22edc6ffea674f1578b6cde50b26f76bf695ee03f7a7"},{"path":"lab/conclusions/concl_033.json","sha256":"4aac03eb2b9f08ab97f5a3d01749268df4290597a02e2d92461df4e6c3e7150f"}],"relations":[{"type":"verified_by","target":"lesson-attribution-before-conclusion"},{"type":"related","target":"thread-small-cap-size"},{"type":"implements","target":"principle-attribution-discipline"}]}
---

# 市值主导：新因子必须过市值正交检验

## 规律陈述

B1 池内**市值是最强的横截面排序键**（纯小盘 Top10 年化超额 +84%，t=4.89；六配置 t 全部 >4.3），强到足以「伪造」其他因子的显著超额——idea_026 的「估值效应」、idea_030 的「困境反转」先后被证明是小盘溢价的子集或噪声版本。因此：**任何新因子的显著超额，在排除市值暴露之前不承认其独立性**。

## 适用条件

- B1 池及类似中小盘池的横截面因子验证
- 尤其适用于：头部天然偏向小票的排序（asc 排估值/亏损/超跌/低流动性类指标）

## 失效模式

- 正交检验会「洗掉」真实但与小盘共线的弱效应——洗掉后要区分「无独立增量」与「无价值」：亏损池内小盘（63.92%）作为 idea_014 的子策略仍有工程价值（concl_039），只是不是独立假设
- 全市场池下小盘溢价本身需重估（B1 池豁免决策见 [lesson-b1-pool-survivorship](../lessons/lesson-b1-pool-survivorship.md)）

## 佐证

[lesson-attribution-before-conclusion](../lessons/lesson-attribution-before-conclusion.md)（完整事故链）、[concl_038](../../lab/conclusions/concl_038.json)（对照实验：市值 90.25% ≫ 亏损深度 28.06%；市值键 63.92% ≫ 亏损键 28.06%）

## 对新 idea 的启发

1. 标准动作：新因子回测 → 池内市值分层复测 → 「市值层内排序增量」才是因子的真实贡献。
2. 复合因子设计（小盘+X）先测 X 的增量再合并，避免把市值收益记在 X 头上。
3. 与反转正交同理（反转是第二强的已验证键）——双正交通过再谈独立 alpha。

## 来源

[concl_038](../../lab/conclusions/concl_038.json) / [concl_033](../../lab/conclusions/concl_033.json) / [concl_039](../../lab/conclusions/concl_039.json)
