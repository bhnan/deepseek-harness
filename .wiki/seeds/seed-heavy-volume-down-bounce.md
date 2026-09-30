---
{"id":"seed-heavy-volume-down-bounce","type":"seed","title":"放量下跌反弹（量比>1.2 对照假设）","aliases":["放量反弹"],"status":"proposed","freshness":"unknown","verified_at":null,"decision":"open","sources":[{"path":"lab/conclusions/concl_041.json","sha256":"d3b4baa60cd8e4f856f30c0dff82a3fe3a7697e26d39806ac33a057e6879f49e"},{"path":"lab/conclusions/concl_008.json","sha256":"03328c2ff750f90da141cca447f0ec592198c3ab3df70fa30dd1b9b480f9d01d"},{"path":"lab/conclusions/concl_017.json","sha256":"8a2e3e6f5d02d8b9ae71a1a5e673bb67c29624b6bc5b660e1e209efc04637ba9"}],"relations":[{"type":"related","target":"principle-reversal-over-momentum"},{"type":"related","target":"lesson-volume-filter-no-increment"},{"type":"related","target":"lesson-reversal-needs-frequency"},{"type":"related","target":"thread-momentum-reversal"}]}
---

# 放量下跌反弹（量比>1.2 对照假设）

## 想法陈述

concl_041 关闭「缩量下跌反弹」时留下的反向假设：如果缩量下跌是买盘真空，那么**放量下跌（量比>1.2）才是真正的恐慌出清**——出清后的反弹应该更强。在 5 日反转框架内检验「量比>1.2 过滤」是否为正增量。

## Wiki 依据

- **支持面**：
  - [concl_008](../../lab/conclusions/concl_008.json) 量价四象限全景：「放量下跌后未来收益反而高（20日 +100.8bp，t=15.33，恐慌出清后反弹）」——全期口径下本假设方向有直接证据
  - 反转母效应成立且稳健（[principle-reversal-over-momentum](../principles/principle-reversal-over-momentum.md)；concl_041 对照 t=3.01）——承接框架现成
  - 来源是已裁决结论的 next_experiments，非空想立项
- **风险面**：
  - **同族过滤刚刚失败**：量比<0.8 负增量（[lesson-volume-filter-no-increment](../lessons/lesson-volume-filter-no-increment.md)）——本 seed 必须正面回答「为什么方向翻转就有效」
  - concl_008 的量价证据来自 2014-2026 全期口径，而该结论与 concl_017 存在未仲裁的区间分歧（[lesson-window-sensitivity](../lessons/lesson-window-sensitivity.md)）——放量象限在 2020-2026 是否仍成立未知
  - 「过滤增强」类假设的先验本来就偏弱（母效应可能已覆盖全部信息）
- **差异面**：与失败案例共享「量比过滤」形式，但方向假设相反且有全期口径的正向证据（+100.8bp）；且本次设计**从第一天起就带同参对照**，不再重演先立假显著再纠错的剧本

## 初步可行性评估

**弱可行（置信度：低-中）**。这是一个「便宜、设计干净、但有明确败诉前科」的假设：最大的可能是它同样被同参对照证伪（放量信息与跌幅信息高度共线）。价值在于：一次性的低成本实验，无论成败都能关闭「量价×反转」整族问题——成功则升级反转策略，失败则把「量比家族无增量」从单点观察升级为规律。

## 演进建议

1. 第一步（先仲裁历史分歧）：在 2020-2026 窗口复算 concl_008 的放量下跌象限（对齐 panel/事件口径），确认 +100.8bp 是否在保守区间存活——不存活则 seed 直接 rejected，引用 [lesson-window-sensitivity](../lessons/lesson-window-sensitivity.md)。
2. 第二步：三臂对照（A=纯反转 Top50 / B=A∩量比>1.2 / C=A∩量比<0.8 复核），rank-IC + 月度超额 t 双指标；处理重叠窗口（吸取 t=17.65 教训）。
3. 护栏：B1 池、周频、全矩阵全报、空集调仓日志（缩量家族曾出现 4 个空集日）。
4. 决断点：B>A 且 t≥2 → promoted 进 lab/ideas 走生命周期；B≤A → rejected 并把「量比家族」写入规律页失效模式。

## 决议

open（2026-09-12 建档，等待讨论）

## 来源

[concl_041 next_experiments](../../lab/conclusions/concl_041.json)（假设来源）/ [concl_008](../../lab/conclusions/concl_008.json)（放量下跌象限证据）/ [concl_017](../../lab/conclusions/concl_017.json)（口径分歧方）
