---
{"id":"thread-macro-crossasset","type":"thread","title":"宏观/跨资产信号线","aliases":["macro","cross-asset","原油","oil","跨资产择时"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-11","sources":[{"path":"lab/ideas/idea_015.json","sha256":"951e8e2f3d559bbf5da80ddd853c3f66c61737d74a6b5d70295fcb897904c352"},{"path":"lab/conclusions/concl_040.json","sha256":"653480596d7deb538f70e2bafa7fbe11bc09ca02b6e85b539b45a72b215f1287"}],"relations":[{"type":"related","target":"topic-market-mechanics-rates"},{"type":"related","target":"thread-methodology"},{"type":"related","target":"lesson-validation-three-defenses"}]}
---

# 宏观/跨资产信号线

## 一句话

**跨资产信号进 A 股必须本地化检验，不可照搬文献方向**：油价预测 A 股（文献 Sharpe 0.599）在指数层面被证伪——文献方向的月度择时年化 0.5% vs 买入持有 10.3%，日度仅有方向相反的微弱滞后效应（R²≈0.1%）。本线目前只有一条已裁决结论，是六条主线之外的小线，但保留着 4 个有依据的未试方向。

## 演化时间线（假设→证据→裁决→决策）

```
2026-08-20  idea_015「原油预测股票收益」录入（awesome-systematic-trading 文献，Sharpe 0.599）
            数据落盘 data/macro/oil/：FRED WTI/Brent 现货日频 + 新浪 CL/OIL 期货日K + INE sc 主力日K
2026-09-11  concl_040 (exp_030)：中证500 2005-2026 指数层面检验 →
            月度择时（文献方向：油跌月后持多）年化 0.5% vs 买入持有 10.3%，Sharpe 0.13 vs 0.48，
            月度回归 t=0.5~2.1 不显著（R²<2%）；日度存在微弱滞后效应但方向与文献相反
            （油价涨→次日指数更高，t=2.1~3.6，R²≈0.1%，WTI/Brent 一致、前后半段一致）
            → 原始假设 rejected（2026-09-11，idea_015 状态 rejected）
2026-09-11  反向油动量线索（副产品）：油涨月后持多 Sharpe 0.53 vs 买入持有 0.48——
            主要来自降波动而非收益增强，列为未试方向（未裁决）
```

## 现状盘点

- **已否决**：文献方向（油跌月后持多）在 A 股为显著负超额；季度 h=60 与文献同号（油涨→未来季度收益低，corr≈-0.15）但不显著（n≈100）。
- **证据强度**：指数层面月度检验、月频影响下交易成本可忽略；2016 年后正向相关性略强（h2 t≈1.7~2.1），子样本不稳定。
- **在役资产**：无策略化；signal_032 `oil_lag_month_timing_ashare` 保留为观察信号。

## 未试方向（新 idea 素材，均出自 concl_040 next_experiments）

1. **反向油动量信号稳健性验证**：油涨月后持多的 Sharpe 优势（0.53 vs 0.48）是否稳定——降波动来源分析 + 参数敏感性（先过 [lesson-validation-three-defenses](../lessons/lesson-validation-three-defenses.md) 三道防线）。
2. **横截面化：oil beta 排序因子**：个股对油价的敏感度（油涨时谁涨得多）作横截面排序，检验是否比指数层面择时更有信息。
3. **油链行业配对轮动**：石油石化/煤炭 vs 航空/化工下游的配对轮动——与[板块资金流线](thread-sector-fundflow.md)的板块级框架可复用。
4. **供给侧/需求侧油价冲击的条件化检验**：区分供给冲击（油价↑+风险偏好↓）与需求冲击（油价↑+风险偏好↑）对 A 股的条件效应。

## 相关

- [市场机制：美债传导与利率方向](../topics/topic-market-mechanics-rates.md)（宏观背景机制页——油价是本线唯一跨资产标的，美债/利率是更宏观的分母机制）
- [方法论与护栏线](thread-methodology.md)（跨资产检验同样适用仓库护栏：非重叠采样防 t 值虚高、子样本一致性）

## 来源

[idea_015 原油预测股票收益](../../lab/ideas/idea_015.json)（含 2026-09-11 澄清 note） · [concl_040](../../lab/conclusions/concl_040.json)
