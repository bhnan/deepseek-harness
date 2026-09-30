---
{"id":"strategy-event-m4-volume-price","type":"strategy","title":"量价配合高抛低吸（M4，事件驱动）","aliases":["event-m4-volume-price","M4","量价配合","地量抄底","volume_price_bottom_fishing"],"status":"implemented","verdict":"validated","freshness":"fresh","verified_at":"2026-09-14","sources":[{"path":"lab/strategies/event-m4-volume-price/versions/v001/strategy.json","sha256":"dd312c2847b36141de18145de32e9a6b3e94da39a392a00e8fb8b6c0bee2e1e7"},{"path":"lab/ideas/idea_032.json","sha256":"23f7caeb95ed0ec2ac19e5d45d49f9c7cbff40dc96e5a91d6b4affafadd6c2cc"},{"path":"lab/ideas/idea_035.json","sha256":"2050e37fbe067ebd7165560205805f4511116cd39c7b5e91856f0af208dacef5"},{"path":"docs/trading analysis/2026-09-15_M4量价配合高抛低吸探索与经验总结.md","sha256":"c76339d09721ed64a1509ad59b8bd91ea33329560d754d1620a73135666f6568"}],"relations":[{"type":"implements","target":"principle-reversal-over-momentum"},{"type":"related","target":"thread-momentum-reversal"},{"type":"related","target":"lesson-volume-filter-no-increment"},{"type":"related","target":"lesson-validation-three-defenses"},{"type":"related","target":"seed-heavy-volume-down-bounce"}]}
---

# 量价配合高抛低吸（M4，事件驱动）

## 一句话

**波动情况以外的"高抛低吸"稳健指标 = 量价配合**：地量抄底（5 日跌≥5% 且 20 日量比≤0.8）买入、放量确认（5 日涨≥3% 且 量比≥1.2）离场。长窗（2020-2026）t=2.82 显著、样本外超额 +25.5% 不降、全市场 mc30 +16.1%（解决"接飞刀"）、换手仅 5~7x——**事件驱动框架下第一个 validated 策略**（signal_035 挂链，组合 09-14 成交 10 只）。

## 构成（[strategy.json](../../lab/strategies/event-m4-volume-price/versions/v001/strategy.json)）

- 池：B1 ∩ fscore≥6（全市场扩展可选 mc30 合格池 4231 只）
- 入场（entry）：`return(5) ≤ -5%` 且 `volume_ratio(20) ≤ 0.8` —— 地量抄底
- 离场（exit）：`return(5) ≥ +3%` 且 `volume_ratio(20) ≥ 1.2` —— 放量确认
- 参数：`max_positions=10`、`overflow=skip`、`cooldown_days=3`；等权
- 信号：signal_035 `volume_price_bottom_fishing`；注册 2026-09-14，扫描启用（daily），事件 DSL（[事件框架](../../docs/001-event-driven-rebalance/spec.md)三角色）

## 证据（[M4 探索总结](../../docs/trading%20analysis/2026-09-15_M4量价配合高抛低吸探索与经验总结.md)，[idea_032 终审](../../lab/ideas/idea_032.json)）

| 环节 | 结果 |
|---|---|
| 阶段1 六指标对比（短窗） | 纯价格类（箱体 -3.0% / 双超跌 -9.9%）全负；M4 是唯一"正收益+低换手"（+13.6% / 6.8x） |
| 阶段2 长窗 + 样本外 | 全期 +31.1%（t=2.82 显著）；样本外（2024-01~）超额 +25.5% **不降反升**、回撤 23.0% |
| 阶段3 阈值敏感性 | 6 变体全正，地量 0.8 最优（短窗 +38.7% / 夏普 1.45）——平台型而非尖峰 |
| 阶段4 全市场 | B1 +38.7% → mc30 +16.1%（回撤 17.5%）→ 全 A +8.1%（t≈0）——alpha 随池扩大衰减，**适用边界 = 合格池 + 质量约束** |
| 阶段5 试错 | N2（乖离+地量）短窗 +109%/t=2.84 的尖峰被邻域扫描证伪（相邻参数仅 +7.5~13.2%）、全市场 t=-0.34 → idea_035 rejected |
| 阶段6 载体对照 | 地量池+周频日历重排 +12.4%/42.8x **vs** M4 事件触发 +38.7%/5.4x——量价配合是事件型信号 |
| 阶段7 优化 | 加止损（+24.4%/t=2.29）与 2x 涨幅过滤（+16.8%）均不如基准——约束不是越多越好，量能已天然含"不追高" |
| 阶段8 落地 | 策略注册、signal_035 挂链、组合 `strategy:event-m4-volume-price` 09-14 成交 10 只（NAV 0.9990，首日含成本微亏） |

关键对照：纯反转/FSCORE+反转**全市场** -38%/-49%（接飞刀）→ 量能确认正是全市场口径的解药；这与 [lesson-volume-filter-no-increment](../lessons/lesson-volume-filter-no-increment.md) 的 concl_041（日历框架内量比静态过滤无增量）**不矛盾**：载体与池不同，结论不同。

## 下游影响

- **事件驱动框架的第一个 validated 应用**（[事件驱动调仓框架（开发 Wiki）](../../.devwiki/topics/topic-event-driven-rebalance.md)）：推翻此前"日历载体一定更好"的推断——载体选择取决于信号类型（反转慢变量→日历重排；量价配合快信号→事件触发）。
- idea_032 终审 validated（用户 2026-09-14）；N2/idea_035 rejected；"涨幅≤200% 过滤"在本策略上为反效果（与 idea_034 的条件性增强结论互不冲突——池与载体不同）。
- 组合挂链规范修复：`definition.name` 中文显示名、`idea_id`/`signal_id` 齐全、`idea.linked_strategies` 手工回写（2026-09-14 曾因缺链显示"无关联"，见 [AGENTS.md](../../AGENTS.md)「实验室生命周期链接规范」）。
- 验证方法学沉淀：阈值邻域扫描 / 样本外分段 / 全市场复测"三道防线"（[lesson-validation-three-defenses](../lessons/lesson-validation-three-defenses.md)）。

## 风险与边界

- 短窗（n=11）月度超额 t 普遍不显著，显著性主要来自长窗（n=79）——短窗数字仅作方向参考；
- 长窗回撤 23%~46%（视变体），未做仓位/回撤上限终局优化；
- **全 A 5550 只范围超额归零，不可脱离合格池 + fscore≥6 使用**；
- 未计真实滑点（换手低，影响相对小）；B1 池存在幸存者偏差；组合仍在跟踪中（09-14 起）。

## 来源

[strategy.json](../../lab/strategies/event-m4-volume-price/versions/v001/strategy.json) · [idea_032](../../lab/ideas/idea_032.json)（含 2026-09-14 终审） · [M4 探索总结](../../docs/trading%20analysis/2026-09-15_M4量价配合高抛低吸探索与经验总结.md)
