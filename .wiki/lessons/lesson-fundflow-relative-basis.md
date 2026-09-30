---
{"id":"lesson-fundflow-relative-basis","type":"lesson","title":"资金流信号必须用相对量口径","aliases":["资金流口径","相对量"],"status":"accepted","freshness":"fresh","verified_at":"2026-08-20","outcome":"success","sources":[{"path":"lab/conclusions/concl_007.json","sha256":"a36d407dc737ab2912f484c9e45e63ede96b2433d5dd7bedab9a9cd9fb5141f2"},{"path":"lab/conclusions/concl_006.json","sha256":"ff132c61cc998449222ce06e7841776d548b4f067f5494778e2382a38e5a2136"}],"relations":[{"type":"related","target":"thread-sector-fundflow"},{"type":"related","target":"thread-methodology"},{"type":"related","target":"strategy-style-rotation-emerging-leader-v3"}]}
---

# 资金流信号必须用相对量口径

## 教训一句话

「判断资金流入流出要不要去除大盘影响？」——**要，且数据证明了**：绝对量口径会混入大盘成分，产生与相对量方向相反的伪信号；这是本仓库少数「验证失败命题后顺手沉淀出正面方法论」的成功案例。

## 上游证据

[concl_007](../../lab/conclusions/concl_007.json)（validated, high confidence）双口径对照（2014-2026, 3053 交易日, 31 板块）：

- 两口径下资金流都无延续性（自相关 -0.22/-0.20，延续概率均低于无条件基准）——concl_006 结论稳健
- 但信号纯度不同：相对量「连续3日流入→未来5日超额」显著为负（t=-2.18），绝对量不显著（t=-1.05）
- 决定性证据：绝对量出现与相对量**方向相反**的伪信号（+4.3bp vs -1.8bp）——大盘放量时板块普「流入」，其未来收益含大盘动量

## 归因

绝对成交额 = 板块自身行为 + 系统性缩放；不除大盘，板块信号就被大盘动量污染。占比（share）口径天然剔除系统成分。

## 下游影响

- 成为一切「份额/占比/流量」类信号的设计规范（[thread-methodology](../threads/thread-methodology.md) 软规则第 1 条）
- [emerging-leader-v3](../strategies/strategy-style-rotation-emerging-leader-v3.md) 的设计判断「日线成交额只能近似资金流、只作确认字段」与此一致，给它加了正面旁证
- 东财主力资金接口禁用的约束下，成交额占比是当前唯一可信的资金分配代理（数据源限制记录在 concl_006）

## 可迁移规则（下次怎么做）

1. 任何资金流/份额/拥挤度信号默认用相对量（占比）口径；用绝对量必须先做双口径对照。
2. 代理口径变化（主力资金→成交额占比）要在结论里声明，防止两个「资金流」概念被混用。

## 相关

[板块资金流线](../threads/thread-sector-fundflow.md) · [concl_006 原始否证](../../lab/conclusions/concl_006.json)

## 来源

[concl_007](../../lab/conclusions/concl_007.json) / [concl_006](../../lab/conclusions/concl_006.json)
