---
{"id":"principle-attribution-discipline","type":"principle","title":"先归因后下结论：显著超额必须先回答「来自什么成分」","aliases":["归因纪律"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-12","sources":[{"path":"lab/conclusions/concl_037.json","sha256":"50569a2ca9809ca0dab693607adac0bdcf9ec175423b92978746b62235b37d7d"},{"path":"lab/conclusions/concl_041.json","sha256":"d3b4baa60cd8e4f856f30c0dff82a3fe3a7697e26d39806ac33a057e6879f49e"},{"path":"lab/conclusions/concl_007.json","sha256":"a36d407dc737ab2912f484c9e45e63ede96b2433d5dd7bedab9a9cd9fb5141f2"}],"relations":[{"type":"verified_by","target":"lesson-attribution-before-conclusion"},{"type":"verified_by","target":"lesson-volume-filter-no-increment"},{"type":"verified_by","target":"lesson-fundflow-relative-basis"},{"type":"implements","target":"principle-size-dominance-orthogonality"},{"type":"related","target":"thread-methodology"}]}
---

# 先归因后下结论：显著超额必须先回答「来自什么成分」

## 规律陈述

仓库三次「显著结果翻车」（估值→亏损股、t=17.65 假象、绝对量资金流伪信号）共享同一根因：**在解释超额的成分被识别之前，「效应成立」的表述就出了门**。归因纪律不是事后补充，是裁决的前置门槛。

## 适用条件（四类必须归因的信号）

1. **多头端成分**：asc 排序遇上可负指标（PE/ROA/增长）——头部是谁？（concl_037 的教训）
2. **统计口径**：横截面分组统计必须处理重叠窗口/截面相关，t>10 先怀疑假象（concl_041 的教训）
3. **信号纯度**：流量/份额类信号剔除系统成分（大盘/风格），双口径对照（concl_007 的教训）
4. **因子正交**：对市值（第一强键）与反转（第二强键）正交后剩余增量才是独立 alpha（concl_038 的教训）

## 失效模式

- 过度归因会拖慢节奏：效应量级极大（小盘 t=5.32）且机制先验清晰时，成分检查可以与结论同批并行而非串行阻塞
- 归因链条本身会出错（concl_004 误标「当日防御为近期现象」，被 concl_005 更正）——归因结论同样需要复现资格

## 佐证

[lesson-attribution-before-conclusion](../lessons/lesson-attribution-before-conclusion.md)（主案例）、[lesson-volume-filter-no-increment](../lessons/lesson-volume-filter-no-increment.md)（统计假象层）、[lesson-fundflow-relative-basis](../lessons/lesson-fundflow-relative-basis.md)（口径层）

## 对新 idea 的启发

1. 回测设计阶段就把归因实验排进计划（多头端成分表、市值/反转正交、口径对照），而不是出结果后补。
2. 结论文案模板：「超额 X%（t=Y）；成分归因：…；正交后剩余：…」——缺归因段的结论不允许写 validated。
3. 增强型假设（给已验证因子加过滤/条件）必须同参对照，增量归因到新增条件本身。

## 来源

[concl_037](../../lab/conclusions/concl_037.json) / [concl_038](../../lab/conclusions/concl_038.json) / [concl_041](../../lab/conclusions/concl_041.json) / [concl_007](../../lab/conclusions/concl_007.json)
