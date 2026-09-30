---
{"id":"topic-quantml-trainingfree-candidates","type":"topic","title":"无训练量化方法候选池（QuantML 560 篇评估）","aliases":["QuantML","无训练方法","候选池","因子候选"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-15","sources":[{"path":"docs/trading analysis/2026-09-15_QuantML无训练方法A股落地评估.md","sha256":"c79dde37596d65b69cdf5220fd2713875de33208c97d59e3b838b89475d1b6a4"},{"path":"lab/ideas/idea_036.json","sha256":"8cb776d5d0456809dcfa57ada2450697dd83da3c2176093d5d57b45a1fad3eef"},{"path":"lab/ideas/idea_038.json","sha256":"574e2959bc69f17bbe59cdc1a07206499c1b197b7d3d0e0173dd61151aac4cdf"},{"path":"lab/ideas/idea_040.json","sha256":"87181f1d1da31a0c309d7bf6781a5602f46230da0c3126f422d4644182d70e3a"},{"path":"lab/ideas/idea_041.json","sha256":"fd08dbf6323391911a2bb7997bce3a3043ea5877cd103ba0fbb534f2690a15f9"},{"path":"lab/ideas/idea_042.json","sha256":"6eaf0f96e3a5673e11117acb194bb85eddfb8151e1019d6ecd169a4c73776c7d"},{"path":"lab/ideas/idea_043.json","sha256":"964967c7dc8234835d46e88820f7bc8b9e1c24076e4c8a9e0b490000b458c6f1"},{"path":"lab/ideas/idea_045.json","sha256":"dd9110c557f346042d1eb46d98be5ec35ff0db7841860996a3ea90093dbacd96"},{"path":"lab/conclusions/concl_054.json","sha256":"5bb88579957dbc6faf4e037fe0ab0895b52c02fac5ef0a0e370eb889a0ff58c9"},{"path":"lab/conclusions/concl_055.json","sha256":"e20460172ac6b32e74cabf5f0b673ffed6f7e085fcd234bc452d4b3b9324cf80"},{"path":"lab/conclusions/concl_056.json","sha256":"b9146ecd537ec1a8cba7d475465b03be10bdbd0ea374d3eed0811bfc4e6a3af8"},{"path":"lab/conclusions/concl_057.json","sha256":"a883aef0e55059ad2e4bb08d43b73fd7b1fd49b25a88e1793035b139908207b3"}],"relations":[{"type":"related","target":"thread-momentum-reversal"},{"type":"related","target":"thread-value-quality"},{"type":"related","target":"thread-small-cap-size"},{"type":"related","target":"thread-sector-fundflow"},{"type":"related","target":"thread-methodology"}]}
---

# 无训练量化方法候选池（QuantML 560 篇评估）

## 一句话

QuantML 560 篇通读（189 篇无训练，102 个实质方法）映射到本系统（B1 池横截面因子回测 + 事件回测 + 模拟组合）的**落地分级清单**。六条元规律与本实验室既有结论高度一致（**反转易得、动量难寻；因子样本外衰减约 50%；等权是最强基准**）。截至 2026-09-16，**B 级 8 项已测 6 项**（MIF 隔夜→validated 注册、ACF→参数翻案后注册、Amihud→小盘影子 rejected、SCC→rejected、样本熵/鳄鱼线→inconclusive、协整配对→partially_validated），A 级 4 项已测 3 项（MA60 趋势→注册、残差动量重测→rejected、量能→无增量），全部遵循「B1 长窗复核 + 全市场证伪」纪律——本文是候选池总账，不构成已验证结论。

## 六条元规律（可直接作为验证纪律）

1. 先过四道朴素基准：随机游走、HAR/简单线性、1/N 等权、OLS 闭式解。
2. 增益优先去数据、特征、执行、验证里找，而不是换更大的模型。
3. 估计误差是主要敌人：期望收益几乎不可估、协方差可估 → 收缩/约束/等权。
4. 假设约 **50% 的样本外衰减**，强制多重假设检验校正。
5. 成本与容量决定 Alpha 能否兑现（本系统回测已含 t+1、涨跌停、护栏与成本估算）。
6. 按时间尺度和 regime 用因子：估值管长期、技术/情绪管中短期。

> 与[方法论与护栏线](../threads/thread-methodology.md)的既有软规则（口径纯度→可执行性→区间稳健性→截面统计修正→成分归因）互补：元规律 4/5 是「样本外衰减审计（A9）」与成本标定的外部依据，可直接作为新因子上线前的验收条款。

## 本系统能力对照（能测什么）

- **已有**：横截面因子回测（return/volatility/ma_ratio/high_gap/pos_ratio/volume_ratio/amount_ratio/beta/resid_momentum/pe_ttm/fscore/roa/market_cap/asset_growth/sector_rank/sector_slope/up_closes/drawdown_recovered/slope_decay/slope_repair 等；filter AND/OR/NOT；行业中性化；quantiles）、rank-IC/ICIR/因子相关诊断、护栏（as_of/t+1/PIT）、样本内外分段、lab-sync 全链路。
- **没有**：分钟/tick 数据、北向资金、分析师一致预期、债券/商品行情、搜索量/股吧情绪、逐笔主买主卖——D 级方法（美股微观结构/加密/缺数据类）因此整体不适用。

## 落地分级清单摘要

| 级 | 数量 | 代表方法 | 2026-09-16 状态 |
|---|---|---|---|
| A（直接能测） | ~10 | 短期反转（已 validated）、时序动量 vs 均线趋势对照、低波/β 异象 BAB、残差动量、量能因子、52 周高点、盈余公告漂移（pre-EAD 主导）、FSCORE、衰减审计、行业中性化全家桶 | MA60 趋势已注册（[策略页](../strategies/strategy-factor-ma60-lowvol.md)）；残差动量重测 rejected（[concl_042](../../lab/conclusions/concl_042.json)）；量能无增量（concl_044/046）；BAB/A7/A9 未测 |
| B（加 metric 或小脚本） | ~8 | MIF 隔夜、网络中心度 SCC/TCC（文档最强 IC 9.88%/ICIR 3.49）、联合动量 VMCM（RankIC 6.4%/ICIR 4.0）、均线收敛 ACF、Amihud 非流动性、样本熵择时、鳄鱼线择时、协整配对多头版 | **6/8 已测**：MIF→validated 注册、ACF→翻案后注册、Amihud→小盘影子 rejected、SCC→rejected、样本熵/鳄鱼线→inconclusive、配对→partially_validated；VMCM draft 未测 |
| C（缺数据/工程量大） | ~8 | 傅里叶谱 PmS、宏观动量/DAR4020、Kaufman 缺口动量、Hopfield 模式匹配、AlphaEvolve 公式挖掘、北向增强、因子择时、K 线形态大样本 | 远期池，未动 |
| D（不适用） | — | 美股微观结构（DeepLOB/逐笔）、加密另类市场、缺数据源类、全部需训练类（352 篇 ML/DL/LLM） | 与 A 股 T+1/涨跌停机制不兼容 |

## 候选落地总账（2026-09-15/16，按候选编号）

| 候选 | 假设 | 结论 | 裁决 | 落点 |
|---|---|---|---|---|
| A2 均线趋势 × 量能 | idea_044×047 | [concl_043/045/047/048](../../lab/conclusions/concl_043.json) | 长窗 t=2.10 → **注册**（inconclusive/testing） | [strategy-factor-ma60-lowvol](../strategies/strategy-factor-ma60-lowvol.md) |
| A4 残差动量（行业中性） | idea_046 | [concl_042](../../lab/conclusions/concl_042.json) | rejected（两次独立一致） | [动量反转线](../threads/thread-momentum-reversal.md) |
| A5 量能因子 | idea_047 | [concl_044/046](../../lab/conclusions/concl_044.json) | 独立因子/过滤均不成立（inconclusive→关闭） | 动量反转线 |
| A7 盈余公告漂移（pre-EAD） | idea_045 | 未测 | draft，事件框架现成可测 | [动量反转线未试方向 10](../threads/thread-momentum-reversal.md) |
| B1 MIF 隔夜因子 | idea_037 | [concl_049/058/059](../../lab/conclusions/concl_049.json) | **validated（唯一）**：长窗 t=3.67、样本外 +30.4% → **注册** | [strategy-factor-overnight-return-5d](../strategies/strategy-factor-overnight-return-5d.md) |
| B2 网络中心度 SCC/TCC | idea_038 | [concl_054](../../lab/conclusions/concl_054.json) | rejected（B1 内 t<2、全市场失效、回撤 72.6% 三重否定） | 本页（不重启） |
| B3 联合动量 VMCM | idea_036 | 未测 | draft；先用 `sector_rank`/`sector_slope` filter 近似；⚠️ sw_daily.parquet 滞后待刷新 | [动量反转线未试方向 9](../threads/thread-momentum-reversal.md) |
| B4 均线收敛 ACF | idea_039 | [concl_051/052](../../lab/conclusions/concl_051.json) | 参数翻案（[5,10,20,40] 长窗 t=2.36）→ **注册**（inconclusive/testing） | [strategy-factor-acf-shortmid](../strategies/strategy-factor-acf-shortmid.md) |
| B5 Amihud 非流动性 | idea_040 | [concl_050/053](../../lab/conclusions/concl_050.json) | rejected（与小盘相关 -0.65，纯小盘基线全面更强=流动性通道） | [小市值线](../threads/thread-small-cap-size.md) |
| B6 样本熵择时 | idea_041 | [concl_055](../../lab/conclusions/concl_055.json) | inconclusive：72 配置网格参数依赖强、近期段不稳定；当前中证500 高熵=离场信号 | 本页 |
| B7 鳄鱼线择时 | idea_042 | [concl_056](../../lab/conclusions/concl_056.json) | inconclusive：长窗（2005-2019 趋势市）成立、2020+ 结构性失效（任何参数无效） | 本页 |
| B8 协整配对（多头版） | idea_043 | [concl_057](../../lab/conclusions/concl_057.json) | **partially_validated**：W30 低回撤高夏普（Sharpe 1.41/回撤 -7.0%）但绝对收益弱于持有；未注册 | [板块资金流线未试方向 2](../threads/thread-sector-fundflow.md) |

## 与现有实验室的交叉对照

| 实验室现状 | 文档印证 | 动作与现状 |
|---|---|---|
| idea_004 短期反转 validated | "A 股反转易得、动量难寻" | 维持，补 A9 衰减审计 |
| idea_014 小盘 validated | 等权/小盘溢价是长期稳健结构 | 维持；Amihud（corr -0.65）成为影子因子第二例（[concl_050](../../lab/conclusions/concl_050.json)） |
| idea_025 FSCORE+反转 validated | "现金流/基本面估值因子长期最可靠" | 维持 |
| idea_017 时序动量 testing | MA 趋势跟踪比纯动量稳健（160 年证据） | A2 `ma_ratio` 对照已完成：截面口径「MA 更稳健」方向成立（[concl_045](../../lab/conclusions/concl_045.json)），MA60×低量能注册 |
| idea_005 低波动 rejected | 低波动因子本身 A 股弱势 | 不重启；β 口径（BAB）可另测（A3 未测） |
| idea_001/003 动量 rejected | "动量难寻"一致 | 不重启纯动量；行业共振版 VMCM（B3）为候选 |
| idea_019/046 残差动量 rejected | JF 短期信号支持行业相对动量 | 行业中性重测两次独立一致 → 关闭（concl_042） |

## 优先行动路线（评估原文建议 + 执行状态）

1. ~~本周可做（零开发）：A3 BAB、A2 ma_ratio vs return、A9 衰减审计~~——A2 已完成（→ MA60 注册）；**A3 BAB（volatility(20)/beta(120) asc + 行业中性）与 A9 衰减审计仍未做**（B1 池 + `--diagnostics` 标准姿势）。
2. ~~短中期：B1 MIF → B2 网络中心度 → B3 联合动量~~——B1 已完成并 validated 注册；B2 已测 rejected；**B3 VMCM 剩余**（需先刷新 sw_daily.parquet）。
3. **事件维度**：A7 盈余公告漂移（窗口前置到公告前）——事件回测框架现成，未测（[idea_045](../../lab/ideas/idea_045.json) draft）。
4. **择时维度**（独立于选股）：B6 样本熵、B7 鳄鱼线已首测（均 inconclusive、近期结构性失效）——继续深化 or 归档待用户决定。
5. **远期**：C5 AlphaEvolve 式公式挖掘；C1 日频降级版 PmS；B8 配对策略化（partially_validated 但未注册）。

## 风险提示与边界

- 源文档所有实证数字为 QuantML 专栏对研报/论文的**转引，本评估未独立复算**；凡 A 股原生证据（开源/华西/国盛/国信/招商/中泰）置信度高于转述证据。
- 因子落地必须遵守四阶段验证流（B1 池 → 全市场 → 策略注册 → 模拟组合），每阶段需用户审批；候选池不等于已验证结论。
- 元规律 4（样本外衰减 ~50%）与 regime 依赖要求任何新因子上线前过 A9 衰减审计与多重检验——已落地三策略均以「B1 长窗 + 样本外 + 全市场证伪」三重验收，但**尚无 A9 式衰减率定量审计**。
- 择时族（B6/B7）2020+ 结构性失效与 idea_041 的高熵观察互相印证：当前市场长期高熵期，趋势类策略环境不利。

## 相关

- [动量与反转线](../threads/thread-momentum-reversal.md)（反转 validated / 动量长窗全灭 / 隔夜短窗例外 / 三策略群）
- [估值与基本面质量线](../threads/thread-value-quality.md)（FSCORE 过滤器价值印证"基本面因子长期最可靠"）
- [小市值/规模因子线](../threads/thread-small-cap-size.md)（等权/小盘溢价印证 + Amihud 影子因子第二例）
- [板块轮动与资金流线](../threads/thread-sector-fundflow.md)（VMCM 行业共振候选 + 协整配对 partially_validated）
- [方法论与护栏线](../threads/thread-methodology.md)（六条元规律 ↔ 软规则清单互补）

## 来源

- [2026-09-15_QuantML无训练方法A股落地评估.md](../../docs/trading%20analysis/2026-09-15_QuantML无训练方法A股落地评估.md)（评估原文）
- 候选落地总账的 lab 证据：concl_042/043/044/045/046/047/048/049/050/051/052/053/054/055/056/057/058/059 与 idea_036/037/038/039/040/041/042/043/044/045/046/047（正文链接；concl_043~053/058/059 等主承载于对应策略页/线程页 frontmatter）
