---
{"id":"strategy-factor-small-cap-pure","type":"strategy","title":"小盘溢价（纯小盘 Top20）","aliases":["factor-small-cap-pure"],"status":"implemented","verdict":"validated","freshness":"fresh","verified_at":"2026-09-03","sources":[{"path":"lab/strategies/factor-small-cap-pure/versions/v001/strategy.json","sha256":"0def6c2c51c03c00895f6846ca400c16862887124fd305a4df3a7a5d8f87fd8a"},{"path":"lab/conclusions/concl_033.json","sha256":"4aac03eb2b9f08ab97f5a3d01749268df4290597a02e2d92461df4e6c3e7150f"},{"path":"lab/ideas/idea_014.json","sha256":"ef22ef4c96bc22e82adb0b2dce680a6ce66502e2dece216d21c69c01c801eedc"}],"relations":[{"type":"implements","target":"principle-size-dominance-orthogonality"},{"type":"related","target":"thread-small-cap-size"},{"type":"depends_on","target":"strategy-factor-small-cap-top10"}]}
---

# 小盘溢价（纯小盘 Top20）

## 一句话

B1 池市值最小 20 只等权月频组合，全仓库最强已验证效应的基线版（年化 85.18%，t=5.32）。

## 构成

- 信号：`market_cap asc`，Top20，月频调仓，无过滤（[strategy.json](../../lab/strategies/factor-small-cap-pure/versions/v001/strategy.json)）
- 池：B1 池（499 只，已过滤 ST/极端小盘）；基准：中证500；回测 2020-01-02 ~ 2026-08-28
- 注册：2026-09-04，每日信号扫描启用（monthly）

## 证据

[concl_033](../../lab/conclusions/concl_033.json)（exp_026）：年化 85.18%、Sharpe 2.26、超额 +78.96%/年（t=5.32, p<0.001），回撤 38.98% 优于基准 41.8%。TopN 敏感性由 [factor-small-cap-top10](strategy-factor-small-cap-top10.md)（90.25%）覆盖，效应随持股数减少单调增强。

## 下游影响

- 是 Top10 / fscore4 两个变体的母版（idea_014 证据链的锚点）
- 正交性检验（[concl_038](../../lab/conclusions/concl_038.json)）以本策略口径为强基线，否决了「亏损股困境反转」独立假设，并把 [factor-pe-ttm-value](strategy-factor-pe-ttm-value.md) 的显著超额归因到本效应
- 已知未关闭风险：B1 池生存偏差、退市新规尾部、小市值流动性（见 [lesson-b1-pool-survivorship](../lessons/lesson-b1-pool-survivorship.md)）

## 来源

[strategy.json](../../lab/strategies/factor-small-cap-pure/versions/v001/strategy.json) · [concl_033](../../lab/conclusions/concl_033.json) · [idea_014](../../lab/ideas/idea_014.json)
