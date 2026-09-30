---
{"id":"thread-style-rotation","type":"thread","title":"风格轮动与在役策略线","aliases":["style rotation","轮动策略","信号扫描"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-04","sources":[{"path":"lab/strategies/index.json","sha256":"5575741caeba953f4b2b0265a4382d7527adece322bb8573ee55cab8895c54df"},{"path":"lab/strategies/style-rotation-signal-driven-pair-discovery/versions/v002/strategy.json","sha256":"cca5c24750a87e672094f513ddba8a67a083a6451acce0be615ae53a82c48abf"},{"path":"lab/strategies/style-rotation-emerging-leader-v3/versions/v001/strategy.json","sha256":"0c1b5917a36aa1d763f9ff9f3a114e53f6231ad82b950da73702439dbab3b4e4"},{"path":"lab/strategies/style-rotation-semiconductor-to-healthcare/versions/v20260710/strategy.json","sha256":"f9b5c2ba4d7e2e7cd25c964eb11ee91086ed0d6830060d38ae7f3fea32760336"}],"relations":[{"type":"describes","target":"strategy-style-rotation-pair-discovery"},{"type":"describes","target":"strategy-style-rotation-emerging-leader-v3"},{"type":"describes","target":"strategy-style-rotation-semi-to-health"},{"type":"related","target":"thread-sector-fundflow"},{"type":"related","target":"principle-execution-feasibility-first"}]}
---

# 风格轮动与在役策略线

## 一句话

看板信号页的在役策略群：**3 个风格轮动策略已注册参与每日扫描，但都没有走完 lab 生命周期裁决链**（无对应 Experiment/Conclusion）——本页如实标注证据状态，防止「已注册」被误读为「已验证」。

## 演化时间线（策略注册记录）

```
2026-07-10  style-rotation-semiconductor-to-healthcare 立项：观察「医药大涨、半导体暴跌」
            单日事件假设（trigger_date 2026-07-10），maturity=validated_hypothesis 为策略 JSON 自标注，
            但仅为事件研究线索，未走回测裁决 → 未入 strategies index，不参与扫描
2026-07-13  style-rotation-signal-driven-pair-discovery v001：信号驱动的板块配对发现
            （强端疲劳 + 弱端修复 → 推断新旧板块轮动对，不预设固定配对）
2026-08-19  pair-discovery v002 DSL 化：
            疲劳端 = 20日强 + 5日斜率衰减 + 无放量 × 修复端 = 20日弱 + 5日斜率拐头 + 阳线确认 + 回撤修复
            → 配对 top3 等权净值回测；在役扫描
2026-08-21  style-rotation-emerging-leader-v3：确认式板块领导力轮动
            （长期相对强势 + 排名继续改善，≥5 个板块达高置信门槛才持仓否则空仓；
            成交额方向仅作确认字段）maturity=conditional_research_candidate，在役扫描
2026-09-04  factor 系三策略注册（见小市值线）+ factor-pe-ttm-value 注销 → 6 策略在役
2026-09-14  event-m4-volume-price（M4 量价配合）注册：事件载体、daily 扫描、validated
            （长窗 t=2.82）→ 在役 7 策略（详见[动量与反转线](thread-momentum-reversal.md)）
2026-09-16  B1 限定三策略注册（factor-overnight-return-5d / factor-acf-shortmid /
            factor-ma60-lowvol）：均 B1 长窗复核通过、全市场证伪，限定 b1_pool
            （idea_037/039/044×047，来源 QuantML 候选池，详见[候选池页](../topics/topic-quantml-trainingfree-candidates.md)）
            → 在役 10 策略；三策略的策略页建设与结论消化留待后续轮次
```

## 现状盘点（证据状态如实标注）

| 策略 | 注册状态 | 生命周期证据 | 风险提示 |
|---|---|---|---|
| [pair-discovery](../strategies/strategy-style-rotation-pair-discovery.md) | 在役扫描（v002 DSL） | **无 Experiment/Conclusion** | 「疲劳+修复」逻辑与 concl_010「动量确认时往往已追高」的教训方向相反，优先补裁决链 |
| [emerging-leader-v3](../strategies/strategy-style-rotation-emerging-leader-v3.md) | 在役扫描 | **无裁决链**，JSON 自标 research_validated | 本质是板块动量变体——[板块动量线](thread-sector-fundflow.md) 20 组合全矩阵 rejected 是其直接逆风证据 |
| [semi-to-health](../strategies/strategy-style-rotation-semi-to-health.md) | 未注册不扫描 | 单日事件观察 | 「单日轮动压力需后续交易日确认」——自身 JSON 已声明 |
| [factor-fscore-reversal](../strategies/strategy-factor-fscore-reversal.md) | 在役扫描 | concl_016（t=3.38）✓ | 周频换手成本未标定；市值正交未检验 |
| [factor-small-cap-pure / top10 / fscore4](../strategies/strategy-factor-small-cap-pure.md) | 在役扫描 | concl_033/034/038（t>4.8）✓ | 生存偏差/退市新规/流动性（小市值线） |
| [event-m4-volume-price](../strategies/strategy-event-m4-volume-price.md) | 在役扫描（daily 事件 DSL） | validated（长窗 t=2.82，样本外不降）✓ | 适用边界=合格池+质量约束，全 A 扩展 alpha 衰减（见[动量与反转线](thread-momentum-reversal.md)） |
| [factor-overnight-return-5d](../../lab/strategies/factor-overnight-return-5d/versions/v001/strategy.json) | 在役扫描（B1 限定，月频） | B1 长窗 t=3.67 / 样本外 +30.4%（结论文件未消化） | 全市场证伪；页面待建（详见[候选池页](../topics/topic-quantml-trainingfree-candidates.md)） |
| [factor-acf-shortmid](../../lab/strategies/factor-acf-shortmid/versions/v001/strategy.json) | 在役扫描（B1 限定，月频） | B1 长窗 t=2.36 / 样本外 +42.6%（结论文件未消化） | 全市场证伪；rank-IC 微负（头部集中）；页面待建 |
| [factor-ma60-lowvol](../../lab/strategies/factor-ma60-lowvol/versions/v001/strategy.json) | 在役扫描（B1 限定，月频） | B1 长窗 t=2.10（结论文件未消化） | 全市场证伪；趋势×量能过滤依赖 B1 特异效应；页面待建 |

**本线核心缺口**：风格轮动策略群是仓库里「注册在先、验证在后」的唯一区域。三个轮动策略都没有 conclusion 支撑，而它们对标的板块级证据（动量无效、资金流均值回归）整体偏负面——应作为最优先的「补验证」对象，而非新 idea 的孵化方向。

## 未试方向（新 idea 素材）

1. **给 pair-discovery 补裁决链**：v002 DSL 已可直接跑 BacktestEngine 全矩阵（疲劳端参数 × 修复端参数），对照基准=时点可得板块等权——完成后本线从「证据薄」升级为「可裁决」。
2. **emerging-leader-v3 与 concl_009 的对照裁决**：以「长期相对强势+排名加速」为因子直接进因子回测框架，检验其与已否决的 1M/3M/6M 动量的重叠度。
3. **ETF 口径移植**：若轮动逻辑要落地，参照 [concl_009](../../lab/conclusions/concl_009.json) 的建议走 ETF 池而非板块指数（ETF 双动量 Sharpe 0.44 是现成对照）。

## 相关

- [板块轮动与资金流线](thread-sector-fundflow.md)（板块级证据的来源线）
- [小市值/规模因子线](thread-small-cap-size.md)（factor 系策略的裁决链所在）
- 规律：[可执行性优先于显著性](../principles/principle-execution-feasibility-first.md)

## 来源

- [strategies/index.json](../../lab/strategies/index.json)（在役注册与注销流水）
- [pair-discovery v002 定义](../../lab/strategies/style-rotation-signal-driven-pair-discovery/versions/v002/strategy.json) / [emerging-leader-v3 定义](../../lab/strategies/style-rotation-emerging-leader-v3/versions/v001/strategy.json) / [semi-to-health 定义](../../lab/strategies/style-rotation-semiconductor-to-healthcare/versions/v20260710/strategy.json)
