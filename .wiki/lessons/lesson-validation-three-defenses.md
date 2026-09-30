---
{"id":"lesson-validation-three-defenses","type":"lesson","title":"验证三道防线：邻域扫描 / 样本外 / 全市场复测","aliases":["三道防线","阈值邻域","样本外","全市场复测","验证方法"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-15","outcome":"success","sources":[{"path":"docs/trading analysis/2026-09-15_M4量价配合高抛低吸探索与经验总结.md","sha256":"c76339d09721ed64a1509ad59b8bd91ea33329560d754d1620a73135666f6568"},{"path":"lab/ideas/idea_032.json","sha256":"23f7caeb95ed0ec2ac19e5d45d49f9c7cbff40dc96e5a91d6b4affafadd6c2cc"}],"relations":[{"type":"describes","target":"strategy-event-m4-volume-price"},{"type":"related","target":"thread-methodology"},{"type":"related","target":"thread-momentum-reversal"},{"type":"related","target":"seed-heavy-volume-down-bounce"},{"type":"verified_by","target":"principle-b1-pool-boundary"}]}
---

# 验证三道防线：邻域扫描 / 样本外 / 全市场复测

## 教训一句话

**一个信号能骗你三次**：N2（乖离+地量）短窗曾拿到 +109%/t=2.84 的"惊人大发现"，三道防线逐一拆穿——①阈值邻域扫描（尖峰不是平台）、②样本外分段（不降反升才算可外推）、③全市场复测（标注适用边界）。M4 量价配合在同一套防线下全过，才落地为 validated（[strategy-event-m4-volume-price](../strategies/strategy-event-m4-volume-price.md)）。正面方法，是对 [lesson-volume-filter-no-increment](../lessons/lesson-volume-filter-no-increment.md)（t=17.65 假显著事故）的方法学补全。

## 上游证据（[M4 探索总结](../../docs/trading%20analysis/2026-09-15_M4量价配合高抛低吸探索与经验总结.md)）

**防线①阈值敏感性——尖峰 vs 平台：**
- N2 短窗 +109%/t=2.84，一度以为更优；邻域扫描相邻参数仅 +7.5%~+13.2%——**尖峰非平台**，一测邻域就现形 → idea_035 rejected；
- M4 地量阈值 0.6/0.7/0.8 × 放量 1.0/1.2/1.5 共 6 变体**全正**（+8.7%~+38.7%）——平台型稳健，这才是可外推的信号形态。

**防线②样本外分段（in/out split）：**
- M4 样本内（≤2023-12）超额 +24.6%、样本外（2024-01~）**+25.5% 不降反升**、回撤 29.2%→23.0%——非过拟合；
- 反向案例：缩量下跌反弹 concl_017 的 t=17.65 系重叠窗口假显著，干净仲裁后 t=1.32/1.35 两次一致（[lesson-volume-filter-no-increment](../lessons/lesson-volume-filter-no-increment.md)）。

**防线③全市场/扩展池复测：**
- M4：B1 +38.7% → mc30 合格池（4231 只）+16.1% → 全 A（5550 只）+8.1%（t≈0）——**alpha 随池扩大衰减，正收益不破坏但超额归零**，适用边界 = 合格池 + fscore≥6；
- 同族先例：FSCORE+反转 B1 +33%（t=1.41）→ 全市场 -38%（t=-1.48）→ 剔除微盘 -49%（t=-1.90），"仅限 B1 池"标注（[thread-momentum-reversal](../threads/thread-momentum-reversal.md) 2026-09-13）。

## 归因

- 短窗单点最优大概率是**运气/过拟合**；阈值邻域判断"平台 vs 尖峰"是区分稳健信号与单点运气的第一道闸；
- 样本外不降反升 = 效应有真实结构（而非记忆窗口）；全市场复测回答"这个 alpha 属于哪个池子"——池子边界与信号本身同等重要（[principle-b1-pool-boundary](../principles/principle-b1-pool-boundary.md)）；
- 三道防线顺序执行：先邻域（排除运气）→ 再样本外（排除过拟合）→ 最后扩池（标注适用边界）。

## 下游影响

- M4 成为事件驱动框架下第一个 validated 策略（2026-09-14 落地，组合跟踪中）；
- N2/idea_035 rejected——"尖峰型"最优参数不再被误判为策略；
- 方法学输出到种子与未决方向：反向油动量要求"稳健性验证（参数敏感性）"（[thread-macro-crossasset](../threads/thread-macro-crossasset.md)）、[放量下跌反弹种子](../seeds/seed-heavy-volume-down-bounce.md)的决断点吸收"B>A 且 t≥2 + 全市场复核"。

## 可迁移规则（下次怎么做）

1. **最优参数必须做邻域扫描**：报告"最优 + 相邻参数"表，尖峰（相邻参数暴跌）不是平台，不得据单点参数立项。
2. **in/out split 是标配**：样本外超额不降反升才算可外推；样本外为负/归零则回到"参数过拟合"解释。
3. **全市场/扩展池复测必须做**：B1/合格池的 alpha 到全 A 可能归零（M4 8.1%、FSCORE+反转 -38%）——落盘结论必须带适用边界。
4. **短窗数字仅作方向参考**：显著性以长窗（n 足够大）为准；短窗 n=11 的 t 值没有裁决效力。
5. 与 [lesson-volume-filter-no-increment](../lessons/lesson-volume-filter-no-increment.md) 组合使用：先保证统计干净（重叠窗口/截面相关），再做上述三防线。

## 相关

[thread-methodology](../threads/thread-methodology.md)（事故→规则总账，本页是其"正面方法"补页） · [动量反转线](../threads/thread-momentum-reversal.md)（M4 所在探索线） · [B1 池边界规律](../principles/principle-b1-pool-boundary.md)

## 来源

[M4 探索总结](../../docs/trading%20analysis/2026-09-15_M4量价配合高抛低吸探索与经验总结.md)（阶段 3/4/5） · [idea_032 终审记录](../../lab/ideas/idea_032.json)
