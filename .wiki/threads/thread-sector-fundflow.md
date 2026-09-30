---
{"id":"thread-sector-fundflow","type":"thread","title":"板块轮动与资金流线","aliases":["sector rotation","fund flow","板块","资金流","ETF轮动"],"status":"accepted","freshness":"fresh","verified_at":"2026-08-30","sources":[{"path":"lab/ideas/idea_003.json","sha256":"57034d8e19b6c4d954abf71190bf07af651c0a785854f33cdf51c5f7f36803e2"},{"path":"lab/ideas/idea_027.json","sha256":"055559344cf93f0e8169de755c39f9a0591b62fa31998bb93ec42b4abadbfbcf"},{"path":"lab/conclusions/concl_009.json","sha256":"fb5e8c6e0b46916dd9d35fc29e3237b25cb7730234be9f60f98587ed17205ecc"},{"path":"lab/conclusions/concl_007.json","sha256":"a36d407dc737ab2912f484c9e45e63ede96b2433d5dd7bedab9a9cd9fb5141f2"},{"path":"lab/conclusions/concl_005.json","sha256":"e441df9249adc40a057b7abccb7ef38a798a5d647d63c77f90bf876f49b5ec13"},{"path":"lab/conclusions/concl_003.json","sha256":"1d86182c6bae3fcb035ad8826d92332a91d2aeef94b943888cd92a4627f822fa"},{"path":"lab/conclusions/concl_018.json","sha256":"95fffc58903d4d72e82ef00ee7c8c862fa9afcbd51bc4615ba817be273cf982c"},{"path":"lab/ideas/idea_002.json","sha256":"1d759dee4e572cb7e17b36163bccc7c421d08fa4cbe81f792e5c5a929130ccb9"},{"path":"lab/ideas/idea_028.json","sha256":"a2cace2c869b56c141f15385407bceb7aa41d31f70fbd275009bd54df515abc4"},{"path":"lab/ideas/idea_021.json","sha256":"602180077495ebb514adb3e9fa40497b107d317c9de8661453803bf2a2e75a51"},{"path":"lab/configs/dataset/ds_sw_index_v1/v001.json","sha256":"0ac6a904851fd0b4fa55fad23232aef48eb05d0131db8ed5b2609ac16341020e"}],"relations":[{"type":"describes","target":"lesson-concentration-not-momentum"},{"type":"describes","target":"lesson-fundflow-relative-basis"},{"type":"describes","target":"lesson-significant-but-untradeable"},{"type":"describes","target":"lesson-window-sensitivity"},{"type":"related","target":"principle-execution-feasibility-first"},{"type":"related","target":"thread-methodology"}]}
---

# 板块轮动与资金流线

## 一句话

用户观察驱动的板块级验证线，四连败但沉淀了三条高价值方法论：**资金流必须用相对量口径**（concl_007 validated）、**显著≠可执行**（当日防御效应 T+1 捕捉不到）、**资金集中度是真实现象但不可交易**；板块落地的更优口径是 ETF 双动量（Sharpe 0.44，尚未策略化）。

## 演化时间线（假设→证据→裁决→决策）

```
2026-08-20  idea_002 银行↔科技跷跷板（用户观察）
            concl_003: 近 1 年负相关 -0.379 成立，但长期 +0.059 不成立（inconclusive，口径冲突）
            concl_004: 10 年长历史全期相关 +0.235 为正，2014-2023 各段均正——结构性假设 rejected
            concl_005（concl_004 更正版）：负相关是 2024 起的风格周期现象；
              但「科技大跌日银行当日相对基准跑赢」是 10 年稳定结构（三段 t 全部 >10）——
              仅当日有效、次日 t=0.12 无延续、T+1 next_open 不可执行 → 命题 rejected，现象转观察项
2026-08-20  idea_027 板块资金流持续性（用户观察）→ concl_006: 成交额占比口径下 flow 自相关 -0.19（负），
            连续流入后继续流入概率 35.5% < 无条件 42.9%，流入后未来 5 日超额为负 → rejected（均值回归）
2026-08-20  concl_007（validated 方法论）：绝对量 vs 相对量口径对照——
            绝对量混入大盘成分，出现与相对量方向相反的伪信号；资金流判别必须用占比/去除大盘口径
2026-08-25  idea_003 板块动量 → concl_009/010: 20 组合全矩阵无一显著 + 集中度洞察
            （Top5 成交额占比 2014-17 ~35% → 2026 55.6%，集中加剧但龙头轮动快、追高滞后，不转化为动量收益）
2026-08-21  idea_028 缩量上涨见顶（用户观察）
            concl_008: 2014-2026 全期 BacktestEngine 口径成立且极显著（超额 -25.8bp/5日, t=-8.07）✓
            concl_017: 2020-2026 B1 池 panel 分组完全不显著（t=0.54）✗
            → 同一命题两个区间结论相反（见 lesson-window-sensitivity），idea_028 按 2020-2026 口径 rejected；
              但 concl_017 的意外发现「缩量下跌组 t=17.65」催生 idea_029（后被 concl_041 证伪，见动量反转线）
2026-08-30  idea_029 缩量下跌反弹立项（concl_018: t=1.32 不显著）→ 2026-09-12 concl_041 干净回测 rejected
```

## 现状盘点

- **成立（方法论级）**：资金流相对量口径（concl_007）；「资金向少数板块集中且逐年加剧」作为盘面复盘观察项；「科技大跌日银行当日相对跑赢」作为盘后观察项（不可交易）。
- **被否**：板块动量（20 组合）、资金流持续性、银行↔科技跷跷板（作为结构）、缩量上涨见顶（2020-2026 口径）。
- **已有但未策略化的资产**：ETF 双动量 Top2 月频（Sharpe 0.44，`lab/backtests/etf_rotation_validation/`，见 [concl_009 applicable_conditions](../../lab/conclusions/concl_009.json)）——板块落地优先口径，从未走完生命周期注册。
- **在役资产**：无直接策略；风格轮动策略群见[风格轮动线](thread-style-rotation.md)。
- **口径悬案**：concl_008（全期成立）vs concl_017（2020-2026 不成立）从未仲裁——缩量上涨命题的区间敏感性未归档结论。
- **数据边界**：本线板块回测的数据集声明为 [ds_sw_index_v1](../../lab/configs/dataset/ds_sw_index_v1/v001.json)（申万一级行业日线，本地 `sw_daily.parquet` 1999~2026，字段 date/close，未复权，交易日历 trade_dates_sina；声明回测窗口 2014-01-01~2026-08-18，数据版本 `sw_daily_parquet_20260818`）——与 concl_009/010 板块动量全矩阵的验证窗口（2014-02~2026-08）一致，这批结论均受该数据版本约束；`sw_daily.parquet` 滞后刷新的前置需求见[动量反转线未试方向](thread-momentum-reversal.md)。

## 未试方向（新 idea 素材）

1. **ETF 双动量策略化**：把 Sharpe 0.44 的 ETF 轮动走完 Signal→Experiment→Conclusion 生命周期并考虑注册——这是本线唯一「有正证据但没走完流程」的资产（[idea_021](../../lab/ideas/idea_021.json) 板块/国家 ETF 配对已录入待验证）。
2. **协整配对（低回撤高夏普通道）**：QuantML B8 候选（[idea_043](../../lab/ideas/idea_043.json)）2026-09-15 已测——[concl_057](../../lab/conclusions/concl_057.json) **partially_validated**：W30 快窗口 corr0.7_z1.5 年化 13.6%/Sharpe 1.41/回撤 -7.0%（vs B1 等权持有 19.0%/0.92/-29.3%）——绝对收益弱于持有，但风险调整后显著占优；A 股融券受限只能做多头腿。未注册，与 idea_021 同属「配对族」待用户决定。
2. **12M-1M 长窗 + 集中度因子复合**（concl_010 next）：concl_010 明确「需先有正向样本外证据，当前证据不支持立即立项」→ 只能作为种子观察，勿直接立项。
3. **风格周期条件化跟踪**：跷跷板负相关限定 2024+ 窗口的前向跟踪（concl_005 next）——观察项升级为周期性信号的路径。
4. **领涨板块月度切换频率显式计数**（concl_010 next）：验证「龙头轮动快」这一解释性推断，成本低。
5. ~~板块月度动量、资金流延续、缩量上涨~~：已关闭，新 idea 若含这些成分须引用本页说明差异。

## 相关

- 规律：[可执行性优先于显著性](../principles/principle-execution-feasibility-first.md)、[A股反转成立动量不成立](../principles/principle-reversal-over-momentum.md)
- 教训：[集中度≠动量](../lessons/lesson-concentration-not-momentum.md)、[资金流相对量口径](../lessons/lesson-fundflow-relative-basis.md)、[显著但不可执行](../lessons/lesson-significant-but-untradeable.md)、[区间敏感性](../lessons/lesson-window-sensitivity.md)

## 来源

- [idea_002 跷跷板](../../lab/ideas/idea_002.json) / [idea_027 资金流](../../lab/ideas/idea_027.json) / [idea_028 缩量上涨](../../lab/ideas/idea_028.json)
- [concl_005 跷跷板长历史](../../lab/conclusions/concl_005.json) / [concl_003 跷跷板口径冲突首检](../../lab/conclusions/concl_003.json) / [concl_006 资金流](../../lab/conclusions/concl_006.json) / [concl_007 口径对照](../../lab/conclusions/concl_007.json) / [concl_008 缩量上涨全期](../../lab/conclusions/concl_008.json) / [concl_017 panel 口径](../../lab/conclusions/concl_017.json) / [concl_010 集中度洞察](../../lab/conclusions/concl_010.json) / [concl_018 缩量反弹原回测（后被勘误）](../../lab/conclusions/concl_018.json)
