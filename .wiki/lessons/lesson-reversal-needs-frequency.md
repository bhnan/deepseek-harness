---
{"id":"lesson-reversal-needs-frequency","type":"lesson","title":"反转效应的频率敏感：周频显著、月频消失","aliases":["反转频率"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-03","outcome":"mixed","sources":[{"path":"lab/conclusions/concl_019.json","sha256":"0ec89ed98ff772218454714064c60c395671455c7c388b93c5ad00289252f887"},{"path":"lab/conclusions/concl_031.json","sha256":"d4f634ad47bfe3df7c57115b598cc00e786cbc0774cb80923c9456c9cd4a4ebe"},{"path":"lab/conclusions/concl_016.json","sha256":"3be466e745d2a6b25880d9498791524af8bd1c231ffeec49c07b872dfabb4d81"}],"relations":[{"type":"describes","target":"strategy-factor-fscore-reversal"},{"type":"related","target":"thread-momentum-reversal"},{"type":"verified_by","target":"principle-reversal-over-momentum"}]}
---

# 反转效应的频率敏感：周频显著、月频消失

## 教训一句话

同一个 return(5) 反转因子，周频调仓超额 +20.6%（t=2.22）、月频只有 +10.6%（t=1.13，不显著）——**效应的「存在」和「可捕获」是两回事，调仓频率是反转策略的组成部件而非工程细节**。

## 上游证据

- [concl_019](../../lab/conclusions/concl_019.json)（exp_010，周频）：年化 26.85%、超额 +20.63%/年（t=2.22）
- [concl_031](../../lab/conclusions/concl_031.json)（exp_024，月频）：年化 16.77%、超额 +10.55%/年（t=1.13）
- [concl_012](../../lab/conclusions/concl_012.json)（exp_005 周频）独立复测一致（26.72%，t=2.20）

## 归因

反转的超额集中在下跌后最初几个交易日——月频调仓平均错过反转最陡的一段；频率稀释是机制性的，不是噪声。

## 下游影响

- [factor-fscore-reversal](../strategies/strategy-factor-fscore-reversal.md) 定为周频；「反转必须高频」成为该策略族的约束
- 代价与未清账：周频年换手高、成本 0 计算的 t 值虚高问题挂在 [thread-momentum-reversal 未试方向 3](../threads/thread-momentum-reversal.md)；频率结论可能被成本标定推翻

## 可迁移规则（下次怎么做）

1. 短周期因子立项时把「调仓频率」列为设计变量做对照（至少两档），不允许只测一档就裁决。
2. 高频调仓策略裁决前必须同时给出成本敏感性（见 [thread-methodology](../threads/thread-methodology.md) 软规则清单）。

## 相关

[principle-reversal-over-momentum](../principles/principle-reversal-over-momentum.md) · [动量反转线](../threads/thread-momentum-reversal.md)

## 来源

[concl_019](../../lab/conclusions/concl_019.json) / [concl_031](../../lab/conclusions/concl_031.json)
