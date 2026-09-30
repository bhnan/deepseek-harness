---
{"id":"lesson-volume-filter-no-increment","type":"lesson","title":"量比过滤负增量与复现纪律","aliases":["量比过滤","缩量教训","复现事故"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-12","outcome":"failure","sources":[{"path":"lab/ideas/idea_029.json","sha256":"6992b0014c08d5f28d19bb4c115dd2c0446bdefa4e593dcec450ae74de49fe6a"},{"path":"lab/conclusions/concl_041.json","sha256":"d3b4baa60cd8e4f856f30c0dff82a3fe3a7697e26d39806ac33a057e6879f49e"},{"path":"lab/conclusions/concl_017.json","sha256":"8a2e3e6f5d02d8b9ae71a1a5e673bb67c29624b6bc5b660e1e209efc04637ba9"},{"path":"lab/conclusions/concl_018.json","sha256":"95fffc58903d4d72e82ef00ee7c8c862fa9afcbd51bc4615ba817be273cf982c"},{"path":"lab/conclusions/concl_023.json","sha256":"562a5043138d1ac197d0aeabe8b0825f62a066d4dcd59045931aeb9bf6dd942e"}],"relations":[{"type":"related","target":"thread-momentum-reversal"},{"type":"related","target":"thread-methodology"},{"type":"verified_by","target":"principle-attribution-discipline"}]}
---

# 量比过滤负增量与复现纪律

## 教训一句话

「缩量下跌→卖压出清→反弹更强」这个直觉先后拿到过 t=17.65 的「惊人大发现」，干净回测后却是 t=1.35 不显著、rank-IC 为负、对照纯反转反而 t=3.01——**一次教训包含三层：统计假象、产物管理事故、以及「过滤条件必须单独检验增量」**。

## 上游证据（三幕事故）

```
第一幕｜统计假象（2026-08-30, concl_017）
  缩量下跌组「超额+0.19%, t=17.65」→ 立项 idea_029
  事后确认：未处理截面相关与 5 日重叠窗口 → t 值虚高为假显著
第二幕｜记录事故（concl_018, idea_029 澄清④）
  concl_018 的 backtest_path 误指 idea_004 的产物；idea_029 原始引擎回测产物丢失
第三幕｜干净仲裁（2026-09-12, exp_035/concl_041，护栏全过）
  组合条件 t=1.35（与 concl_018 的 t=1.32 两次独立一致）+ rank-IC 为负（h5 -0.0217）+
  同参对照纯反转 t=3.01、超额+15.88%/年 → 量比<0.8 过滤无增量且有害 → rejected
```

## 归因

- t=17.65：重叠窗口让有效样本量虚增数倍，横截面 t 被当成时间序列 t 用
- 机制上缩量下跌更可能是**买盘真空**而非「卖压出清」（concl_041 failure_conditions）
- 纯反转已经覆盖了「买跌」的信息，量比条件只剩噪声——近亲因子的「增强」默认无增量

## 下游影响

- idea_029 rejected（独立策略与增强假设双否）；idea_028 四象限里最后一个活口关闭
- 修复了结论→产物的指向规范（backtest_path 必须真实可寻）
- 「放量下跌是否才是反弹主力」作为反向假设存活 → [seed-heavy-volume-down-bounce](../seeds/seed-heavy-volume-down-bounce.md)

## 可迁移规则（下次怎么做）

1. 横截面分组统计先处理重叠窗口/截面相关，再报告 t 值；t>10 的高度显著先怀疑假象。
2. 结论里的产物路径必须落盘即校验；产物丢失的结论标注「数字待复现」而非默认可信。
3. 给已验证因子加过滤条件时，必须做「同参对照」：过滤后 t ≥ 过滤前 t 才算增量。
4. 同一命题两次独立测量一致（1.32/1.35）才允许关闭——单次不显著不裁决。

## 相关

[thread-methodology](../threads/thread-methodology.md)（事故→规则总账） · [动量反转线](../threads/thread-momentum-reversal.md)

## 来源

[idea_029 澄清记录](../../lab/ideas/idea_029.json)（四条澄清完整） / [concl_041](../../lab/conclusions/concl_041.json) / [concl_017](../../lab/conclusions/concl_017.json) / [run_20260912_1617](../../lab/runs/idea_029/run_20260912_1617.json)
