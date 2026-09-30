---
{"id":"thread-small-cap-size","type":"thread","title":"小市值/规模因子线","aliases":["size factor","小盘溢价","idea_014"],"status":"accepted","freshness":"fresh","verified_at":"2026-09-13","sources":[{"path":"lab/ideas/idea_014.json","sha256":"ef22ef4c96bc22e82adb0b2dce680a6ce66502e2dece216d21c69c01c801eedc"},{"path":"lab/conclusions/concl_033.json","sha256":"4aac03eb2b9f08ab97f5a3d01749268df4290597a02e2d92461df4e6c3e7150f"},{"path":"lab/conclusions/concl_038.json","sha256":"953f8b324ae0b3b2409d22edc6ffea674f1578b6cde50b26f76bf695ee03f7a7"},{"path":"lab/conclusions/concl_039.json","sha256":"ec2a9d729d0e02176e22c2ac009c2c0587bb5b4c00be1563ca203986e178526d"},{"path":"lab/conclusions/concl_036.json","sha256":"14cd56972bdb1bb67bc5602dbb9f4f487f5a98ae219af019e3cd909f19ed683a"},{"path":"lab/strategies/index.json","sha256":"5575741caeba953f4b2b0265a4382d7527adece322bb8573ee55cab8895c54df"},{"path":"docs/trading analysis/2026-09-13_小盘因子经验总结.md","sha256":"c205f4686e1a1afec7165f178973fc8d7a874b0e832f0276a848ea883993553b"},{"path":"lab/conclusions/concl_050.json","sha256":"d0c9e3e90d03f33b7e203350c93850e394279e333bffc38b3233a4d5e4139e19"},{"path":"lab/conclusions/concl_053.json","sha256":"4d34a2e3d9970129554c050390530e0ac7dd3f1f50deca60f4eddbc40527bae3"}],"relations":[{"type":"describes","target":"strategy-factor-small-cap-pure"},{"type":"describes","target":"strategy-factor-small-cap-top10"},{"type":"describes","target":"strategy-factor-small-cap-fscore4"},{"type":"describes","target":"lesson-attribution-before-conclusion"},{"type":"related","target":"principle-size-dominance-orthogonality"},{"type":"related","target":"thread-value-quality"}]}
---

# 小市值/规模因子线

## 一句话

**全仓库最强的已验证效应**：B1 池市值升序多头在 6 个配置下 t 全部 >4.3，纯小盘 Top10 年化超额 +84%；本线同时贡献了仓库最重要的一次归因教训——idea_026「估值效应」最终被证明是小盘溢价的伪装。

## 演化时间线（假设→证据→裁决→决策）

```
2026-08-20  idea_014「小盘溢价」录入（文献 Sharpe 0.747，注意 A 股壳价值/ST 风险）
2026-09-03  concl_033 (exp_026)：market_cap asc 月频 Top20 → 年化 85.18%、超额+78.96%（t=5.32 极显著）
2026-09-03  concl_034/035/036：质量/盈利过滤变体全部极显著——
              fscore≥4: 83.32% (t=5.24) | fscore≥6: 69.75% (t=4.83, 回撤最低 36.1%) | PE>0: 79.80% (t=5.52)
2026-09-04  Top10 复核（见 concl_038 对照①）：纯小盘 90.25%、超额+84.03%（t=4.89）——效应随持股数减少单调增强
2026-09-04  正交性检验（concl_038, exp_032 robustness_test）否决 idea_030：
              亏损深度排序 28.06% (t=2.78) ≪ 亏损池内按市值排序 63.92% (t=4.30) < 纯小盘 90.25%
              → 市值才是亏损池内的有效排序键，「困境反转」不构成独立 alpha（concl_039：亏损过滤为负增量 -26pp）
2026-09-04  idea_014 裁决定案 validated：6 配置证据链一致；用户决策豁免阶段二全市场验证
2026-09-04  在役策略注册：factor-small-cap-pure / factor-small-cap-top10 / factor-small-cap-fscore4
2026-09-13  [小盘因子经验总结](../../docs/trading%20analysis/2026-09-13_小盘因子经验总结.md)（补充实操边界）：
            长期持有是主策略（6.7 年窗口月/季频超额 t≈5.3 极显著）；短期不靠谱（1 年窗口
            三档频率 t≈0.16~0.40 全不显著）；短期涨跌由大盘 regime 驱动而非因子本身；
            频率是噪音（每窗口排序都变），唯一稳定规律是月频≈季频、季频换手最低
```

与[估值质量线](thread-value-quality.md)的交叉：idea_026 的 PE_TTM asc 显著超额（28.06%/t=2.78）经 [concl_037](../../lab/conclusions/concl_037.json) 四向对照（asc/desc/PE>0/PE<0）确认 100% 来自负 PE 亏损股 → 剥离为 idea_030 → 正交检验后并入本线。这是「显著超额 → 成分归因 → 找到真排序键」的完整示范链。

## 现状盘点

- **成立**：小盘溢价在 B1 池极显著且对 TopN/质量过滤稳健；fscore≥6 过滤版以 15pp 年化收益换取 6pp 回撤改善（85→70%，39→36%）。
- **定位补充（2026-09-13）**：小盘是**慢变量结构性溢价**——长期持有（年尺度）是主策略，短期（1 年窗口）收益纯属噪音且由 regime 驱动，不能据此择时/选频；实操频率月频或季频即可（季频换手最低、摩擦最省）。
- **在役资产**：[factor-small-cap-pure](../strategies/strategy-factor-small-cap-pure.md) / [factor-small-cap-top10](../strategies/strategy-factor-small-cap-top10.md) / [factor-small-cap-fscore4](../strategies/strategy-factor-small-cap-fscore4.md)。
- **已否决**：[亏损股困境反转](thread-value-quality.md)作为独立假设（idea_030 archived）；[factor-pe-ttm-value 策略注销](../strategies/strategy-factor-pe-ttm-value.md)。
- **影子因子族新增（2026-09-15）**：Amihud 非流动性（[concl_050](../../lab/conclusions/concl_050.json) / [concl_053](../../lab/conclusions/concl_053.json)，idea_040）——全参数显著（w10/20/60 t≈3.9~4.0）但与小盘相关 **-0.65**，同窗口纯小盘基线（+81.8%/t=4.83）全面更强 → **非流动性溢价是小盘效应的流动性通道，无独立增量**，rejected。与 idea_026（估值效应→小盘）构成同一规律的第二例：**显著超额先过市值正交检验**（[principle-size-dominance-orthogonality](../principles/principle-size-dominance-orthogonality.md) 佐证）。
- **未关闭的风险**（记录于各 conclusion limitations）：B1 池 499 只的生存偏差、退市新规对亏损/小市值子池的尾部打击、全面注册制下壳价值衰减、极端行情小市值流动性。用户豁免全市场验证是**决策记录**而非风险消除——见 [lesson-b1-pool-survivorship](../lessons/lesson-b1-pool-survivorship.md)。长期持有需前置过滤壳/退市风险（质量/盈利）。

## 未试方向（新 idea 素材）

1. **市值分层单调性**：B1 池内分 5 档观察溢价是否单调（concl_033 next_experiments），可判断「效应是梯度还是仅头部」。
2. **小盘+反转复合**：concl_033 明确提出；反转线已独立 validated（[动量反转线](thread-momentum-reversal.md)），但复合前必须回答「反转超额中有多少是小盘暴露」→ 先做正交性检验再谈复合。
3. **小盘线的执行成本标定**：周频/月频换手对小市值票的实际冲击成本从未测量（全部回测按简化费用模型）。
4. **退市压力测试**：模拟退市新规下亏损子池的净值路径（concl_039 failure_conditions）。

## 相关

- 规律：[市值主导与正交性纪律](../principles/principle-size-dominance-orthogonality.md)（任何新因子先过市值正交检验）、[先归因后下结论](../principles/principle-attribution-discipline.md)
- 教训：[归因不净酿成误判链](../lessons/lesson-attribution-before-conclusion.md)、[B1 池生存偏差与豁免决策](../lessons/lesson-b1-pool-survivorship.md)

## 来源

- [idea_014 小盘溢价](../../lab/ideas/idea_014.json)（含 2026-09-04 裁决定案记录）
- [concl_033](../../lab/conclusions/concl_033.json) / [concl_038 正交性检验](../../lab/conclusions/concl_038.json) / [concl_039 亏损池内小盘](../../lab/conclusions/concl_039.json) / [concl_036 小盘+PE>0 过滤](../../lab/conclusions/concl_036.json) / [concl_050/053 Amihud 影子](../../lab/conclusions/concl_050.json)
- [strategies/index.json](../../lab/strategies/index.json)（在役注册与注销记录）
- [2026-09-13 小盘因子经验总结](../../docs/trading%20analysis/2026-09-13_小盘因子经验总结.md)（长期持有/短期 regime 驱动的实操边界）
