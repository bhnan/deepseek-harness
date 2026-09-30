---
{"id":"topic-tools-backtest","type":"topic","title":"回测工具化与实验室写路径（backtest-factor / lab-sync / lineage）","aliases":["回测工具","backtest_factor","lab-sync","lineage"],"status":"implemented","freshness":"fresh","verified_at":"2026-09-15","sources":[{"path":"docs/backtest-tools/intent.md","sha256":"e646572f2a3ffe12b1c961e0378d1f63666902fbe167b478e106f0e3ad584e3c"},{"path":"docs/backtest-tools/spec.md","sha256":"08523bf879517c734ffd69ea4eb1f8ca3f6e205338f5d0028eba0ea25ec8c02e"},{"path":"docs/backtest-tools/plan.md","sha256":"543170dbb5818af449b5baee0f4c02d1f6066997f0a979cea70f61d9403e7b0f"},{"path":"docs/backtest-tools/t1-factor-gap.md","sha256":"40bac8bf255eb387709068cba902a7020c2a8a1a7bb67205430b0e0dfe849c45"},{"path":"docs/backtest-tools/iter2-intent.md","sha256":"a40953744ad3457858c53b396709415127c8465b2e3b08af7c493b8119a9187f"},{"path":"docs/backtest-tools/iter2-spec.md","sha256":"23eeb77e93be2c37d122a494a654fbcdbf1a43dadc58cc934a9704ed1b748d27"},{"path":"docs/backtest-tools/iter2-plan.md","sha256":"b444ce0293140216ee39dbbcc08dac6a22492fdab107d2b1bb7cb7fc632b6fa1"},{"path":"docs/backtest-tools/change.md","sha256":"2f980ee2bedadb2c7075e056a5f5f520e71c6709d6c2af0520c754f64267a07b"}],"relations":[{"type":"related","target":"topic-tools-data-access"},{"type":"related","target":"topic-portfolio-book"}]}
---

# 回测工具化与实验室写路径（backtest-factor / lab-sync / lineage）

## 一句话

把 `backtest/` 包（护栏核心：as_of 物理防未来函数、两阶段时间轴、T+1、泄漏自检）工具化为 **Agent 可调用的横截面因子回测**：T1 因子模板（`trading_backtest_factor` / `tools backtest-factor`）、DSL 因子原语扩展、结果可正式落盘 `lab/runs` + `lab/evaluations`（不可变），并配套 **lab-sync（Idea→Signal→Experiment→Run→Evaluation→Conclusion 全链路）** 与 **lineage（关联检索 + 一致性校验）**。

## 是什么（交付记录摘要）

- 需求链：[t1-factor-gap.md](../../docs/backtest-tools/t1-factor-gap.md)（缺口分析）→ [intent.md](../../docs/backtest-tools/intent.md)（v1）→ [spec.md](../../docs/backtest-tools/spec.md) → [plan.md](../../docs/backtest-tools/plan.md)（M1~M5 + M6 全市场数据底座）→ **iter2**（[intent](../../docs/backtest-tools/iter2-intent.md) / [spec](../../docs/backtest-tools/iter2-spec.md) / [plan](../../docs/backtest-tools/iter2-plan.md)，2026-09-05 completed）→ 交付后变更 [change.md](../../docs/backtest-tools/change.md)（CHG-001~012）。
- **T1 模板参数**：`factor={metric,args}` 叶子、`universe`（b1/自定义）、`rebalance`（daily/weekly/monthly）、`top_n`、`order`（desc=动量/asc=反转）、`pos_filter`、`filter`（iter2 起支持 AND/OR/NOT 组合）、`required_fields`（数据需求显式声明）、`quantiles`、`diagnostics`、`industry_neutral`、`ic_horizons`、`start/end`、`in_sample_end`、`benchmark`（缺省 sh000905）、`save`（落盘开关）。
- **DSL 新增 6 个 metric**（spec §3）：`volatility(N)` / `high_gap(N)` / `pos_ratio(N)` / `volume_ratio(N)` / `beta(N)` / `resid_momentum(N)`；估值因子（pb/pe/mcap）用百度股市通数据源（已拍板不自算）。
- **统计口径单点**：CAGR/超额/夏普（rf=0）/最大回撤/月度超额 t/样本内外分段，只在模板一处实现。
- **写路径**：`save=true` → `lifecycle/store.py` 版本化写入（不可变、id 冲突拒绝、schema 校验）；写权限仅限 `lab/runs` + `lab/evaluations`，`data/` 仍只读。

## iter2 的关键增量（正确性修复 + 研究能力）

1. **filter 装载耦合修复（P0，正确性 bug）**：旧实现只在 factor 名匹配时才装载财务面板，`factor=pe_ttm + filter=market_cap<50` 时全员静默淘汰成空集。修复为**数据需求声明机制**：idea 用 `data_hint` 粗声明 → signal 形式化时 `required_fields` 强制精确声明 → strategy 继承并校验（`lineage --check` 检查 factor/filter 引用 ⊆ 声明）；装载器按 **factor ∪ filter ∪ required_fields** 并集 + 列裁剪取数。
2. **共享解析层**：`backtest/factor_signal.py` 是 factor_signal 解析/求值/选股的**唯一实现**，回测模板与每日扫描（`run_stock_factor_scan`）共用，消除两侧语义漂移（回测侧空集、扫描侧正常的历史 bug）。
3. **输出丰富化**（全部落 run JSON，向后兼容）：逐期持仓、月度收益序列、分位组（Q10 单调性 + t）、换手/成本估算、rank-IC（缺省 horizon 1/5/20）、因子横截面相关矩阵、行业中性化两形态（industry_rank / industry_neutral）、timings、warnings（空集醒目标注，不硬报错）。
4. **lineage**：`--idea <id>` 纵向全链路 / `--strategy <id>` 横向检索（信号 performance_curve 尾部 + 组合 nav_history 尾部）/ `--check` 一致性校验（孤儿/断链/注册表漂移/声明缺失）。

## 交付后变更（CHG-001~012，change.md 摘要）

信号扫描可拔插化 + 停用门控（CHG-001）；组合生命周期 close/remove + DSH 工具注册（CHG-002）；Idea→Signal→Strategy→Composition 关联链路显式化（CHG-003）；组合页"相对基准 --"修复（基准净值入账本，CHG-004）；信号页占位符修复（非扫描日涨跌 + 僵尸 pending，CHG-005）；策略卡主数值位显示最新净值（CHG-006）；周频调仓机制性修复（过期 pending 自愈 + 扫描节奏保持，CHG-007）；调仓审计 agent 定时任务（CHG-008）；组合基准数据源迟到根治（腾讯源补当日 + 自愈回填，CHG-009）；账本逐日开/收净值 + 开收净值 K 线（CHG-010）；信号详情改用策略组合真实净值 K 线（CHG-011）；回测净值通用导出 + 信号详情回测卡（CHG-012）。

## 相关

- [数据访问接口层](topic-tools-data-access.md)（同仓库读层）
- [组合台账与受控写入](topic-portfolio-book.md)（组合层消费回测/信号产物）
- [Agent 工作流（策略 Wiki）](../../.wiki/topics/topic-agent-workflows.md)（策略 Wiki 工作流 A：验证 idea 的执行面）
- [方法论与护栏线（策略 Wiki）](../../.wiki/threads/thread-methodology.md)（护栏纪律是 backtest/ 的设计根源）

## 来源

[docs/backtest-tools/intent.md](../../docs/backtest-tools/intent.md) · [spec.md](../../docs/backtest-tools/spec.md) · [plan.md](../../docs/backtest-tools/plan.md) · [t1-factor-gap.md](../../docs/backtest-tools/t1-factor-gap.md) · [iter2-intent.md](../../docs/backtest-tools/iter2-intent.md) · [iter2-spec.md](../../docs/backtest-tools/iter2-spec.md) · [iter2-plan.md](../../docs/backtest-tools/iter2-plan.md) · [change.md](../../docs/backtest-tools/change.md)
