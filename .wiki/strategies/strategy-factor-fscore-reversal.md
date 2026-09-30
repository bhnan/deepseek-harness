---
{"id":"strategy-factor-fscore-reversal","type":"strategy","title":"FSCORE + 短期反转（周频 Top10）","aliases":["factor-fscore-reversal","FSCORE反转"],"status":"implemented","verdict":"validated","freshness":"fresh","verified_at":"2026-09-13","sources":[{"path":"lab/strategies/factor-fscore-reversal/versions/v001/strategy.json","sha256":"6166f44332b7fa540214f9ecf05bf772bf6b842df96b0e34c6c38d2ba6c6bd13"},{"path":"lab/conclusions/concl_016.json","sha256":"3be466e745d2a6b25880d9498791524af8bd1c231ffeec49c07b872dfabb4d81"},{"path":"lab/ideas/idea_025.json","sha256":"b3744e92a13f7f52b83ad1de8d7247861f71b3455f82579a8ce023e29fa9e8f5"},{"path":"docs/trading analysis/2026-09-13_FSCORE短期反转策略验证总结.md","sha256":"a6df5a450ed08fb60fa87c4a82e757b7dee293ee553c27e53a13d569845d7467"}],"relations":[{"type":"implements","target":"principle-quality-as-filter"},{"type":"implements","target":"principle-reversal-over-momentum"},{"type":"related","target":"thread-momentum-reversal"},{"type":"related","target":"thread-value-quality"},{"type":"related","target":"lesson-b1-pool-survivorship"}]}
---

# FSCORE + 短期反转（周频 Top10）

## 一句话

「好公司 + 短期跌多」：FSCORE≥6 过滤后取 5 日跌幅最大 10 只，周频——比纯反转年化高 5.8pp、t 从 2.20 升到 3.38、回撤降 7.6pp 的增强版反转。

## 构成

- 信号：filter `fscore >= 6` × `return(5) asc`，Top10，**周频**调仓，B1 池（[strategy.json](../../lab/strategies/factor-fscore-reversal/versions/v001/strategy.json)）
- 机制假设：纯反转可能买到基本面坏死的「黑暗期」公司；质量过滤保证超跌股是「错杀」而非「该死」
- 注册：2026-09-04，扫描启用（weekly）

## 证据

[concl_016](../../lab/conclusions/concl_016.json)（exp_009）：年化 32.54%、Sharpe 1.071、超额 +26.21%/年（t=3.38, p<0.001）、回撤 33.9%。对照纯反转 [concl_012](../../lab/conclusions/concl_012.json)/[concl_019](../../lab/conclusions/concl_019.json)（26.72~26.85%，t=2.20~2.22，回撤 41.5%）。[concl_041](../../lab/conclusions/concl_041.json) 干净回测中纯反转对照再次确认 t=3.01——反转本身稳健，质量过滤是增量而非幸存。

**⚠️ 2026-09-13 全市场证伪（补上缺失的"阶段二"验证）**：[FSCORE+短期反转验证总结](../../docs/trading%20analysis/2026-09-13_FSCORE短期反转策略验证总结.md)（2025-09-11~2026-09-11 同一 1 年窗口）——B1 池 +33.17%（t=1.41，方向对、短窗口不显著）；**全市场 5550 只 -38.13%（t=-1.48，失效并反向）；全市场剔除微盘（市值≥30亿）4231 只 -49.33%（t=-1.90，更差）**。判定：**该策略仅在 B1 精选池内有效，无全市场推广性**；失效根源不是微盘壳，而是全市场"5 日跌幅最大"抓到的是暴雷/退市/连续跌停的"飞刀"（跌了还会继续跌）。与 idea_014 属同一规律（精选池 alpha 进含垃圾的全市场即消失/反向）。

## 下游影响

- 「质量作过滤器」规律的最强证据 → [principle-quality-as-filter](../principles/principle-quality-as-filter.md)
- **池子边界（必须连带引用）**：validated 结论只对 B1 池负责，全市场推广已被证伪 → [lesson-b1-pool-survivorship](../lessons/lesson-b1-pool-survivorship.md)、[principle-b1-pool-boundary](../principles/principle-b1-pool-boundary.md)；"剔除垃圾股不是万能键"（对反转类，垃圾的破坏来自跌停/退市的飞刀而非单纯微盘）
- 高换手（约 45x/年）与"全市场飞刀"两大痛点催生了事件驱动调仓框架（[事件驱动调仓框架（开发 Wiki）](../../.devwiki/topics/topic-event-driven-rebalance.md)），但其 H1 参数也未达量化验收
- 未清账（新增 idea 前必须知道）：①周频换手成本 0 计算，净超额未标定；②超跌池与小盘暴露的重叠未做正交检验（concl_016 failure_conditions 自己点名）
- 增强方向已被证伪的一条：量比/缩量类过滤负增量（[lesson-volume-filter-no-increment](../lessons/lesson-volume-filter-no-increment.md)），勿再试

## 来源

[strategy.json](../../lab/strategies/factor-fscore-reversal/versions/v001/strategy.json) · [concl_016](../../lab/conclusions/concl_016.json) · [idea_025](../../lab/ideas/idea_025.json) · [2026-09-13 全市场证伪总结](../../docs/trading%20analysis/2026-09-13_FSCORE短期反转策略验证总结.md)
