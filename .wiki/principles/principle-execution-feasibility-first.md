---
{"id":"principle-execution-feasibility-first","type":"principle","title":"可执行性优先于显著性","aliases":["可执行纪律"],"status":"accepted","freshness":"fresh","verified_at":"2026-08-20","sources":[{"path":"lab/conclusions/concl_005.json","sha256":"e441df9249adc40a057b7abccb7ef38a798a5d647d63c77f90bf876f49b5ec13"},{"path":"lab/conclusions/concl_041.json","sha256":"d3b4baa60cd8e4f856f30c0dff82a3fe3a7697e26d39806ac33a057e6879f49e"}],"relations":[{"type":"verified_by","target":"lesson-significant-but-untradeable"},{"type":"related","target":"thread-sector-fundflow"},{"type":"related","target":"thread-style-rotation"}]}
---

# 可执行性优先于显著性

## 规律陈述

统计显著是必要条件，**不是充分条件**：信号必须在「可知时点 → 最早可成交时点」的窗口内仍然成立。仓库最显著的发现（当日防御效应，三段 t>10）正因为次日无延续而完全不可交易。裁决流水线里，可执行性检查排在显著性检验之后、机制解释之前。

## 适用条件

- A 股 T+1 / next_open 执行约束下的一切信号
- 特别警惕两类：收盘后才能确认的形态（当日相对强弱、当日量价关系）；盘中才知道但开盘执行的信号（隔夜跳空吞掉超额）

## 失效模式

- 可执行性会随基础设施变化：若未来引入盘中执行/ETF 代理，部分「当日效应」可能复活——被拒的当日效应标注复活条件，不绝对封死
- 过度保守会把「周期性可执行」的现象（风格周期窗口内的跷跷板）一并拒掉——正确做法是周期口径前向跟踪（concl_005 建议）

## 佐证

[lesson-significant-but-untradeable](../lessons/lesson-significant-but-untradeable.md)（主案例）、[concl_017→concl_041](../../lab/conclusions/concl_041.json)（无护栏的分组统计 → 护栏全过的引擎回测，数字从 t=17.65 修正为 t=1.35）

## 对新 idea 的启发

1. 立项问卷第一题：「信号何时可知？何时能成交？中间隔多久？」——答不出直接不立项。
2. 板块/指数层面的现象优先考虑 ETF 代理执行（concl_009 建议），而不是直接对指数下结论。
3. 「观察项」是一等公民：不可执行的显著现象入复盘观察库，标明复活条件，与信号库分离。

## 来源

[concl_005](../../lab/conclusions/concl_005.json) / [concl_008](../../lab/conclusions/concl_008.json) / [concl_009](../../lab/conclusions/concl_009.json)
