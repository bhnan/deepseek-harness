---
{"id":"strategy-momentum-demo-001","type":"strategy","title":"20 日动量演示策略（已退役）","aliases":["strategy_001","动量演示"],"status":"superseded","verdict":"rejected","freshness":"fresh","verified_at":"2026-08-20","sources":[{"path":"lab/strategies/strategy_001/v001.json","sha256":"7449da4f0de701dee22500c069d77f7c06f8fda4d8884f2449ac148fd33ffba0"},{"path":"lab/conclusions/concl_002.json","sha256":"7af1bea93c11eceac6a9f1a9f37e16aee1f5dc2396467d3cc75d33944b96e44d"},{"path":"lab/conclusions/concl_001.json","sha256":"6c70a8d1a3eb2f40c4dc28fad6569381fd4c6ab688668574c34ff80b17cfaeb0"},{"path":"lab/ideas/idea_001.json","sha256":"b3b9b92f10b6833d8fbde473ddee2a0c30a3528d0bc16f6715175a688ac14deb"},{"path":"lab/evaluations/eval_001.json","sha256":"b715712c4da15b7a02c94336fd04bf94e4bc63ca0a3a5f8bcbe9daa178a9b032"}],"relations":[{"type":"related","target":"thread-momentum-reversal"},{"type":"related","target":"principle-reversal-over-momentum"}]}
---

# 20 日动量演示策略（已退役）

## 一句话

仓库第一条走完完整生命周期的策略：20 日动量 Top50 持有 20 日——结论从「样本太小」到「扩池后 -63%」全程留痕，是生命周期链路（Idea→Signal→Strategy→Experiment→Run→Conclusion）的验收样例，也是动量七连败的第一块骨牌。

## 构成（退役时）

- 信号：signal_001 v1；入场 `next_open`，持有 20 日；universe b1_top50（[v001.json](../../lab/strategies/strategy_001/v001.json)）
- 来源假设：idea_001「强势普涨日后动量延续」（2026-08-17 普涨日的用户观察）

## 证据

[concl_001](../../lab/conclusions/concl_001.json)（50 只演示池，-43.53%，inconclusive）→ [concl_002](../../lab/conclusions/concl_002.json)（扩池 B1 499 只：CAGR -42.22% vs 基准 +20.92%，超额 -63.14%/年，样本内 -61.47% 与样本外 -33.23% 一致为负）→ idea_001 rejected（2026-08-20）。前向跟踪种子（08-17 t5/t20）保留为最后观察记录。首跑原始评估 [eval_001](../../lab/evaluations/eval_001.json)（[run_001](../../lab/runs/exp_001/run_001.json)，b1_top50）：超额 -43.5%、基准 +12.3%，与 concl_001 数字一致；对账详见[评估记录档案](../topics/topic-eval-run-ledger.md)。

## 下游影响

- 拉开动量家族清扫序幕：52周高点/6M/残差/时序/一致性/板块动量随后全部不显著（[动量反转线](../threads/thread-momentum-reversal.md)）→ A 股 B1 池「动量不成立」的第一次强证据
- 「小池 inconclusive → 扩池裁决」的两步模式成为后续验证的常规路径

## 来源

[v001.json](../../lab/strategies/strategy_001/v001.json) · [concl_002](../../lab/conclusions/concl_002.json) · [idea_001](../../lab/ideas/idea_001.json)
