---
{"id":"lesson-quality-as-filter","type":"lesson","title":"质量因子单独无效、作过滤器有增量","aliases":["FSCORE","质量过滤"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-03","outcome":"mixed","sources":[{"path":"lab/conclusions/concl_016.json","sha256":"3be466e745d2a6b25880d9498791524af8bd1c231ffeec49c07b872dfabb4d81"},{"path":"lab/conclusions/concl_024.json","sha256":"b884d4fe39e5107ad7a29ef90b7d75e091b2bd26118b2fc83e8b75c1fff1d8ed"},{"path":"lab/conclusions/concl_034.json","sha256":"7d1a785cd5ff4d8d94ebebc2f5a53c72c4604c4029c168ec9e758852e178823e"},{"path":"lab/conclusions/concl_035.json","sha256":"dec32afcb8a41a5d9853d239e41ee543d39a875c9201cb3dd0576e09b256017d"}],"relations":[{"type":"describes","target":"strategy-factor-fscore-reversal"},{"type":"describes","target":"strategy-factor-small-cap-fscore4"},{"type":"related","target":"thread-value-quality"},{"type":"verified_by","target":"principle-quality-as-filter"}]}
---

# 质量因子单独无效、作过滤器有增量

## 教训一句话

ROA 高低组不显著、资产增长两头均正、PE 低估 t=0.47——质量/估值家族**作为独立 alpha 在 B1 池全军覆没**；但 FSCORE≥6 过滤让反转 t 从 2.20→3.38、回撤 -7.6pp，小盘+fscore4 几乎不掉收益——**同一个因子，换个角色就是资产**。

## 上游证据

独立使用（全部无效）：
- ROA（[concl_024](../../lab/conclusions/concl_024.json)）：高低组均不显著，文献未复制
- 资产增长（[concl_025](../../lab/conclusions/concl_025.json)）：低增长 t=1.16 / 高增长 t=1.44 两边均正 → 非因子效应
- PE_TTM>0 真低估值（[concl_022](../../lab/conclusions/concl_022.json)）：+4.64%/t=0.47

作为过滤器（全部有增量）：
- [concl_016](../../lab/conclusions/concl_016.json)：FSCORE≥6+反转 32.54%/t=3.38/p<0.001 vs 纯反转 26.72%/t=2.20
- [concl_034](../../lab/conclusions/concl_034.json)：小盘+fscore4 83.32%/t=5.24（对纯小盘 85.18% 几乎无损）
- [concl_035](../../lab/conclusions/concl_035.json)：小盘+fscore6 69.75%/t=4.83/回撤最低 36.1%（收益换回撤的权衡实录）

## 归因

质量因子在 B1 池的横截面区分度不足（池子本身已过滤 ST），但**在「已知有效池」内剔除基本面坏死票**是条件筛选问题——区分度要求低得多，故有效。反面教训同源：亏损池过滤（必须 PE<0）是负增量（[concl_039](../../lab/conclusions/concl_039.json)）——方向反了增量就反。

## 下游影响

- 两个在役策略以过滤器角色使用质量：[factor-fscore-reversal](../strategies/strategy-factor-fscore-reversal.md)、[factor-small-cap-fscore4](../strategies/strategy-factor-small-cap-fscore4.md)
- 沉淀为 [principle-quality-as-filter](../principles/principle-quality-as-filter.md)
- 未清账：FSCORE 阈值/单项指标贡献未做系统分解（concl_016 next_experiments），「哪个 F 分量在 A 股起作用」未知

## 可迁移规则（下次怎么做）

1. 单因子无效 ≠ 因子无用：给每个「rejected」因子标注「可否作过滤器/排序副键」，二次开发前先查此页。
2. 过滤器增量必须与「同参不过滤」对照（concl_041 的教训反向应用）。
3. 过滤方向有正反（fscore≥6 有增量 / 必须亏损负增量）——方向选择要有机制理由，不许两端都试挑好的。

## 相关

[估值质量线](../threads/thread-value-quality.md) · [principle-quality-as-filter](../principles/principle-quality-as-filter.md)

## 来源

[concl_016](../../lab/conclusions/concl_016.json) / [concl_022](../../lab/conclusions/concl_022.json) / [concl_024](../../lab/conclusions/concl_024.json) / [concl_025](../../lab/conclusions/concl_025.json) / [concl_034](../../lab/conclusions/concl_034.json) / [concl_035](../../lab/conclusions/concl_035.json)
