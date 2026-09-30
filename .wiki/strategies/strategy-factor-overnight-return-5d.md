---
{"id":"strategy-factor-overnight-return-5d","type":"strategy","title":"隔夜动量 5 日（B1 限定）","aliases":["factor-overnight-return-5d","MIF隔夜","隔夜因子"],"status":"implemented","verdict":"validated","freshness":"fresh","verified_at":"2026-09-16","sources":[{"path":"lab/strategies/factor-overnight-return-5d/versions/v001/strategy.json","sha256":"a10ddaa38d77425c7498ff0c6d7073949b7a92286b8c3499dcb24234349f44e2"},{"path":"lab/ideas/idea_037.json","sha256":"78ce3d1d12b3d00c0a0086c589beb84a42f9f19c1937268a93272a31f1a66df0"},{"path":"lab/conclusions/concl_049.json","sha256":"baa7dfd34c95d1525a448b4a0c6838f27c4b5f6ab20d8c7d87f76a72608bb8ec"},{"path":"lab/conclusions/concl_058.json","sha256":"63331ca74743f40db66311470f22ecd1ee4d94a63e0f9d3c086094d72d7ee713"},{"path":"lab/conclusions/concl_059.json","sha256":"5b2e3ee745b8dd99439f3c581d7a232a70bb201a045f96609ace12c989d1b1e4"},{"path":"lab/strategies/index.json","sha256":"5575741caeba953f4b2b0265a4382d7527adece322bb8573ee55cab8895c54df"}],"relations":[{"type":"related","target":"thread-momentum-reversal"},{"type":"related","target":"topic-quantml-trainingfree-candidates"},{"type":"related","target":"lesson-momentum-family-failed"}]}
---

# 隔夜动量 5 日（B1 限定）

## 一句话

QuantML 候选池 B1（MIF 隔夜因子）的首个落地：B1 池近 5 日平均隔夜收益（今开/昨收-1）最高的 10 只，月频——**B1 长窗 152 个月超额 +26.4%/t=3.67、样本外 +30.4% 不降反升，是全仓库唯一 validated 的动量类策略**；机制为 A 股散户隔夜情绪高开延续（与美版 MIF 反转文献方向相反）。2026-09-16 用户决策 B1 限定注册，模拟组合已创建（2026-09-17 开盘执行）。

## 构成

- 信号：`overnight_return(5) desc` Top10，月频，B1 池（[strategy.json](../../lab/strategies/factor-overnight-return-5d/versions/v001/strategy.json)）
- 母假设：idea_037「MIF 隔夜因子」（国盛金工，QuantML 来源，[idea 文件](../../lab/ideas/idea_037.json)）；signal_044 挂链
- 注册：2026-09-16（B1 限定），扫描启用（monthly）

## 证据（裁决链）

| 结论 | 内容 | 裁决 |
|---|---|---|
| [concl_049](../../lab/conclusions/concl_049.json) | ovn(20) 月频超额 +19.9%/t=2.12、Sharpe 0.84——本 session 首个正 rank-IC（h20 +0.038/IR 0.39）；与 return(20) 相关仅 0.38（非动量近亲） | inconclusive（testing） |
| [concl_058](../../lab/conclusions/concl_058.json) | 参数空间 B1 内单调：ovn(5) +33.3%/t=3.03 > ovn(10) +25.0% > ovn(20) +19.9%；**全市场 5530 只 -27.1%/t=-1.36 证伪**（B1 池特异） | inconclusive |
| [concl_059](../../lab/conclusions/concl_059.json) | **最终裁决**：ovn(5) B1 长窗 2014-2026（152 个月）超额 +26.4%/t=3.67、Sharpe 0.96、样本外(2024+) +30.4%、rank-IC 正；按用户决策注册 | **validated（high）** |

> ✅ **链接已修复（2026-09-17）**：[strategy.json](../../lab/strategies/factor-overnight-return-5d/versions/v001/strategy.json) 的 `conclusion_id` 原误指 concl_049（20 日版 inconclusive），已回链至 concl_059（5 日版最终裁决）。

## 下游影响

- **动量七连败的边界修正**：长窗动量（20 日+）在 B1 池系统性失效，但**隔夜短窗动量（5 日平均隔夜收益）显著成立**——差异在信号载体（开盘跳空情绪）与窗口（≤20 日）。这是 [lesson-momentum-family-failed](../lessons/lesson-momentum-family-failed.md)「七连败」结论的新边界，不是翻案。
- **低相关组合候选**：与 return(20) 相关 0.38、与小盘/反转低相关——是「低相关因子组合」思路的现成成分（QuantML 元规律）。
- **B1 池特异的又一实例**：全市场证伪（-27.1%）→ 严格限定 b1_pool 实施；任何全市场推广尝试需重新走验证流。

## 来源

[strategy.json](../../lab/strategies/factor-overnight-return-5d/versions/v001/strategy.json) · [idea_037](../../lab/ideas/idea_037.json) · [concl_049](../../lab/conclusions/concl_049.json) · [concl_058](../../lab/conclusions/concl_058.json) · [concl_059 最终裁决](../../lab/conclusions/concl_059.json) · [strategies/index.json](../../lab/strategies/index.json)
