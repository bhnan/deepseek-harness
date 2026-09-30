---
{"id":"lesson-b1-pool-survivorship","type":"lesson","title":"B1 池边界：生存偏差与知情豁免决策","aliases":["B1池","生存偏差"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-13","outcome":"mixed","sources":[{"path":"lab/ideas/idea_014.json","sha256":"ef22ef4c96bc22e82adb0b2dce680a6ce66502e2dece216d21c69c01c801eedc"},{"path":"lab/conclusions/concl_037.json","sha256":"50569a2ca9809ca0dab693607adac0bdcf9ec175423b92978746b62235b37d7d"},{"path":"lab/conclusions/concl_041.json","sha256":"d3b4baa60cd8e4f856f30c0dff82a3fe3a7697e26d39806ac33a057e6879f49e"},{"path":"docs/trading analysis/2026-09-13_FSCORE短期反转策略验证总结.md","sha256":"a6df5a450ed08fb60fa87c4a82e757b7dee293ee553c27e53a13d569845d7467"}],"relations":[{"type":"related","target":"thread-small-cap-size"},{"type":"related","target":"thread-methodology"},{"type":"describes","target":"strategy-factor-small-cap-pure"},{"type":"describes","target":"strategy-factor-fscore-reversal"}]}
---

# B1 池边界：生存偏差与知情豁免决策

## 教训一句话

仓库几乎全部结论都建立在 B1 池（499 只现存股票）上——**它过滤了退市样本，小盘/亏损类结论天然带生存偏差**；2026-09-04 用户对小盘溢价做出「豁免全市场验证」的知情决策，这是正确的处理方式：偏差不被消除，但被记录、被知情接受。

## 上游证据

- 各结论 limitations 反复出现的固定条目：「B1 池仅 499 只，非全市场」「生存偏差」「B1 池成分股会定期调整」（[concl_033](../../lab/conclusions/concl_033.json)、[concl_041](../../lab/conclusions/concl_041.json) 等）
- [idea_014 裁决定案](../../lab/ideas/idea_014.json)：「用户决策豁免阶段二全市场验证，基于 B1 池证据链定案 validated（6 个配置 t 全部>4.3）。残余风险已在各 conclusion limitations 记录」
- 受影响最大的结论类型：小盘溢价（正面偏差：活下来的小票夸大溢价）、亏损股（[concl_037](../../lab/conclusions/concl_037.json)：退市新规尾部风险未计入）、缩量类（窄样本）
- **⚠️ 2026-09-13 全市场证伪实锤**（[FSCORE+反转验证总结](../../docs/trading%20analysis/2026-09-13_FSCORE短期反转策略验证总结.md)）：同一逻辑同一窗口——B1 池 +33.17%（t=1.41）→ 全市场 5550 只 **-38.13%**（t=-1.48 失效并反向）→ 全市场剔除微盘 4231 只 **-49.33%**（t=-1.90 更差）。**"精选池验证通过 ≠ 全市场可用"被同一池内/池外对照直接证明**；且剔除微盘救不回来说明失效根源不是微盘壳，而是全市场"5 日跌幅最大"抓到的暴雷/退市"飞刀"。

## 归因

B1 池是工程上的可用池（数据齐、护栏可跑），不是无偏样本池。小盘溢价 +28pp 量级的效应即使打对折也依然显著——豁免在效应量级极大时是合理的风险交换；但同类豁免**不可默认推广**到量级 +5% 类的效应。FSCORE+反转（B1 内 +33%、全市场 -38%）进一步证明：**池子过滤掉的不仅是"垃圾微盘"，还有"跌停/退市式飞刀"**——反转类策略对池子尤其敏感，因为"跌幅最大"在含垃圾的池子里抓到的多是正在崩坏的股票。

## 下游影响

- 小市值线三策略（[pure](../strategies/strategy-factor-small-cap-pure.md)/[top10](../strategies/strategy-factor-small-cap-top10.md)/[fscore4](../strategies/strategy-factor-small-cap-fscore4.md)）带着已声明的偏差在役
- 全市场验证从「必做」变为「可选项」，触发条件：小盘风格长期逆风或退市执行收紧（concl_039 failure_conditions）
- 遗留工程点：market_cap 无法作前置过滤器（引擎限制，concl_038 limitations），全市场复验前需先解决

## 可迁移规则（下次怎么做）

1. 每个结论的 limitations 必须声明池子边界；引用结论时连带引用其边界。
2. 「豁免验证」只在效应量级 >> 偏差可能量级时允许，且必须留下决策记录（谁、何时、为什么）。
3. 比较两个结论的效应强弱前，先确认两者池子一致（concl_041 的对照之所以有效，正因同池同参）。
4. **「精选池验证通过 ≠ 全市场可用」是默认假设**：阶段二（全市场）验证不可省，除非像 idea_014 那样有明确的知情豁免记录；豁免一旦给出，池内结论就永远不能声称池外有效（FSCORE+反转正是踩了这个坑——见 [strategy-factor-fscore-reversal](../strategies/strategy-factor-fscore-reversal.md)）。

## 相关

[小市值线](../threads/thread-small-cap-size.md) · [方法论与护栏线](../threads/thread-methodology.md) · [FSCORE+反转策略](../strategies/strategy-factor-fscore-reversal.md)

## 来源

[idea_014 裁定记录](../../lab/ideas/idea_014.json) / [concl_037](../../lab/conclusions/concl_037.json) / [concl_041](../../lab/conclusions/concl_041.json) / [2026-09-13 全市场证伪总结](../../docs/trading%20analysis/2026-09-13_FSCORE短期反转策略验证总结.md)
