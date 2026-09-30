---
{"id":"strategy-factor-small-cap-fscore4","type":"strategy","title":"小盘溢价（基础质量过滤 fscore≥4）","aliases":["factor-small-cap-fscore4"],"status":"implemented","verdict":"validated","freshness":"fresh","verified_at":"2026-09-03","sources":[{"path":"lab/strategies/factor-small-cap-fscore4/versions/v001/strategy.json","sha256":"6d62d7123db8b9adeea3f2f97bea54e1eda6117f79721a76c0aeea690514de41"},{"path":"lab/conclusions/concl_034.json","sha256":"7d1a785cd5ff4d8d94ebebc2f5a53c72c4604c4029c168ec9e758852e178823e"},{"path":"lab/conclusions/concl_035.json","sha256":"dec32afcb8a41a5d9853d239e41ee543d39a875c9201cb3dd0576e09b256017d"},{"path":"lab/conclusions/concl_036.json","sha256":"14cd56972bdb1bb67bc5602dbb9f4f487f5a98ae219af019e3cd909f19ed683a"}],"relations":[{"type":"implements","target":"principle-quality-as-filter"},{"type":"implements","target":"principle-size-dominance-orthogonality"},{"type":"related","target":"thread-small-cap-size"},{"type":"related","target":"thread-value-quality"},{"type":"related","target":"strategy-factor-small-cap-pure"}]}
---

# 小盘溢价（基础质量过滤 fscore≥4）

## 一句话

小盘溢价的第一个质量过滤变体：市值 Top20 内要求 FSCORE≥4，年化 83.32%（t=5.24）——质量过滤几乎不掉收益，是小盘线里「收益/质量」平衡型配置。

## 构成

- 信号：`market_cap asc` Top20 + filter `fscore >= 4`，月频（[strategy.json](../../lab/strategies/factor-small-cap-fscore4/versions/v001/strategy.json)）
- 注册：2026-09-04，扫描启用（monthly）

## 证据

[concl_034](../../lab/conclusions/concl_034.json)：83.32% / Sharpe 2.22 / t=5.24。更强过滤 [concl_035](../../lab/conclusions/concl_035.json)（fscore≥6）：69.75% / t=4.83 / 回撤最低 36.1%——过滤加强后收益从 85→70%，回撤 39→36%，即「约 15pp 收益换 3pp 回撤」的权衡实录。[concl_036](../../lab/conclusions/concl_036.json)（PE>0 过滤）：79.80% / t=5.52。

## 下游影响

- 与 [factor-fscore-reversal](strategy-factor-fscore-reversal.md) 共同构成「质量作过滤器」证据族（见 [principle-quality-as-filter](../principles/principle-quality-as-filter.md)）
- 亏损池内小盘变体（concl_039，63.92%/t=4.30）证明反向过滤（必须亏损）是负增量——质量过滤方向正确性的对照

## 来源

[strategy.json](../../lab/strategies/factor-small-cap-fscore4/versions/v001/strategy.json) · [concl_034](../../lab/conclusions/concl_034.json) · [concl_035](../../lab/conclusions/concl_035.json) · [concl_036](../../lab/conclusions/concl_036.json)
