---
{"id":"topic-eval-run-ledger","type":"topic","title":"评估记录对账档案：lab/evaluations 与 run 快照审计（2026-08-17~09-02）","aliases":["评估对账","run 审计","evaluations 档案"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-18","sources":[{"path":"lab/evaluations/eval_001.json","sha256":"b715712c4da15b7a02c94336fd04bf94e4bc63ca0a3a5f8bcbe9daa178a9b032"},{"path":"lab/evaluations/eval_20260829_1212.json","sha256":"1a83cb77f79455b49219563c6f94b3c9215afe49cba5200c0c581e52a8ad7b7a"},{"path":"lab/evaluations/eval_20260830_080453.json","sha256":"b943480e3bf40fe97b3163d8aff2c749c9febb0240087415344b207b1e9ea1ea"},{"path":"lab/evaluations/eval_20260830_080509.json","sha256":"ac285b353a7144aa38a50b620300a737f38ac86af59405d44de1102522b5dea8"},{"path":"lab/evaluations/eval_20260830_145023.json","sha256":"2aa09b055c5a678e52c1b191b4dd712026cde76dbb4d7d24fcef347b5ff7c441"},{"path":"lab/evaluations/eval_20260830_145048.json","sha256":"4c0354719de251fd56392cf06f667606f399d7d7685920bd7396258ac10bdbcb"},{"path":"lab/evaluations/eval_20260830_145049.json","sha256":"5faeef6f64affeef0c1121fb28bbf8db8206251d30c6dd98ac7afa9825e118af"},{"path":"lab/evaluations/eval_20260902_095251.json","sha256":"6d56cc7d9b88d7200c3941e922b218143acb4f0ba0010e009060a554d3f81238"},{"path":"lab/evaluations/eval_20260902_095319.json","sha256":"7373c64b012a3137b31fa87cfbafa659cf782eb251410c79711768833c2907f0"},{"path":"lab/evaluations/eval_20260902_095320.json","sha256":"c19796fe3956914eb68d002cdd542d3fda0015341bde720cf4344de33b5783be"},{"path":"lab/evaluations/eval_20260902_095332.json","sha256":"2a894dfd93ec5d3f0c2a0cbfafe275d39a71005f2a7a496f00e9602a0ef512a9"},{"path":"lab/evaluations/eval_20260902_095351.json","sha256":"ccd01f5b279cc120ce94129524c5c8aaead4aaa88bdd4d2d4172c1a6c4b64d08"}],"relations":[{"type":"related","target":"thread-momentum-reversal"},{"type":"related","target":"thread-value-quality"},{"type":"related","target":"strategy-momentum-demo-001"},{"type":"related","target":"strategy-factor-pe-ttm-value"},{"type":"related","target":"principle-attribution-discipline"}]}
---

# 评估记录对账档案：lab/evaluations 与 run 快照审计（2026-08-17~09-02）

本页是 `lab/evaluations/` 首批 12 份可读评估记录（eval_001 ~ eval_20260902_095351）的**合并对账页**：把每份 eval 挂回其 run 快照、实验与结论，并审计 run 快照与结论叙述之间的口径漂移。**本页不产生新裁决**——所有 verdict 以 `lab/conclusions/` 的结论 JSON 为准（lab 是唯一事实源）；本页补的是「结论数字 ↔ 评估记录 ↔ 运行环境」这条证据链。按 [Agent 工作流 A](topic-agent-workflows.md)，evaluations 属过程性文件，不逐条开页，统一归档于此。

## 对账总表

| 评估记录 | 实验 · run | 配置（run 快照口径） | 结论 · verdict | 关键指标（eval 口径） |
|---|---|---|---|---|
| [eval_001](../../lab/evaluations/eval_001.json) | [exp_001 · run_001](../../lab/runs/exp_001/run_001.json)（08-17） | demo signal_001/strategy_001，b1_top50 | [concl_001](../../lab/conclusions/concl_001.json) inconclusive（[demo 策略](../strategies/strategy-momentum-demo-001.md)） | 年化 -31.2%，超额 -43.5%，回撤 -33.2%（基准 +12.3%） |
| [eval_20260829_1212](../../lab/evaluations/eval_20260829_1212.json) | [idea_017 · run](../../lab/runs/idea_017/run_20260829_1212.json)（08-29） | return(20) desc、**日频**、Top5，B1 499，单年 2025-08~2026-08 | 无结论文件（探针） | 年化 -24.4%，超额 -38.2%，Sharpe -0.14，回撤 43.4% |
| [eval_20260830_080453](../../lab/evaluations/eval_20260830_080453.json) | [exp_008 · run](../../lab/runs/exp_008/run_20260830_080453.json) | pe_ttm 月频 Top10（快照 order=desc ⚠️） | [concl_015](../../lab/conclusions/concl_015.json) validated→**已仲裁推翻**（[PE_TTM 注销](../strategies/strategy-factor-pe-ttm-value.md)） | 年化 28.3%，超额 +22.0%，t=2.77，回撤 43.3% |
| [eval_20260830_080509](../../lab/evaluations/eval_20260830_080509.json) | [exp_009 · run](../../lab/runs/exp_009/run_20260830_080509.json) | return(5)（快照缺 FSCORE 筛选 ⚠️） | [concl_016](../../lab/conclusions/concl_016.json) validated（FSCORE≥6+5 日反转） | 年化 32.5%，超额 +26.2%，t=3.38，回撤 33.9% |
| [eval_20260830_145023](../../lab/evaluations/eval_20260830_145023.json) | [exp_005 · run](../../lab/runs/exp_005/run_20260830_145022.json) | return(5)（快照 monthly+desc ⚠️，结论叙述周频反转） | [concl_012](../../lab/conclusions/concl_012.json) inconclusive | 年化 26.7%，超额 +20.4%，t=2.20，回撤 41.5% |
| [eval_20260830_145048](../../lab/evaluations/eval_20260830_145048.json) | [exp_006 · run](../../lab/runs/exp_006/run_20260830_145048.json) | beta(252) 月频 Top10 | [concl_013](../../lab/conclusions/concl_013.json) inconclusive | 年化 18.6%，超额 +12.2%，t=0.95，回撤仅 16.8% |
| [eval_20260830_145049](../../lab/evaluations/eval_20260830_145049.json) | [exp_007 · run](../../lab/runs/exp_007/run_20260830_145049.json) | pos_ratio(20) 月频 Top10（词法密度代理） | [concl_014](../../lab/conclusions/concl_014.json) inconclusive | 年化 7.1%，超额 +0.8%，t=0.41，回撤 51.1% |
| [eval_20260902_095251](../../lab/evaluations/eval_20260902_095251.json) | [exp_010 · run](../../lab/runs/exp_010/run_20260902_095251.json) | return(5) asc、周频、Top10（5 日反转） | [concl_019](../../lab/conclusions/concl_019.json) validated | 年化 26.9%，超额 +20.6%，t=2.22，回撤 41.5% |
| [eval_20260902_095319](../../lab/evaluations/eval_20260902_095319.json) | [exp_011 · run](../../lab/runs/exp_011/run_20260902_095319.json) | volatility(21) asc 月频（低波动） | [concl_020](../../lab/conclusions/concl_020.json) rejected | 年化 10.3%，超额 +4.1%，t=0.33，回撤 20.1% |
| [eval_20260902_095320](../../lab/evaluations/eval_20260902_095320.json) | [exp_013 · run](../../lab/runs/exp_013/run_20260902_095320.json) | high_gap(252) desc 月频（52 周高点） | [concl_021](../../lab/conclusions/concl_021.json) rejected | 年化 0.5%，超额 -5.8%，t=-0.42，回撤 52.6% |
| [eval_20260902_095332](../../lab/evaluations/eval_20260902_095332.json) | [exp_014 · run](../../lab/runs/exp_014/run_20260902_095332.json) | pe_ttm asc 月频 Top10（无过滤复核） | [concl_022](../../lab/conclusions/concl_022.json) rejected | 年化 10.9%，超额 +4.6%，t=0.47，回撤 38.7% |
| [eval_20260902_095351](../../lab/evaluations/eval_20260902_095351.json) | [exp_015 · run](../../lab/runs/exp_015/run_20260902_095351.json) | volume_ratio(5/20) asc 周频（缩量反转） | [concl_023](../../lab/conclusions/concl_023.json) rejected | 年化 2.7%，超额 -4.6%，t=-0.63，回撤 39.5% |

## 记录事故审计（run 快照 vs 结论口径漂移）

这批对账的核心产出：**2026-08-30 前后的 run 快照与结论叙述存在系统性口径漂移**，引用本批数字时的取舍规则是「数字以结论 JSON 为准（与 eval 一致可对上），run 快照只作环境追溯」。具体条目：

- **先例（已仲裁）**：exp_008 快照 `order=desc` 而结论叙述 `asc`（低估值）——即 [PE_TTM 注销链](../strategies/strategy-factor-pe-ttm-value.md)中 [idea_026](../../lab/ideas/idea_026.json) 勘误已记录的「run 配置 order 标注与结论叙述不一致（记录事故）」；其 28.3% 显著超额最终归因于负 PE 亏损股（[concl_037](../../lab/conclusions/concl_037.json)），与本页 eval_20260830_080453 数字同源。
- **新发现 ①**：exp_009（FSCORE+反转，validated）的 run 快照 [resolved_config](../../lab/runs/exp_009/run_20260830_080509.json) 只有 `return(5) desc monthly`，**缺 FSCORE≥6 筛选字段**，rebalance 也与结论叙述（周频）不符——validated 结论的关键增强成分没有进入运行快照。
- **新发现 ②（疑点，未决）**：exp_005 与 exp_010 是同一 return(5) 因子的两个「镜像」排序（快照：desc+月频 vs asc+周频），却产出几乎相同的年化（26.72% vs 26.85%）与 t 值（2.20 vs 2.22）——镜像排序产出近同收益在机制上不合理，且 exp_005 快照（monthly/desc）与结论叙述（周频/反转）冲突。**排序方向的实验记录在这批里不可靠**，[concl_012/concl_019](../../lab/conclusions/concl_012.json) 的「反转」叙述维持原文，但对该组数字做方向性解读前需人工复跑核验（见 [先归因后下结论](../principles/principle-attribution-discipline.md)）。
- **新发现 ③**：exp_011 与 exp_012 两个不同配置的 run 快照**共用同一 run id**（`run_20260902_095319`，见 [exp_011](../../lab/runs/exp_011/run_20260902_095319.json) / [exp_012](../../lab/runs/exp_012/run_20260902_095319.json)）；exp_012（pe_ttm asc，与 exp_014 同配置）无结论、无独立 eval，属重复实验残留。eval_20260902_095319 的指标（10.3%/+4.1%）与 [concl_020](../../lab/conclusions/concl_020.json)（exp_011 低波动）吻合，归属以此为准。
- **新发现 ④**：exp_015（缩量反转 rejected）的 run 快照 `data_version=cn_stock_20260601`，样本窗口至 2026-06-01，比同批其余 20260828 口径短约 3 个月——跨结论比较回撤/年化时注意窗口不一致。

## 无结论探针（未走完生命周期的证据）

- **eval_001**：demo 策略（[strategy-momentum-demo-001](../strategies/strategy-momentum-demo-001.md)）首跑的原始评估，超额 -43.5% 与 [concl_001](../../lab/conclusions/concl_001.json) 一致——「小池 inconclusive → 扩池裁决」两步模式的第一块数据。
- **eval_20260829_1212**：挂在 [idea_017](../../lab/ideas/idea_017.json) 实验目录下的 **20 日截面动量日频 Top5** 探针（run 快照为截面排序配置，非时序动量本体；idea_017 本体结论见 [concl_026](../../lab/conclusions/concl_026.json) t=1.955）。单年超额 -38.2%，与[动量七连败](../lessons/lesson-momentum-family-failed.md)的长窗动量否证同向；因无结论文件，只作探针证据保留，不计入连败序列。

## 空文件披露

- `lab/evaluations/eval_20260830_145003.json`（0 字节，2026-08-30）与 `lab/conclusions/concl_011.json`（0 字节）同属空文件：不可读、不表示知识、不进 frontmatter，仅按惯例在此与 [log](../log.md) 披露。

## 相关

- 主线：[动量与反转线](../threads/thread-momentum-reversal.md)（exp_005/009/010/013/015 的结论归属）、[估值与基本面质量线](../threads/thread-value-quality.md)（PE_TTM 两端）
- 教训与规律：[先归因后下结论](../principles/principle-attribution-discipline.md)、[归因不净误判链](../lessons/lesson-attribution-before-conclusion.md)、[显著但不可执行](../lessons/lesson-significant-but-untradeable.md)（t 显著≠可执行的同批例证：concl_015 后被仲裁推翻）

## 来源

12 份评估记录（见 frontmatter 指纹）· run 快照与实验文件在正文以相对链接给出（lab/runs/、lab/experiments/ 未列入 config sources，作环境追溯用）· 空文件 2 个（eval_20260830_145003、concl_011）仅披露。
