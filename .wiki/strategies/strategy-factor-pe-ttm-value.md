---
{"id":"strategy-factor-pe-ttm-value","type":"strategy","title":"PE_TTM 估值因子（已注销）","aliases":["factor-pe-ttm-value","PE估值"],"status":"superseded","verdict":"rejected","freshness":"fresh","verified_at":"2026-09-04","sources":[{"path":"lab/strategies/factor-pe-ttm-value/versions/v001/strategy.json","sha256":"b41173138e9a6994c7db8823a3c3f448d75e5dc9156183daf630f9bcda4dcce7"},{"path":"lab/conclusions/concl_037.json","sha256":"50569a2ca9809ca0dab693607adac0bdcf9ec175423b92978746b62235b37d7d"},{"path":"lab/ideas/idea_026.json","sha256":"3c4207b5612af864ec4dbdeb465934169606ca35fa0dab8d58c8b9420f8c6062"},{"path":"lab/conclusions/concl_015.json","sha256":"8d0ec04f3d4308572915a6472810ea1c9a7307cd1bd38f1c64092f1251e073c9"},{"path":"lab/conclusions/concl_022.json","sha256":"e01789ff26d2b95bbe14e7743aa717db8aca1dfcc07afcc366224cbab129f470"},{"path":"lab/strategies/index.json","sha256":"5575741caeba953f4b2b0265a4382d7527adece322bb8573ee55cab8895c54df"}],"relations":[{"type":"related","target":"thread-value-quality"},{"type":"related","target":"strategy-factor-small-cap-pure"},{"type":"related","target":"principle-attribution-discipline"}]}
---

# PE_TTM 估值因子（已注销）

## 一句话

仓库唯一一个「注册在役后被勘误注销」的策略：低 PE_TTM 月频 Top10，表面的估值效应（t=2.77）实为负 PE 亏损股伪装——2026-09-04 注销、组合关闭，全链路 5 天。

## 构成（注销时）

- 信号：`pe_ttm asc`（无正数过滤），Top10，月频，B1 池（[strategy.json](../../lab/strategies/factor-pe-ttm-value/versions/v001/strategy.json)）
- 原始依据：concl_015「validated」——年化 28.30%、t=2.77（后被勘误，见下）

## 证据（注销依据）

[concl_037](../../lab/conclusions/concl_037.json) 四向对照：限定 PE<0 后与不过滤结果**分毫不差**（28.06%/t=2.78）→ 显著超额 100% 来自亏损股；加 PE>0 过滤（真正低估值）后效应消失（+4.64%/t=0.47，与 [concl_022](../../lab/conclusions/concl_022.json) 复核一致）。[idea_026 勘误记录](../../lab/ideas/idea_026.json)同时发现 run 配置 order 标注与结论叙述不一致（记录事故）。最终归因：亏损池内有效排序键是市值（[concl_038](../../lab/conclusions/concl_038.json)）。

## 下游影响

- 注销记录在 [strategies/index.json notes](../../lab/strategies/index.json)（2026-09-04 10:10）：「停扫停用、组合已关闭」
- 触发仓库两条核心规则：[先归因后下结论](../principles/principle-attribution-discipline.md)、[lesson-attribution-before-conclusion](../lessons/lesson-attribution-before-conclusion.md)
- 剥离出的子假设 idea_030（困境反转）后被正交检验并入小盘线——一个误判最终换来了归因方法论 + 小盘单调性证据，是「失败变资产」的范本

## 来源

[strategy.json](../../lab/strategies/factor-pe-ttm-value/versions/v001/strategy.json) · [concl_037](../../lab/conclusions/concl_037.json) · [concl_015 原始 validated](../../lab/conclusions/concl_015.json) · [concl_022 PE 复核](../../lab/conclusions/concl_022.json) · [idea_026](../../lab/ideas/idea_026.json) · [strategies/index.json 注销记录](../../lab/strategies/index.json)
