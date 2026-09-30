---
{"id":"thread-value-quality","type":"thread","title":"估值与基本面质量线","aliases":["value","quality","CAPE","FSCORE","估值"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-04","sources":[{"path":"lab/ideas/idea_026.json","sha256":"3c4207b5612af864ec4dbdeb465934169606ca35fa0dab8d58c8b9420f8c6062"},{"path":"lab/ideas/idea_006.json","sha256":"56b91a9bdd9733650874b2d3436ccc1d1b018baa87e150cbbea2c21615b40168"},{"path":"lab/conclusions/concl_037.json","sha256":"50569a2ca9809ca0dab693607adac0bdcf9ec175423b92978746b62235b37d7d"},{"path":"lab/conclusions/concl_016.json","sha256":"3be466e745d2a6b25880d9498791524af8bd1c231ffeec49c07b872dfabb4d81"},{"path":"lab/conclusions/concl_024.json","sha256":"b884d4fe39e5107ad7a29ef90b7d75e091b2bd26118b2fc83e8b75c1fff1d8ed"},{"path":"lab/conclusions/concl_015.json","sha256":"8d0ec04f3d4308572915a6472810ea1c9a7307cd1bd38f1c64092f1251e073c9"},{"path":"lab/conclusions/concl_022.json","sha256":"e01789ff26d2b95bbe14e7743aa717db8aca1dfcc07afcc366224cbab129f470"},{"path":"lab/conclusions/concl_025.json","sha256":"7ae8ca05e51e21ef8924b222b18575d6af3d4eb922a69720c79f6dcd100430bc"},{"path":"lab/conclusions/concl_014.json","sha256":"1617844ad12350b0e22688e3e7252e9d0b6ceba8722e205f8f2b844a227ead6b"},{"path":"lab/ideas/idea_005.json","sha256":"ce1fcf53b2629c38da755e3160792872ed244430875548a6e464590da41550fb"},{"path":"lab/ideas/idea_007.json","sha256":"7bb994874f950a44b3ace3bfeb71984c36d7d3cf19b85a4c43f05d31e969bfbd"},{"path":"lab/ideas/idea_013.json","sha256":"108d7ccbec7af1c5aab670585c52df7a44aa8d309ab40674e158d5209676dc0d"},{"path":"lab/ideas/idea_015.json","sha256":"951e8e2f3d559bbf5da80ddd853c3f66c61737d74a6b5d70295fcb897904c352"},{"path":"lab/ideas/idea_016.json","sha256":"02675610f2337ae19efb6b14d76e4645ad3de54fc4d7d4d54fd8d3c1890ab924"},{"path":"lab/ideas/idea_024.json","sha256":"d2cf389cf9ed5229c6cf285e0e91e8995f9232dcca1bd7b481d1bd16f9973003"},{"path":"lab/ideas/idea_030.json","sha256":"411619310b1217ec21975390c72dfff5444532093e1f5fc671afdb9913446eae"}],"relations":[{"type":"describes","target":"strategy-factor-pe-ttm-value"},{"type":"describes","target":"lesson-attribution-before-conclusion"},{"type":"describes","target":"lesson-quality-as-filter"},{"type":"related","target":"principle-attribution-discipline"},{"type":"related","target":"principle-quality-as-filter"},{"type":"related","target":"thread-small-cap-size"}]}
---

# 估值与基本面质量线

## 一句话

本线产出两条不同性质的经验：**纯估值/盈利因子在 B1 池单独无效**（PE_TTM/ROA/资产增长/低Beta 全部 t<1），但**质量作为过滤器有真实增量**（FSCORE 过滤增强反转 t=2.20→3.38）；并贡献了仓库最典型的事故链——「估值效应」的显著超额实为负 PE 亏损股伪装，最终追踪到小盘溢价。

## 演化时间线（假设→证据→裁决→决策）

```
2026-08-30  idea_015(PE_TTM 代理 CAPE) → concl_015: PE_TTM asc 年化 28.30%/t=2.77「validated」（当时的裁决）
            idea_013 ROA → concl_024: 高低组均不显著，文献未复制 → rejected
            idea_007 资产增长 → concl_025: 低增长组 t=1.16、高增长组 t=1.44 两边均正 → 非因子效应，rejected
            idea_016 低Beta → concl_032: +5.64%/t=0.415 不显著（回撤 30% 优于基准，防守价值存疑但方向正）
            idea_005 低波动 → concl_020/029: 两窗口一致 +4.1~4.2%/年，t<1 不显著（回撤 20~21% vs 基准 41.8%）
            idea_024 词法密度 → concl_014: 三个代理因子全部无效，文本因子需 NLP 管道，不可测
2026-08-30  idea_025 FSCORE+反转 → concl_016: 32.54%/t=3.38 p<0.001 —— 质量作为过滤器的第一份增量证据
2026-09-03  小盘过滤变体：concl_034 (fscore≥4) / concl_035 (fscore≥6) / concl_036 (PE>0) 全部 t>4.8
2026-09-04  【本线最重要事件】idea_026 勘误改判：
            exp_008 复验发现 run 配置 order 标注与结论叙述不一致（asc/desc 记录事故）；
            四向对照（asc/desc/PE>0过滤/PE<0过滤）证明 28.06%/t=2.78 的显著超额 100% 来自负 PE 亏损股
            （限定 PE<0 后结果分毫不差；真正低估值 PE>0 仅 +4.64%/t=0.47，与 idea_006/exp_014 一致）
            → idea_026 rejected；显著收益剥离为 idea_030（亏损股困境反转）
            → [factor-pe-ttm-value 策略注销](../strategies/strategy-factor-pe-ttm-value.md)、组合关闭（2026-09-04 10:10）
2026-09-04  idea_030 → concl_037（PE<0 限定=不过滤，样本外 +27.2% 强于样本内，非过拟合形态）
            → concl_038 正交性检验：市值才是有效排序键（63.92% vs 28.06%）→ idea_030 archived 并入 idea_014
            → idea_006 独立复核：exp_014 结果精确复现，PE 因子 rejected 为 B1 池最终答案
```

## 现状盘点

- **成立**：FSCORE 作为过滤器（增强反转、过滤小盘池）；低波/低Beta 的**回撤优势**（20-30% vs 41.8%）虽无显著超额。
- **被否（B1 池最终答案）**：纯估值因子（PE_TTM t=0.47）、ROA、资产增长、词法密度（数据不可得）、CAPE（需长周期指数估值数据，数据源未解决）。
- **事故记录**：order 字段标注与叙述不一致（idea_026 勘误直接诱因）；[factor-pe-ttm-value](../strategies/strategy-factor-pe-ttm-value.md) 从 validated 到注销全程 5 天。
- **在役资产**：无本线独立策略；FSCORE 的价值体现在 [factor-fscore-reversal](../strategies/strategy-factor-fscore-reversal.md) 与 [factor-small-cap-fscore4](../strategies/strategy-factor-small-cap-fscore4.md)。

## 未试方向（新 idea 素材）

1. **FSCORE 阈值/成分敏感性**：阈值 5/6/7/8 系统对比（concl_016 next）；单项指标贡献分解——「哪个 F 分量在 A 股真正起作用」。
2. **PB-PE 联合估值**（concl_022 next_experiments）：PE 单独无效不等于估值维度全灭，但**必须先声明对市值/反转的正交性检验设计**（本线的核心教训）。
3. **CAPE 数据源突破**：中证/万得长周期指数估值（concl_013 next）——数据问题而非假设问题，挂起。
4. **质量过滤的低波组合**：低波回撤优势 + 反转进攻性的复合 → 已立种子 [seed-fscore-reversal-lowvol-combo](../seeds/seed-fscore-reversal-lowvol-combo.md)。
5. ~~纯估值/ROA/资产增长单因子~~：B1 池已关闭，除非换池（全市场）重开，勿重复立项。

## 相关

- 规律：[先归因后下结论](../principles/principle-attribution-discipline.md)、[质量作过滤器优于独立因子](../principles/principle-quality-as-filter.md)
- 教训：[归因不净酿成误判链](../lessons/lesson-attribution-before-conclusion.md)、[质量因子的过滤器价值](../lessons/lesson-quality-as-filter.md)、[B1 池生存偏差](../lessons/lesson-b1-pool-survivorship.md)

## 来源

- [idea_026 勘误记录](../../lab/ideas/idea_026.json) / [idea_006 独立复核](../../lab/ideas/idea_006.json) / [idea_030 困境反转](../../lab/ideas/idea_030.json) / [idea_005 低波动](../../lab/ideas/idea_005.json) / [idea_007 资产增长](../../lab/ideas/idea_007.json) / [idea_013 ROA](../../lab/ideas/idea_013.json) / [idea_015 PE 代理 CAPE](../../lab/ideas/idea_015.json) / [idea_016 低Beta](../../lab/ideas/idea_016.json) / [idea_024 词法密度](../../lab/ideas/idea_024.json)
- [concl_037 四向对照](../../lab/conclusions/concl_037.json) / [concl_015 原始 validated（后被勘误）](../../lab/conclusions/concl_015.json) / [concl_022 PE 复核](../../lab/conclusions/concl_022.json) / [concl_025 资产增长](../../lab/conclusions/concl_025.json) / [concl_014 词法密度代理](../../lab/conclusions/concl_014.json)
