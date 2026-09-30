---
{"id":"strategy-style-rotation-pair-discovery","type":"strategy","title":"信号驱动板块配对发现（疲劳端×修复端）","aliases":["style-rotation-signal-driven-pair-discovery","配对发现"],"status":"implemented","verdict":"pending","freshness":"unknown","verified_at":null,"sources":[{"path":"lab/strategies/style-rotation-signal-driven-pair-discovery/versions/v002/strategy.json","sha256":"cca5c24750a87e672094f513ddba8a67a083a6451acce0be615ae53a82c48abf"},{"path":"lab/strategies/style-rotation-signal-driven-pair-discovery/versions/v001/strategy.json","sha256":"728e4ddb00087e60f8973469eb84b2a590f13e1cba41d6601c2e7b477645cafd"},{"path":"lab/strategies/index.json","sha256":"5575741caeba953f4b2b0265a4382d7527adece322bb8573ee55cab8895c54df"}],"relations":[{"type":"related","target":"thread-style-rotation"},{"type":"related","target":"thread-sector-fundflow"},{"type":"related","target":"principle-execution-feasibility-first"},{"type":"supersedes","target":"strategy-style-rotation-semi-to-health"}]}
---

# 信号驱动板块配对发现（疲劳端×修复端）

## 一句话

不预设固定配对的板块轮动策略：扫描「强端疲劳 × 弱端修复」信号，推断最可能的新旧板块轮动对——**在役扫描但无裁决链**，是仓库「注册在先、验证在后」的典型。

## 构成

- v001（2026-07-13）：概念定义（强端疲劳 + 弱端修复 → 配对候选）
- v002（2026-08-19）DSL 化（[strategy.json](../../lab/strategies/style-rotation-signal-driven-pair-discovery/versions/v002/strategy.json)）：
  疲劳端 = 20日强 + 5日斜率衰减 + 无放量；修复端 = 20日弱 + 5日斜率拐头 + 阳线确认 + 回撤修复；配对 top3 等权

## 证据

**无 Experiment/Conclusion**——`verdict: pending`。看板信号页的「DSL 已执行」徽标只说明表达式在跑，不构成研究裁决。

## 下游影响与风险

- 逆风证据：「修复端」逻辑与 [concl_009](../../lab/conclusions/concl_009.json)「动量确认时往往已追高」方向相反、「弱端修复」与已验证的反转效应（个股层）方向一致但**板块层反转从未单独验证**——这正是它的可裁决之处
- 优先动作：v002 DSL 直接进 BacktestEngine 跑全矩阵（疲劳参数 × 修复参数），对照=时点可得板块等权，补完裁决链（[thread-style-rotation 未试方向 1](../threads/thread-style-rotation.md)）

## 来源

[v002 定义](../../lab/strategies/style-rotation-signal-driven-pair-discovery/versions/v002/strategy.json) · [v001 定义](../../lab/strategies/style-rotation-signal-driven-pair-discovery/versions/v001/strategy.json) · [strategies/index.json](../../lab/strategies/index.json)
