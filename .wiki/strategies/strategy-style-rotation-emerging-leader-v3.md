---
{"id":"strategy-style-rotation-emerging-leader-v3","type":"strategy","title":"确认式板块领导力轮动 v3","aliases":["style-rotation-emerging-leader-v3","新兴领导者"],"status":"implemented","verdict":"pending","freshness":"unknown","verified_at":null,"sources":[{"path":"lab/strategies/style-rotation-emerging-leader-v3/versions/v001/strategy.json","sha256":"0c1b5917a36aa1d763f9ff9f3a114e53f6231ad82b950da73702439dbab3b4e4"},{"path":"lab/strategies/index.json","sha256":"5575741caeba953f4b2b0265a4382d7527adece322bb8573ee55cab8895c54df"},{"path":"lab/conclusions/concl_009.json","sha256":"fb5e8c6e0b46916dd9d35fc29e3237b25cb7730234be9f60f98587ed17205ecc"}],"relations":[{"type":"related","target":"thread-style-rotation"},{"type":"related","target":"thread-sector-fundflow"},{"type":"related","target":"lesson-concentration-not-momentum"}]}
---

# 确认式板块领导力轮动 v3

## 一句话

「长期相对强势 + 排名继续改善」的确认式轮动，≥5 板块达高置信门槛才持仓否则空仓——**在役扫描但无裁决链**，且其核心逻辑与已否决的板块动量直接同源，是证据状态最存疑的在役策略。

## 构成

- [strategy.json](../../lab/strategies/style-rotation-emerging-leader-v3/versions/v001/strategy.json)（2026-08-21）：长期相对强度 + 排名加速度；成交额方向仅作确认字段（「日线成交额只能近似资金流，不能当机构净流入」——与 [concl_007](../../lab/conclusions/concl_007.json) 口径结论一致）
- maturity 自标 `conditional_research_candidate`

## 证据

**无 Experiment/Conclusion**——`verdict: pending`。JSON 的 `stub_status: research_validated` 是自标注，不等于 lab 裁决。

## 下游影响与风险

- **直接逆风**：[concl_009/010](../../lab/conclusions/concl_010.json) 已证明 1M/3M/6M/12M 各窗口板块动量全矩阵不显著——本策略的「相对强势+排名改善」与动量因子的重叠度未测，若高度重叠则预期为负
- 防御性设计值得保留的成分：门槛化仓位（<5 板块达标即空仓）与「成交额只作确认」的克制
- 优先动作：进因子回测框架测与动量因子的正交性/重叠度（[thread-style-rotation 未试方向 2](../threads/thread-style-rotation.md)）

## 来源

[strategy.json](../../lab/strategies/style-rotation-emerging-leader-v3/versions/v001/strategy.json) · [concl_009 板块动量全矩阵](../../lab/conclusions/concl_009.json) · [strategies/index.json](../../lab/strategies/index.json)
