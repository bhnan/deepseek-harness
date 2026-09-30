---
{"id":"lesson-window-sensitivity","type":"lesson","title":"区间敏感性：同命题不同窗口结论相反","aliases":["区间敏感","缩量上涨分歧"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-13","outcome":"mixed","sources":[{"path":"lab/conclusions/concl_008.json","sha256":"03328c2ff750f90da141cca447f0ec592198c3ab3df70fa30dd1b9b480f9d01d"},{"path":"lab/conclusions/concl_017.json","sha256":"8a2e3e6f5d02d8b9ae71a1a5e673bb67c29624b6bc5b660e1e209efc04637ba9"},{"path":"lab/ideas/idea_028.json","sha256":"a2cace2c869b56c141f15385407bceb7aa41d31f70fbd275009bd54df515abc4"},{"path":"docs/trading analysis/2026-09-13_小盘因子经验总结.md","sha256":"c205f4686e1a1afec7165f178973fc8d7a874b0e832f0276a848ea883993553b"}],"relations":[{"type":"related","target":"thread-sector-fundflow"},{"type":"related","target":"thread-methodology"},{"type":"related","target":"thread-small-cap-size"}]}
---

# 区间敏感性：同命题不同窗口结论相反

## 教训一句话

「缩量上涨见顶」在 2014-2026 全期口径下成立且极显著（[concl_008](../../lab/conclusions/concl_008.json)：超额 -25.8bp/5日，t=-8.07），在 2020-2026 口径下完全不显著（[concl_017](../../lab/conclusions/concl_017.json)：t=0.54）——**同一个命题，换一个起点，从「极显著」变「无效」**；且这个分歧至今未仲裁归档。

## 上游证据

- [concl_008](../../lab/conclusions/concl_008.json)（2026-08-21，B1 池 2014-01~2026-08，47k 信号日）：缩量上涨未来 5 日超额 -25.8bp（t=-8.07），并给出量价四象限全景（放量上涨正、放量下跌后反弹、缩量整体无人气）
- [concl_017](../../lab/conclusions/concl_017.json)（2026-08-30，B1 池 2020-2026，panel 分组）：缩量上涨组 +0.01%（t=0.54）完全不显著
- [idea_028](../../lab/ideas/idea_028.json) 按 2020-2026 口径 rejected；但 concl_008 从未被勘误或补充说明——两个结论并存于 lab
- **2026-09-13 补充案例（小盘溢价窗口敏感）**：[小盘因子经验总结](../../docs/trading%20analysis/2026-09-13_小盘因子经验总结.md)——同一 `market_cap asc` 因子，6.7 年窗口月/季频超额 t≈5.3 极显著，1.7 年窗口 t≈1.55 边缘，1 年窗口 t≈0.16~0.40 完全不显著；**频率排序在三个窗口里每轮都变**（频率是噪音）。这是「效应真实存在但短期窗口测不出」的窗口敏感变体：与缩量上涨的「相反结论」不同，这里是「同一方向、显著性随窗口衰减」

## 归因

效应可能集中在 2014-2019（如 2015 异常波动期主导）；panel 分组与事件窗口统计口径不同；两结论未对齐口径做分段拆解——分歧的根因（效应衰减 vs 口径差异）未定位。小盘案例给出另一类归因：**慢变量结构性溢价（兑现周期以年计）+ 短期 regime 主导**——短窗口测的是 regime 噪音而不是因子信号。

## 下游影响

- idea_028 按保守区间裁决 rejected（处理方向正确），但**与 concl_008 的冲突未关闭**——若未来引用「缩量上涨见顶」，两个结论会给出相反指引
- 催生规则：裁决前声明主验证区间 + 分段稳健性（[thread-methodology](../threads/thread-methodology.md) 事故 3）
- 附带价值：concl_017 的四象限意外发现催生了 idea_029（后被 concl_041 证伪——意外发现也要走全流程）

## 可迁移规则（下次怎么做）

1. 裁决前锁定主验证区间并做分 decade/分阶段稳健性表；区间敏感的命题按最保守区间下裁决、其余区间如实记录。
2. 新旧结论冲突时：不可变对象的惯例是新增补充结论（如 concl_010 之于 concl_009）显式仲裁，不允许两个矛盾结论并存而无 pointers。
3. 未仲裁的分歧页面要像本页一样显式列出「口径悬案」，防止后续引用踩坑。
4. **长窗口显著 ≠ 短期可用**：对慢变量类因子（如小盘溢价），先按持有周期（年/月/周）判断该因子是「持有型」还是「交易型」，再决定是否立项短期策略——短期收益由 regime 决定时，因子信号不提供择时信息（见 [thread-small-cap-size](../threads/thread-small-cap-size.md)）。

## 相关

[板块资金流线](../threads/thread-sector-fundflow.md)（本案例所在线） · [方法论与护栏线](../threads/thread-methodology.md) · [小市值线](../threads/thread-small-cap-size.md)（小盘窗口敏感案例）

## 来源

[concl_008](../../lab/conclusions/concl_008.json) / [concl_017](../../lab/conclusions/concl_017.json) / [idea_028](../../lab/ideas/idea_028.json) / [2026-09-13 小盘因子经验总结](../../docs/trading%20analysis/2026-09-13_小盘因子经验总结.md)
