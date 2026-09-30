# change.md — 交付后开发变更记录

> 基线：docs/001-event-driven-rebalance/{intent,spec,plan}.md（plan 于 2026-09-13 定稿 completed）
> 范围：仅记录**用户请求的、发生在 plan 完成之后的代码/配置修复或功能调整**（per ai-native-sdlc SKILL.md：agent 自查修复、测试配套对齐等 routine corrections 不建条目）。

## C1 — 引擎新增 quarterly 调仓档位（用户请求的功能调整）

- 日期：2026-09-13（实施于本需求立项前的频率 A/B 期间；用户确认保留）
- 触发：用户要求回测"周级别以及季度级别"频率 → 引擎需支持 quarterly
- 行为差异：`backtest-factor --rebalance` 新增 `quarterly`（取每季度末交易日调仓）；对既有 daily/weekly/monthly 零影响
- 文件：`tools/backtest_factor.py`（REBALANCE 元组 + `_rebalance_days` 季度分支）、`tools/cli.py`（choices）
- 验证：季度回测实测（同窗口月/季对照）+ 全量回归 OK
- 状态：已接受（保留）

## 遗留与备注

- 代码评审轻微项 L10（avg_cost_drag 口径）、L13（文档计数/缩进风格）记录不改，不影响行为。
