---
{"id":"strategy-style-rotation-semi-to-health","type":"strategy","title":"半导体→医药风格切换观察（未注册）","aliases":["style-rotation-semiconductor-to-healthcare"],"status":"proposed","verdict":"pending","freshness":"unknown","verified_at":null,"sources":[{"path":"lab/strategies/style-rotation-semiconductor-to-healthcare/versions/v20260710/strategy.json","sha256":"f9b5c2ba4d7e2e7cd25c964eb11ee91086ed0d6830060d38ae7f3fea32760336"}],"relations":[{"type":"related","target":"thread-style-rotation"},{"type":"related","target":"thread-sector-fundflow"}]}
---

# 半导体→医药风格切换观察（未注册）

## 一句话

2026-07-10 单日事件（「医药大涨、半导体暴跌」）触发的风格切换假设探索件——**未入 strategies index、不参与扫描**，作为观察线索归档。

## 构成

- [strategy.json](../../lab/strategies/style-rotation-semiconductor-to-healthcare/versions/v20260710/strategy.json)（v20260710）：trigger_date 2026-07-10 的事件研究契约（old_style=semiconductor / new_style=healthcare），两个候选假设（风格轮动 / 低位修复）
- 自身声明：「单日只能显示轮动压力，确认需要后续数日 follow-through」

## 证据

`verdict: pending`——JSON 自标 `validated_hypothesis` 指的是「假设已被形式化保存」，**不是**回测裁决；无实验、无结论。

## 下游影响

- 它是 [pair-discovery](strategy-style-rotation-pair-discovery.md) 的思想前身（固定配对 → 信号驱动发现，v001 定义里明确引用了这一观察），关系链：单日事件 → 配对假设 → 通用化 DSL
- 若防御型切换观察要继续：走 [concl_005](../../lab/conclusions/concl_005.json) 建议的周期性口径前向跟踪（限定 2024+ 风格周期窗口）

## 来源

[strategy.json](../../lab/strategies/style-rotation-semiconductor-to-healthcare/versions/v20260710/strategy.json)
