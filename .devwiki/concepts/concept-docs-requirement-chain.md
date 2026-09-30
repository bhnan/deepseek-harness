---
{"id":"concept-docs-requirement-chain","type":"concept","title":"docs/ 需求链组织约定（intent → spec → plan → change）","aliases":["docs 约定","需求链","change.md","SDLC 产物链"],"status":"implemented","freshness":"fresh","verified_at":"2026-09-16","sources":[{"path":"docs/README.md","sha256":"69e537e1ac685ac17dd0dd2d85e6f83a1be6fc4f620ae974e48209d7850ee1d3"}],"relations":[{"type":"related","target":"topic-tools-data-access"},{"type":"related","target":"topic-tools-backtest"},{"type":"related","target":"topic-portfolio-book"},{"type":"related","target":"topic-event-driven-rebalance"},{"type":"related","target":"topic-repo-architecture"}]}
---

# docs/ 需求链组织约定（intent → spec → plan → change）

## 陈述

`docs/` 按**需求（initiative）分目录**组织，一个需求一个目录、一条完整 SDLC 产物链，互不混放：

| 文件 | 阶段 | 内容 |
|---|---|---|
| `intent.md` | Plan | 需求：用户/约束/成功标准/非目标 |
| `spec.md` | Design | 施工图：设计决策/架构/命令面/红线 |
| `plan.md` | Build | 实施计划：里程碑/风险 |
| `change.md` | Maintain | **交付后**变更记录（只记用户请求的、plan 完成之后的修复或功能调整） |

现有命名空间（[docs/README.md](../../docs/README.md)）：`data-access/`（+`data-interfaces.md` 字段字典附录）、`backtest-tools/`（+`t1-factor-gap.md` 上游缺口、`iter2-*` 第二轮迭代、`change.md` CHG-001~012）、`001-event-driven-rebalance/`、`plans/`（跨需求设计/实施计划，非需求目录）、`trading analysis/`（研究侧，非 SDLC）。

## 适用条件

- 新需求 → 新目录（英文 kebab-case，如 `backtest-tools/`），走 intent → spec → plan；交付后变更一律追加到该目录 `change.md`。
- **只有 accepted 条目定义现状**：proposed / failed / deferred 变更不定义行为（对齐 ai-native-sdlc 约定）；完成度以 plan/验收为准，不把「已实现」当「已部署授权」。
- 跨需求引用**写全路径**（如 `docs/data-access/spec.md`），避免目录移动后断链；通用约定文档直接放 `docs/` 根下。

## 反例 / 失效模式

- ❌ 把变更写进 `spec.md` 或 `plan.md` 覆盖原文——原文一旦交付即事实源，变更只能进 `change.md`。
- ❌ 目录移动后沿用旧相对路径：2026-09-29 一次 teamai 命名的批量重排曾把 `docs/*` 整体挪进 `docs/trading/`，导致 wiki 全部指纹与正文链接失配（2026-09-30 已回退），是「跨需求引用写全路径」这条约定的反面教材。
- ❌ 把研究结论写进需求目录：`trading analysis/` 是研究侧（非 SDLC）文档，归策略 Wiki [.wiki](../../.wiki/index.md) 消化，本库只保留跨库链接。

## 相关

- 四条需求链各自的交付记录：[数据访问接口层](../topics/topic-tools-data-access.md) · [回测工具化与实验室写路径](../topics/topic-tools-backtest.md) · [组合台账与受控写入](../topics/topic-portfolio-book.md) · [事件/阈值驱动调仓框架](../topics/topic-event-driven-rebalance.md)
- 仓库整体分层与运行方式：[仓库架构与运行](../topics/topic-repo-architecture.md)

## 来源

[docs/README.md](../../docs/README.md)（组织约定唯一出处）
