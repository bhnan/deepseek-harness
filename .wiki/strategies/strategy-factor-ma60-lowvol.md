---
{"id":"strategy-factor-ma60-lowvol","type":"strategy","title":"MA60 趋势 + 低量能（B1 限定）","aliases":["factor-ma60-lowvol","MA60趋势低量能"],"status":"implemented","verdict":"inconclusive","freshness":"fresh","verified_at":"2026-09-16","sources":[{"path":"lab/strategies/factor-ma60-lowvol/versions/v001/strategy.json","sha256":"509229920376d681b384e7abc0ece8151b39e7c2560eac916ab0ff1dfa5c32d3"},{"path":"lab/ideas/idea_044.json","sha256":"9c3e7e88aad79b0a5d06dd4b5e534d68c440b2e8aa5aad4bc5a314c60bf71ece"},{"path":"lab/ideas/idea_047.json","sha256":"d61429b48d82aa0ad7ea0729b66efd7033c519990ab300942225f1c4bc76a5a1"},{"path":"lab/conclusions/concl_043.json","sha256":"674e90aa0380a7ab8cea8081f303c3cf7c953c7011e5ed0a60674267c65d8933"},{"path":"lab/conclusions/concl_045.json","sha256":"d7abb85d9f52b721838534e80921d9991b30b260ac386cf6d91fadc0f8494fb5"},{"path":"lab/conclusions/concl_047.json","sha256":"4428374479a6ce6803d2b8e5a5fecf7cc4838de19c417dd8469d123edd0c3252"},{"path":"lab/conclusions/concl_048.json","sha256":"bdd0a09613f9b3f05ce0a736ffc59cb136a6c5bd824cecd2f2270a8c152ae1d6"},{"path":"lab/strategies/index.json","sha256":"5575741caeba953f4b2b0265a4382d7527adece322bb8573ee55cab8895c54df"}],"relations":[{"type":"related","target":"thread-momentum-reversal"},{"type":"related","target":"topic-quantml-trainingfree-candidates"},{"type":"related","target":"lesson-volume-filter-no-increment"}]}
---

# MA60 趋势 + 低量能（B1 限定）

## 一句话

QuantML 候选池 A2（MA 趋势跟踪）× 量能位置（idea_044×047）的落地：收盘/MA60-1 最高的 10 只且 60 日量比≤1.2（趋势向上且不拥挤），月频——**B1 长窗 152 个月超额 +13.1%/t=2.10 稳健，低量能过滤把纯 MA60 从 t=1.59 提升到 t=2.52**。2026-09-16 用户决策 B1 限定注册，lab 裁决维持 testing（inconclusive）。

## 构成

- 信号：`ma_ratio(60) desc` Top10 ∧ `volume_ratio(60) ≤ 1.2`，月频，B1 池（[strategy.json](../../lab/strategies/factor-ma60-lowvol/versions/v001/strategy.json)）
- 母假设：idea_044「均线趋势跟踪 vs 纯动量（MA 更稳健）」× idea_047「成交额/量能因子」（均 QuantML 来源，[idea_044](../../lab/ideas/idea_044.json) / [idea_047](../../lab/ideas/idea_047.json)）；signal_043 挂链
- 注册：2026-09-16（B1 限定），扫描启用（monthly）

## 证据（裁决链）

| 结论 | 内容 | 裁决 |
|---|---|---|
| [concl_043](../../lab/conclusions/concl_043.json) | ma_ratio(20) vs return(20) 三配置对照：MA 略优但均不显著，rank-IC 全负 | inconclusive |
| [concl_045](../../lab/conclusions/concl_045.json) | 窗口扫描：ma_ratio(60) desc 全场最佳（+18.45%/t=1.59、样本外 +25.0%）；三个可比窗口 MA 全部优于纯动量——「MA 更稳健」方向性命题在截面口径一致成立 | inconclusive |
| [concl_047](../../lab/conclusions/concl_047.json) | ① 五分组无单调（Q5-Q1 t=0.07）——Top10 超额来自集中持仓尾部；② **交叉突破**：MA60 desc + vr60≤1.2 全期 +31.1%/t=2.52（vs 纯 MA60 +18.4%/t=1.59）；③ MA 过滤对反转无增量；④ 行业中性化后不变 | inconclusive |
| [concl_048](../../lab/conclusions/concl_048.json) | **长窗复核（决定性）**：B1 2014-2026（152 个月）+13.1%/t=2.10；阈值 vr≤1.0/1.2/1.5 均显著；**全市场 5550 只 -21.6%/t=-0.83、纯 MA60 -43.9%/t=-2.54 证伪**（B1 池特异） | inconclusive（testing，用户决策注册） |

## 下游影响

- **量能作为「趋势过滤维度」是唯一有效场景**：idea_047 的量能水平本身无独立预测力（concl_044/046，见[动量与反转线](../threads/thread-momentum-reversal.md)），但作为 MA60 趋势的拥挤度过滤显著增强——与「量比过滤对反转无增量」（concl_041/046）形成对照：**量能的价值取决于过滤对象**（趋势 vs 反转）。
- **「MA 更稳健」实证**：对 [idea_017 时序动量](../topics/topic-quantml-trainingfree-candidates.md)（testing，t=1.955）的方向性支持——MA 规则对参数误设更稳健的文献结论在截面口径复现。
- **B1 池特异**：全市场系统性失效甚至反向（A 股微盘反转特性）→ 严格限定 b1_pool；三策略群共同特征（[候选池页](../topics/topic-quantml-trainingfree-candidates.md)）。
- **未决**：lab 侧维持 testing；正式 verdict 待用户决策。

## 来源

[strategy.json](../../lab/strategies/factor-ma60-lowvol/versions/v001/strategy.json) · [idea_044](../../lab/ideas/idea_044.json) · [idea_047](../../lab/ideas/idea_047.json) · [concl_043](../../lab/conclusions/concl_043.json) · [concl_045](../../lab/conclusions/concl_045.json) · [concl_047](../../lab/conclusions/concl_047.json) · [concl_048 长窗复核](../../lab/conclusions/concl_048.json) · [strategies/index.json](../../lab/strategies/index.json)
