---
{"id":"strategy-factor-acf-shortmid","type":"strategy","title":"均线收敛 ACF 短中窗（B1 限定）","aliases":["factor-acf-shortmid","ACF均线收敛"],"status":"implemented","verdict":"inconclusive","freshness":"fresh","verified_at":"2026-09-16","sources":[{"path":"lab/strategies/factor-acf-shortmid/versions/v001/strategy.json","sha256":"85953c92bba621741eabb461b9bf099caabd8558b6771bc33ab0cefb63cba9ad"},{"path":"lab/ideas/idea_039.json","sha256":"d53c0a79e66a2a26b1dc9c66158fc34f67fd17a9a09a545f5b8bf5a8075b9470"},{"path":"lab/conclusions/concl_051.json","sha256":"544b61ae04f43371a1dd39c9b5d946555ddb694c884214cc27a32512226d2fae"},{"path":"lab/conclusions/concl_052.json","sha256":"fce34f29c5bcda041e7cd12fe5c26c12fcb772c7ec4db07a7c4578ac9121a64d"},{"path":"lab/strategies/index.json","sha256":"5575741caeba953f4b2b0265a4382d7527adece322bb8573ee55cab8895c54df"}],"relations":[{"type":"related","target":"thread-momentum-reversal"},{"type":"related","target":"topic-quantml-trainingfree-candidates"}]}
---

# 均线收敛 ACF 短中窗（B1 限定）

## 一句话

QuantML 候选池 B4（开源证券均线收敛因子）的落地：5/10/20/40 日均线离散度（高离散=强趋势）最高的 10 只，月频——**「窗口组」是决定性参数**：含 60/120 长窗的原配置 rejected，短中窗 [5,10,20,40] 翻案为 B1 长窗 t=2.36、样本外 +42.6%。2026-09-16 用户决策 B1 限定注册，lab 裁决维持 testing（inconclusive）。

## 构成

- 信号：`acf`（windows [5,10,20,40]，均线与收盘偏离度离散度）`desc` Top10，月频，B1 池（[strategy.json](../../lab/strategies/factor-acf-shortmid/versions/v001/strategy.json)）
- 母假设：idea_039「均线收敛因子 ACF」（开源证券，QuantML 来源，[idea 文件](../../lab/ideas/idea_039.json)）；signal_048 挂链
- 注册：2026-09-16（B1 限定），扫描启用（monthly）

## 证据（裁决链）

| 结论 | 内容 | 裁决 |
|---|---|---|
| [concl_051](../../lab/conclusions/concl_051.json) | 6 窗口 [5,10,20,40,60,120] desc 超额 +9.0%/t=1.19 不显著、asc 无效——双向均不成立（原口径） | rejected |
| [concl_052](../../lab/conclusions/concl_052.json) | **参数翻案**：窗口组是关键参数——[5,10,20,40] desc B1 2020+ 超额 +32.4%/t=2.42、[3,5,10,20] +23.0%/t=2.07；B1 长窗 2014-2026（152 个月）+17.2%/t=2.36、样本外(2024+) +42.6%；rank-IC 微负（头部集中模式同 MA60 家族）；**全市场 5530 只 -42.9%/t=-2.31 证伪** | inconclusive（testing，用户决策注册） |

## 下游影响

- **「参数翻案」正反例**：concl_051 的 rejected 不是终点——窗口组是 ACF 的敏感参数，短中窗翻案；教训：窗口族参数的敏感性要先扫网格再下终审（与 [lesson-window-sensitivity](../lessons/lesson-window-sensitivity.md) 同源）。
- **头部集中模式**：rank-IC 微负但组合超额显著——MA60/ACF 家族共有的「集中持仓尾部收益」形态（concl_047 ①），追踪与评估时须与截面信息区分。
- **B1 池特异**：全市场证伪 → 严格限定 b1_pool；与隔夜/MA60 策略同属「B1 长窗显著 + 样本外稳健 + 全市场证伪」三策略群（[候选池页](../topics/topic-quantml-trainingfree-candidates.md)）。
- **未决**：lab 侧维持 testing；正式 verdict 待用户对 inconclusive 状态的后续决策（继续深化 or 归档）。

## 来源

[strategy.json](../../lab/strategies/factor-acf-shortmid/versions/v001/strategy.json) · [idea_039](../../lab/ideas/idea_039.json) · [concl_051 原口径 rejected](../../lab/conclusions/concl_051.json) · [concl_052 参数翻案](../../lab/conclusions/concl_052.json) · [strategies/index.json](../../lab/strategies/index.json)
