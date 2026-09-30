---
{"id":"principle-reversal-over-momentum","type":"principle","title":"A 股 B1 池短横截面：反转成立、动量不成立","aliases":["反转主导"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-12","sources":[{"path":"lab/conclusions/concl_019.json","sha256":"0ec89ed98ff772218454714064c60c395671455c7c388b93c5ad00289252f887"},{"path":"lab/conclusions/concl_002.json","sha256":"7af1bea93c11eceac6a9f1a9f37e16aee1f5dc2396467d3cc75d33944b96e44d"},{"path":"lab/conclusions/concl_009.json","sha256":"fb5e8c6e0b46916dd9d35fc29e3237b25cb7730234be9f60f98587ed17205ecc"}],"relations":[{"type":"verified_by","target":"lesson-momentum-family-failed"},{"type":"verified_by","target":"lesson-reversal-needs-frequency"},{"type":"related","target":"thread-momentum-reversal"},{"type":"related","target":"thread-sector-fundflow"}]}
---

# A 股 B1 池短横截面：反转成立、动量不成立

## 规律陈述

在 B1 池（499 只中小盘）的短周期横截面上：**买近期跌幅最大组产生显著正超额（周频 t=2.2~3.0），任何形式的「买近期涨幅组」不产生超额（7 个变体全部 |t|≤2 或为负）**。A 股散户主导、高换手的市场结构下，短周期价格修正的方向是均值回归而非延续。

## 适用条件

- B1 池 / 中小盘横截面；持仓周期 ≤20 交易日
- 反转需要**周频调仓**才能捕获（月频消失，见 [lesson-reversal-needs-frequency](../lessons/lesson-reversal-needs-frequency.md)）
- 板块层面同样成立（板块动量 20 组合全矩阵无效）

## 失效模式

- 单边趋势行情（concl_019 failure_conditions）：普涨/普跌中反转失效
- 流动性枯竭环境
- 时序动量（t=1.955）与一致性动量（t=1.744）是两个未关闭的边界案例——若后续市场结构变化（机构化提高），此规律需重检
- 量价增强方向已证伪：缩量过滤负增量（concl_041）

## 佐证

[lesson-momentum-family-failed](../lessons/lesson-momentum-family-failed.md)（七连败）、[lesson-reversal-needs-frequency](../lessons/lesson-reversal-needs-frequency.md)、[factor-fscore-reversal](../strategies/strategy-factor-fscore-reversal.md)（t=3.38）

## 对新 idea 的启发

1. 新想法优先往「反转框架内增强」方向设计（选股质量过滤、频率优化、成本标定），而不是逆着规律做动量。
2. 含动量成分的 idea 必须先答：「与七连败变体的本质差异是什么？」
3. 任何横截面新因子，先画「反转调整后」的残差再谈超额。

## 来源

[concl_019](../../lab/conclusions/concl_019.json) / [concl_002](../../lab/conclusions/concl_002.json) / [concl_009](../../lab/conclusions/concl_009.json) / [concl_041](../../lab/conclusions/concl_041.json)
