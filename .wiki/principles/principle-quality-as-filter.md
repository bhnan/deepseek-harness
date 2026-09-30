---
{"id":"principle-quality-as-filter","type":"principle","title":"质量因子作过滤器优于作独立因子","aliases":["过滤规律"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-03","sources":[{"path":"lab/conclusions/concl_016.json","sha256":"3be466e745d2a6b25880d9498791524af8bd1c231ffeec49c07b872dfabb4d81"},{"path":"lab/conclusions/concl_034.json","sha256":"7d1a785cd5ff4d8d94ebebc2f5a53c72c4604c4029c168ec9e758852e178823e"}],"relations":[{"type":"verified_by","target":"lesson-quality-as-filter"},{"type":"verified_by","target":"lesson-defensive-factors-value"},{"type":"related","target":"thread-value-quality"}]}
---

# 质量因子作过滤器优于作独立因子

## 规律陈述

质量/估值类指标（FSCORE、PE>0、低波动）在 B1 池作为**独立排序键**全部不显著，但作为**已知有效池的条件过滤器**反复产生增量：FSCORE≥6 增强反转（t 2.20→3.38，回撤 -7.6pp）、fscore≥4 对小盘几乎无损、低波/低Beta 提供回撤优势。角色决定价值。

## 适用条件

- 在已验证的有效池（小盘、超跌反弹池）内做二道筛选
- 过滤条件必须有机制方向（留「错杀」剔「该死」），而非两端都试挑好的（亏损池过滤是负增量，concl_039）

## 失效模式

- 池子本身已高度同质时过滤失效（concl_034 limitations：「fscore>=4 在 B1 池过滤效果有限」）
- 过滤过强牺牲收益（fscore6 版 85→70%）——增量与容量是权衡，不是免费午餐
- 「增强类」过滤未必有增量：量比过滤被同参对照证伪（concl_041）——**过滤器也要过归因纪律**

## 佐证

[lesson-quality-as-filter](../lessons/lesson-quality-as-filter.md)（完整证据表）、[factor-fscore-reversal](../strategies/strategy-factor-fscore-reversal.md)、[factor-small-cap-fscore4](../strategies/strategy-factor-small-cap-fscore4.md)

## 对新 idea 的启发

1. 单因子回测被拒后，自动进入「过滤器候选池」而非废弃——二次利用是本仓库已被验证的模式。
2. 复合策略设计顺序：先固定已验证的排序键（市值/反转），再用质量类做条件筛——顺序反了就变成给弱因子找借口。
3. 防守类因子（低波/低Beta）按「回撤优化器」角色进入组合设计，不按 alpha 角色。

## 来源

[concl_016](../../lab/conclusions/concl_016.json) / [concl_034](../../lab/conclusions/concl_034.json) / [concl_035](../../lab/conclusions/concl_035.json) / [concl_039](../../lab/conclusions/concl_039.json)
