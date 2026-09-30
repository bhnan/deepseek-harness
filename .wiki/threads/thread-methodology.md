---
{"id":"thread-methodology","type":"thread","title":"方法论与护栏线","aliases":["methodology","护栏","回测规范"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-12","sources":[{"path":"README.md","sha256":"d4e6211594080843929b68708e164d6655d64e3789747ba2a78839cb30eb4b66"},{"path":"lab/conclusions/concl_041.json","sha256":"d3b4baa60cd8e4f856f30c0dff82a3fe3a7697e26d39806ac33a057e6879f49e"},{"path":"lab/conclusions/concl_007.json","sha256":"a36d407dc737ab2912f484c9e45e63ede96b2433d5dd7bedab9a9cd9fb5141f2"},{"path":"lab/conclusions/concl_018.json","sha256":"95fffc58903d4d72e82ef00ee7c8c862fa9afcbd51bc4615ba817be273cf982c"},{"path":"lab/ideas/idea_029.json","sha256":"6992b0014c08d5f28d19bb4c115dd2c0446bdefa4e593dcec450ae74de49fe6a"},{"path":"lab/ideas/idea_014.json","sha256":"ef22ef4c96bc22e82adb0b2dce680a6ce66502e2dece216d21c69c01c801eedc"},{"path":"lab/ideas/idea_009.json","sha256":"c914adf9095d5bb69526a3bd2aea2ef7c4f6382428903de1fd70657f207f0414"},{"path":"lab/ideas/idea_010.json","sha256":"08d2bd1532fd0e9a16180262321231ad8db297fdba871a51c2cfc29adcd39c3c"},{"path":"lab/ideas/idea_011.json","sha256":"b17bf506f30c2e96865457bb1cd41190c371ca4c28d0e5c0a34ec3f5b237931b"}],"relations":[{"type":"describes","target":"lesson-volume-filter-no-increment"},{"type":"describes","target":"lesson-b1-pool-survivorship"},{"type":"describes","target":"lesson-window-sensitivity"},{"type":"describes","target":"lesson-significant-but-untradeable"},{"type":"describes","target":"lesson-fundflow-relative-basis"},{"type":"related","target":"principle-attribution-discipline"},{"type":"related","target":"principle-execution-feasibility-first"}]}
---

# 方法论与护栏线

## 一句话

不是一条「策略」主线，而是**其他五条线在验证过程中踩坑后沉淀的验证纪律**：仓库的回测护栏（as_of 视图 / t+1 两阶段 / 泄漏自检 / 样本内外切分 / 全矩阵全报）是硬约束，而本线记录的是护栏之外、靠事故换来的软规则。

## 沉淀时间线（事故→规则）

```
事故 1｜口径混入系统性成分（2026-08-20）
  concl_006/007：板块资金流用绝对成交额会混入大盘放量，产生与相对量方向相反的伪信号
  → 规则：资金流/份额类信号一律用相对量（占比）口径，并做两口径对照
  → [lesson-fundflow-relative-basis](../lessons/lesson-fundflow-relative-basis.md)

事故 2｜收盘后可知的现象当信号（2026-08-20）
  concl_005：科技大跌日银行当日跑赢，10 年三段 t>10 极显著——但次日无延续（t=0.12），T+1 next_open 无法捕捉
  → 规则：显著性检验之外必须过「可执行性检查」：信号时点 → 最早可成交时点 → 该区间是否有延续
  → [lesson-significant-but-untradeable](../lessons/lesson-significant-but-untradeable.md)

事故 3｜同命题不同区间结论相反（2026-08-21~30）
  concl_008（2014-2026 全期：缩量上涨见顶极显著 t=-8.07）vs concl_017（2020-2026：t=0.54 不显著）
  → 规则：裁决前声明主验证区间并做分段稳健性；区间敏感的命题按「最保守区间」裁决
  → [lesson-window-sensitivity](../lessons/lesson-window-sensitivity.md)

事故 4｜统计假象 + 产物丢失 + 误指（2026-08-30 → 09-12，最严重的一次）
  concl_017 的「缩量下跌 t=17.65」未处理截面相关与 5 日重叠窗口（假显著）→ 立项 idea_029；
  concl_018 的 backtest_path 误指 idea_004 的产物；idea_029 原始引擎产物丢失
  → 2026-09-12 干净回测（exp_035/concl_041，护栏全过）：t=1.35 不显著 + rank-IC 为负 +
    对照纯反转 t=3.01——量比过滤负增量，rejected
  → 规则：①横截面统计先处理重叠窗口/截面相关再谈 t 值；②结论里的 backtest_path 必须指向真实产物；
    ③被质疑的旧结论用「干净复测 + 同参对照」仲裁，而不是争论旧数字
  → [lesson-volume-filter-no-increment](../lessons/lesson-volume-filter-no-increment.md)

事故 5｜显著超额来自错误成分（2026-08-30 → 09-04）
  idea_026 PE_TTM「估值效应 validated」（28.06%/t=2.77）→ 四向对照发现 100% 来自负 PE 亏损股
  → 策略注销（factor-pe-ttm-value）；剥离子假设 idea_030 又被正交检验归并入小盘（concl_038）
  → 规则：显著超额必做成分归因（多头端是什么）+ 对已知强因子（市值/反转）做正交检验，然后才允许「效应成立」表述
  → [lesson-attribution-before-conclusion](../lessons/lesson-attribution-before-conclusion.md)、[principle-attribution-discipline](../principles/principle-attribution-discipline.md)

决策记录｜豁免全市场验证（2026-09-04）
  idea_014 用户决策：基于 B1 池 6 配置证据链（t 全部>4.3）豁免阶段二全市场验证，定案 validated
  → 残余风险（生存偏差/退市新规）记录在 limitations，属「知情豁免」而非风险消除
  → [lesson-b1-pool-survivorship](../lessons/lesson-b1-pool-survivorship.md)

惯例｜结论不可变的补充模式
  结论对象不可变 → 对同一实验的新洞察用「新增补充结论」（concl_010 是 concl_009 的补充版、
  concl_005 是 concl_004 的更正版），不覆盖原对象
```

## 现状盘点

- **硬护栏**（仓库已有，[README §5](../../README.md)）：as_of 视图物理隔离 / t+1 两阶段执行 / 泄漏自检 / 样本内外切分 / 全矩阵全报。
- **软规则**（本线沉淀，Agent 验证设计时必须过一遍）：口径纯度 → 可执行性 → 区间稳健性 → 截面统计修正 → 成分归因/正交 → 知情豁免留痕。
- **框架已知局限**（设计层面，改动属工程需求）：market_cap 无法作前置过滤器（引擎仅在因子名匹配时加载，concl_038 limitations）、日历/事件类策略无回测框架（[idea_009](../../lab/ideas/idea_009.json) / [idea_010](../../lab/ideas/idea_010.json) / [idea_011](../../lab/ideas/idea_011.json) suspended）。

## 未试方向（方法论改进素材）

1. **换手成本标定模板**：concl_016/019 的 t 值全部按 0 成本计算——建一个标准化的成本敏感性步骤（如 ±10/20/30bp），让「净超额是否显著」成为结论文案必填项。
2. **重叠窗口统计工具化**：把 concl_041 用到的截面相关修正固化成脚本，避免下一个 t=17.65。
3. **持仓重叠度时序分析**（concl_038 next_experiments）：判断「新因子」与在役策略是否同一暴露的日常工具。
4. **样本外衰减审计模板**（新，QuantML 元规律 4「因子样本外衰减约 50%」的落地）：对已验证因子（004/014/025）用 `in_sample_end` 分段重跑并量化衰减率，作为新因子上线前验收条款——详见[候选池页](../topics/topic-quantml-trainingfree-candidates.md)（六条元规律 1–6 可并入本线软规则清单）。

## 相关

- 全部方法论教训：[量比过滤与复现纪律](../lessons/lesson-volume-filter-no-increment.md)、[显著但不可执行](../lessons/lesson-significant-but-untradeable.md)、[区间敏感性](../lessons/lesson-window-sensitivity.md)、[资金流口径](../lessons/lesson-fundflow-relative-basis.md)、[B1 池边界](../lessons/lesson-b1-pool-survivorship.md)
- 规律：[先归因后下结论](../principles/principle-attribution-discipline.md)、[可执行性优先于显著性](../principles/principle-execution-feasibility-first.md)

## 来源

- [idea_029 事故澄清记录](../../lab/ideas/idea_029.json)（四条澄清完整记录了统计假象/血缘/误指/产物丢失）
- [concl_041 干净回测](../../lab/conclusions/concl_041.json) / [concl_018 原回测（误指产物）](../../lab/conclusions/concl_018.json) / [concl_007 口径对照](../../lab/conclusions/concl_007.json) / [concl_005 可执行性分析](../../lab/conclusions/concl_005.json)
- [README §5 策略生命周期与护栏](../../README.md)
