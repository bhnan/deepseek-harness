---
{"id":"lesson-defensive-factors-value","type":"lesson","title":"防守型因子的回撤价值与统计尴尬","aliases":["低波","低Beta","防守"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-03","outcome":"mixed","sources":[{"path":"lab/conclusions/concl_020.json","sha256":"93906d946251da223d59f6569612036f3f526f440393f63a05d5dc1164f640e4"},{"path":"lab/conclusions/concl_029.json","sha256":"b675de59ce5f89560915676c5da9631c5104e1c1e1a2f5ce3c6a0cc3d701c64d"},{"path":"lab/conclusions/concl_032.json","sha256":"843fd49b909c729398ed69a615b9ca36ffd2b9b1ab97ac1fc5204bb65928b8f4"},{"path":"lab/conclusions/concl_013.json","sha256":"a40a455f6c17360c2c34f04a74f0c1615b6c73591acdbde3b5e13e61104f501d"}],"relations":[{"type":"related","target":"thread-value-quality"},{"type":"verified_by","target":"principle-quality-as-filter"}]}
---

# 防守型因子的回撤价值与统计尴尬

## 教训一句话

低波动（两个窗口独立复测）和低 Beta 的超额都只有 +4~6%/年、t<1 不显著——**作为 alpha 它们失败，但回撤 20~30% vs 基准 41.8% 的防守特性反复出现**；「显著」标准没有给防守价值留位置，这是裁决体系的一个已知盲区。

## 上游证据

- 低波动：[concl_020](../../lab/conclusions/concl_020.json)（vol 252d: +4.10%/t=0.33，回撤 20.1%）与 [concl_029](../../lab/conclusions/concl_029.json)（vol 20d: +4.17%，回撤 21.2%）——两次独立一致
- 低 Beta/BAB：[concl_032](../../lab/conclusions/concl_032.json)（+5.64%/t=0.415，回撤 30.0%；long-only 缺做空腿的先天限制）
- 对照组：低 Beta proxy CAPE 的尝试（[concl_013](../../lab/conclusions/concl_013.json)）——概念错位，CAPE 是估值指标

## 归因

防守因子的价值形态是「降低回撤/波动」而非「提高均值」——月度超额 t 检验天然对这类价值不敏感。另外 long-only 环境下 BAB 只有多端，文献的超额一半来自做空腿，结构性不可复制。

## 下游影响

- idea_005/idea_016 裁决 rejected（统计口径下），但两个结论的 applicable_conditions 都写了「防守型策略，可作组合成分」
- 为种子 [seed-fscore-reversal-lowvol-combo](../seeds/seeds/../seed-fscore-reversal-lowvol-combo.md)（进攻+防守复合）提供依据：低波的回撤优势 × 反转的进攻性
- 未清账：波动率窗口灵敏度、与反转/小盘的复合效果（concl_029 next_experiments）

## 可迁移规则（下次怎么做）

1. 防守型假设的裁决要同时报告回撤/波动改善与超额 t 值，禁止只看 t 值定生死。
2. 含做空腿的文献策略（BAB/配对/动量多空）在 A 股先声明「long-only 折损」，再定预期量级。

## 相关

[估值质量线](../threads/thread-value-quality.md) · [principle-quality-as-filter](../principles/principle-quality-as-filter.md)（过滤器视角的同类判断）

## 来源

[concl_020](../../lab/conclusions/concl_020.json) / [concl_029](../../lab/conclusions/concl_029.json) / [concl_032](../../lab/conclusions/concl_032.json) / [concl_013](../../lab/conclusions/concl_013.json)
