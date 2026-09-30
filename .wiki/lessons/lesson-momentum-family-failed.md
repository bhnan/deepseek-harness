---
{"id":"lesson-momentum-family-failed","type":"lesson","title":"动量家族七连败：A股 B1 池的系统性否证","aliases":["动量无效"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-12","outcome":"failure","sources":[{"path":"lab/conclusions/concl_002.json","sha256":"7af1bea93c11eceac6a9f1a9f37e16aee1f5dc2396467d3cc75d33944b96e44d"},{"path":"lab/conclusions/concl_009.json","sha256":"fb5e8c6e0b46916dd9d35fc29e3237b25cb7730234be9f60f98587ed17205ecc"},{"path":"lab/conclusions/concl_028.json","sha256":"9bc9910a211c303e176d9d2b8c10c27606baea8eca4c3e8fd8d0dab2f96b9383"},{"path":"lab/conclusions/concl_030.json","sha256":"e19b3f9913b408a507aae328834efb52ac5edc5ccffadb7e3b2d1c10deb01648"},{"path":"lab/conclusions/concl_021.json","sha256":"f684bd1b0c17a9c2a94508f4a1dac38f834b7f05e39e2045d89d0630e632389d"},{"path":"lab/conclusions/concl_042.json","sha256":"cbb31f3def7d72382643cc15d527e5e497daad503c52bc5ab91258d489f9af0d"},{"path":"lab/ideas/idea_008.json","sha256":"5d3e3a63421d9bb9a1513640beea5edc130e48ead716c2ff56f14dee9f91e577"},{"path":"lab/ideas/idea_018.json","sha256":"14e0f46ebf6a10a228d90f108f50c405a4f10205f7f5afe3b04377562c6266f5"},{"path":"lab/ideas/idea_019.json","sha256":"552c1c11905a0fee17036a0f6e09996bfe9b6ad44e080ddb7a00d44fb2872608"},{"path":"lab/evaluations/eval_20260829_1212.json","sha256":"1a83cb77f79455b49219563c6f94b3c9215afe49cba5200c0c581e52a8ad7b7a"}],"relations":[{"type":"describes","target":"strategy-momentum-demo-001"},{"type":"related","target":"thread-momentum-reversal"},{"type":"related","target":"thread-sector-fundflow"},{"type":"verified_by","target":"principle-reversal-over-momentum"}]}
---

# 动量家族七连败：A股 B1 池的系统性否证

## 教训一句话

七种动量变体（普涨延续/板块/52周高点/6M/残差/时序/一致性）在 A 股 B1 池无一显著——**文献 Sharpe 在这个市场、这个池子里不复现**；失败本身就是「A 股短横截面由反转主导」这一结构判断的最强证据。

## 上游证据

| 变体 | 结论 | 结果 |
|---|---|---|
| 普涨日后动量（[concl_002](../../lab/conclusions/concl_002.json)） | 扩池超额 -63.14%/年，样本内外一致 | rejected |
| 板块动量 20 组合（[concl_009](../../lab/conclusions/concl_009.json)） | 全期 t 全部 \|t\|≤0.60，OOS 全负 | rejected |
| 52 周高点（[concl_021](../../lab/conclusions/concl_021.json)，idea_008） | -5.75%/年 | rejected |
| 6M 动量（[concl_028](../../lab/conclusions/concl_028.json)） | +0.23%，t≈0，回撤 67.5% | rejected |
| 残差动量（[concl_030](../../lab/conclusions/concl_030.json)） | -1.78%/年 | rejected |
| 残差动量·行业中性重测（[concl_042](../../lab/conclusions/concl_042.json)） | -1.57%/年，t=0.45，rank-IC≈0，与原口径两次独立一致 | rejected |
| 时序动量（[concl_026](../../lab/conclusions/concl_026.json)） | t=1.955 边界，回撤 62.5% | inconclusive |
| 一致性动量（[concl_027](../../lab/conclusions/concl_027.json)） | t=1.744 | inconclusive |

补充探针（**无结论文件**，不计入连败序列）：20 日截面动量·日频 Top5（[eval_20260829_1212](../../lab/evaluations/eval_20260829_1212.json)，[run 快照](../../lab/runs/idea_017/run_20260829_1212.json)，挂 [idea_017](../../lab/ideas/idea_017.json) 实验目录，单年 2025-08~2026-08）超额 -38.2%/年化 -24.4%——与长窗否证同向的又一块数据（对账详见[评估记录档案](../topics/topic-eval-run-ledger.md)）。

## 归因

不是单一实现问题（窗口/池子/频率/过滤都扫过了），而是同一方向上的系统性缺席；且镜像命题（反转）显著成立——说明是市场结构而非数据/工程问题。伴随现象：资金集中度逐年加剧但不转化为动量收益（龙头轮动快，见 [lesson-concentration-not-momentum](lesson-concentration-not-momentum.md)）。

**边界修正（2026-09-15/16，不构成翻案）**：上述否证全部针对**长窗动量（≥20 日收益排序）**。① 残差动量行业中性重测（[concl_042](../../lab/conclusions/concl_042.json)）再次一致拒绝；② **隔夜短窗动量例外**——[factor-overnight-return-5d](../strategies/strategy-factor-overnight-return-5d.md)（5 日平均隔夜收益）B1 长窗 t=3.67 **validated**，机制为 A 股散户开盘情绪高开延续，与长窗动量正交（与 return(20) 相关 0.38）。**结论边界**：动量失效是「长窗收益排序」意义上的，信号载体（隔夜跳空/开盘情绪）与 ≤20 日窗口不在否定范围内——引用本教训时须先核对窗口与信号载体。

## 下游影响

- [strategy-momentum-demo-001](../strategies/strategy-momentum-demo-001.md) 退役；idea_019 用户确认归档（2026-09-12）；idea_046 行业中性重测归档（2026-09-15，[concl_042](../../lab/conclusions/concl_042.json)）
- idea_018「动量+反转+波动率」三组件组合因子未立项即死（组件全灭）
- 任何含「追涨/强势延续」成分的新 idea 默认携带本教训的举证责任

## 可迁移规则（下次怎么做）

1. 新 idea 含动量成分时，先引用本页说明「与七连败的变体有何本质差异」，否则不予立项。
2. 文献 Sharpe 只作为预期量级参考，不作为立项理由——先小成本复现再谈增强。
3. 时序/一致性两个「边界不显著」勿反复重跑：无新先验不追加算力。

## 相关

[principle-reversal-over-momentum](../principles/principle-reversal-over-momentum.md) · [动量反转线](../threads/thread-momentum-reversal.md)

## 来源

[concl_002](../../lab/conclusions/concl_002.json) / [concl_009](../../lab/conclusions/concl_009.json) / [concl_021](../../lab/conclusions/concl_021.json) / [concl_026](../../lab/conclusions/concl_026.json) / [concl_027](../../lab/conclusions/concl_027.json) / [concl_028](../../lab/conclusions/concl_028.json) / [concl_030](../../lab/conclusions/concl_030.json) / [concl_042 行业中性重测](../../lab/conclusions/concl_042.json)
