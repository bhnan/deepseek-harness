---
{"id":"lesson-attribution-before-conclusion","type":"lesson","title":"归因不净酿成误判链：估值→亏损股→小盘","aliases":["估值误判","归因教训"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-04","outcome":"failure","sources":[{"path":"lab/ideas/idea_026.json","sha256":"3c4207b5612af864ec4dbdeb465934169606ca35fa0dab8d58c8b9420f8c6062"},{"path":"lab/conclusions/concl_037.json","sha256":"50569a2ca9809ca0dab693607adac0bdcf9ec175423b92978746b62235b37d7d"},{"path":"lab/conclusions/concl_038.json","sha256":"953f8b324ae0b3b2409d22edc6ffea674f1578b6cde50b26f76bf695ee03f7a7"},{"path":"lab/conclusions/concl_015.json","sha256":"8d0ec04f3d4308572915a6472810ea1c9a7307cd1bd38f1c64092f1251e073c9"},{"path":"lab/strategies/index.json","sha256":"5575741caeba953f4b2b0265a4382d7527adece322bb8573ee55cab8895c54df"}],"relations":[{"type":"describes","target":"strategy-factor-pe-ttm-value"},{"type":"related","target":"thread-value-quality"},{"type":"related","target":"thread-small-cap-size"},{"type":"verified_by","target":"principle-attribution-discipline"}]}
---

# 归因不净酿成误判链：估值→亏损股→小盘

## 教训一句话

一次「validated」走完了策略注册、进了信号扫描，5 天后被四向对照推翻：PE_TTM asc 的显著超额 100% 来自负 PE 亏损股——**显著≠机制成立，没有成分归因的裁决都是未决裁决**。

## 上游证据（完整事故链）

```
concl_015: PE_TTM asc 28.30%/t=2.77 → 裁决「估值效应 validated」→ factor-pe-ttm-value 注册
concl_037: 复验发现 order 标注与叙述不一致；四向对照（asc/desc/PE>0/PE<0）→
           限定 PE<0 结果分毫不差 → 超额 100% 来自亏损股 → idea_026 勘误改判 rejected
concl_038: 正交性检验 → 亏损池内有效排序键是市值（63.92% vs 亏损深度 28.06% vs 纯小盘 90.25%）
           → 剥离子假设 idea_030（困境反转）archived 并入 idea_014
strategies/index: 2026-09-04 注销 factor-pe-ttm-value，停扫停用，组合关闭
```

## 归因

- 直接原因：asc 排序在无过滤时头部必然是负 PE 股，而「低估值」的叙事掩盖了这一点——**排序方向 + 未过滤 + 表面叙事 = 三重混杂**
- 流程原因：concl_015 裁决时未做多头端成分检查；`validated` 词触发了策略注册，误判沿生命周期被放大
- 幸运点：样本外更强（+27.2%）让误判「不像过拟合」，反而更难察觉——若非勘误，会带着错误机制继续运行

## 下游影响

- [factor-pe-ttm-value](../strategies/strategy-factor-pe-ttm-value.md) 注销（唯一一个在役被勘误注销的策略）
- 产出正资产：小盘溢价 Top10 单调性证据（90.25%）、亏损池内小盘变体验证（concl_039）、以及 [principle-attribution-discipline](../principles/principle-attribution-discipline.md)
- idea_006（价值因子）获得「B1 池最终答案」级的复核记录（exp_014 精确复现）

## 可迁移规则（下次怎么做）

1. 任何「显著超额」裁决前两问：多头端实际买到了什么？对市值/反转正交后还剩多少？
2. 排序类因子必须声明过滤条件对头部成分的影响（尤其 asc 排序遇上可负指标：PE/ROA/增长）。
3. 结论叙述与 run 配置参数（order 等）交叉核对——本次事故的最初线索就是标注不一致。

## 相关

[principle-attribution-discipline](../principles/principle-attribution-discipline.md) · [估值质量线](../threads/thread-value-quality.md) · [小市值线](../threads/thread-small-cap-size.md)

## 来源

[idea_026 勘误记录](../../lab/ideas/idea_026.json) / [concl_015 初始 validated 裁决](../../lab/conclusions/concl_015.json) / [concl_037](../../lab/conclusions/concl_037.json) / [concl_038](../../lab/conclusions/concl_038.json) / [strategies/index.json 注销流水](../../lab/strategies/index.json)
