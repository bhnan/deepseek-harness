---
{"id":"strategy-factor-small-cap-top10","type":"strategy","title":"小盘溢价（Top10 集中版）","aliases":["factor-small-cap-top10"],"status":"implemented","verdict":"validated","freshness":"fresh","verified_at":"2026-09-04","sources":[{"path":"lab/strategies/factor-small-cap-top10/versions/v001/strategy.json","sha256":"c4b4ea7eb72dca324dcea288fc8a5fd0e0160964262de26f5f1d7b19a22619d0"},{"path":"lab/conclusions/concl_038.json","sha256":"953f8b324ae0b3b2409d22edc6ffea674f1578b6cde50b26f76bf695ee03f7a7"}],"relations":[{"type":"implements","target":"principle-size-dominance-orthogonality"},{"type":"related","target":"thread-small-cap-size"},{"type":"related","target":"strategy-factor-small-cap-pure"}]}
---

# 小盘溢价（Top10 集中版）

## 一句话

纯小盘的集中持仓变体：市值最小 10 只，年化 90.25%、超额 +84.03%（t=4.89）——效应随持股数减少单调增强。

## 构成

- 信号：`market_cap asc`，Top10，月频，无过滤（[strategy.json](../../lab/strategies/factor-small-cap-top10/versions/v001/strategy.json)）
- 注册：2026-09-04，扫描启用（monthly）；Top10 复核数据来自 concl_038 正交性检验的对照组（adhoc_o30_ortho_size 批次）

## 证据

[concl_038](../../lab/conclusions/concl_038.json) 对照①：纯小盘 Top10 年化 90.25%（t=4.89），远强于亏损深度排序 28.06%——这次对照同时是 [factor-pe-ttm-value](strategy-factor-pe-ttm-value.md) 误判的仲裁证据。

## 下游影响

- 集中版暴露更极端：小市值流动性与退市尾部风险比 Top20 版更集中，是三兄弟中风险最高的
- 作为「效应单调性」证据固定下来：Top10 > Top20，排除「效应只在某一口径成立」的疑虑

## 来源

[strategy.json](../../lab/strategies/factor-small-cap-top10/versions/v001/strategy.json) · [concl_038](../../lab/conclusions/concl_038.json)
