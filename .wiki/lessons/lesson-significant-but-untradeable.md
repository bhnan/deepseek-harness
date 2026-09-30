---
{"id":"lesson-significant-but-untradeable","type":"lesson","title":"显著但不可执行：当日防御效应","aliases":["不可执行","T+1教训"],"status":"accepted","freshness":"fresh","verified_at":"2026-08-20","outcome":"failure","sources":[{"path":"lab/conclusions/concl_005.json","sha256":"e441df9249adc40a057b7abccb7ef38a798a5d647d63c77f90bf876f49b5ec13"},{"path":"lab/conclusions/concl_004.json","sha256":"f7839d505bfa06c7b3ded1dbc88fd1d340845182b0f2ded2f9159dd7fc64fc59"},{"path":"lab/ideas/idea_002.json","sha256":"1d759dee4e572cb7e17b36163bccc7c421d08fa4cbe81f792e5c5a929130ccb9"}],"relations":[{"type":"related","target":"thread-sector-fundflow"},{"type":"related","target":"thread-methodology"},{"type":"verified_by","target":"principle-execution-feasibility-first"}]}
---

# 显著但不可执行：当日防御效应

## 教训一句话

「科技大跌日银行当日相对基准跑赢」是 10 年级别稳定结构（三段 t 全部 >10，2014-2023 +1.34%/日 → 近1年 +2.30%/日）——但它是**收盘后才能确认的现象，次日无延续（t=0.12），T+1 next_open 永远捕捉不到**：仓库里「统计显著」与「可交易」分离的最干净标本。

## 上游证据

- [concl_003](../../lab/conclusions/concl_003.json)：近 1 年负相关 -0.379 成立但长期不成立（口径冲突暴露）
- [concl_004](../../lab/conclusions/concl_004.json)：10 年长历史结构性验证，全期相关 +0.235 为正 → 跷跷板非稳定结构
- [concl_005](../../lab/conclusions/concl_005.json)（concl_004 更正版）：唯一存活的是当日防御效应，且明确判定「不可交易，仅观察」

## 归因

信息时点错位：现象在 t 日收盘后才可见，而最早可执行时点是 t+1 开盘——效应寿命（<1 日）短于执行延迟（≥1 日）。结论里还出现过一次性质误标（concl_004 把当日防御标为「仅近期现象」），说明**效应的「存在性」和「可执行性」要在结论文案里分开陈述**。

## 下游影响

- idea_002 跷跷板 rejected；「当日防御」降级为盘后复盘观察项（看板复盘场景可引用）
- 若继续跟踪：转周期性口径、限定 2024+ 风格周期窗口前向跟踪（concl_005 next_experiments）
- 催生 [principle-execution-feasibility-first](../principles/principle-execution-feasibility-first.md)

## 可迁移规则（下次怎么做）

1. 任何显著效应裁决前过「可执行三问」：信号何时可知？最早何时可成交？可知→可成交的区间内效应是否仍在？
2. 次日无延续的当日效应一律标「观察项」，禁止进入信号扫描。

## 相关

[principle-execution-feasibility-first](../principles/principle-execution-feasibility-first.md) · [板块资金流线](../threads/thread-sector-fundflow.md)

## 来源

[concl_005](../../lab/conclusions/concl_005.json) / [concl_003](../../lab/conclusions/concl_003.json) / [idea_002](../../lab/ideas/idea_002.json)
