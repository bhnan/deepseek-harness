# docs — 文档目录

按**需求（initiative）分目录**组织，每个目录容纳该需求完整的 SDLC 产物链（intent → spec → plan → change），互不混放。

## 目录结构

```
docs/
├── README.md                        # 本文件：组织约定
├── data-access/                     # 需求：数据访问接口（tools CLI，已交付）
│   ├── intent.md                    #   Plan：需求（用户/约束/成功标准/非目标）
│   ├── spec.md                      #   Design：施工图（设计决策/架构/命令面/红线）
│   ├── plan.md                      #   Build：实施计划（里程碑/风险）
│   └── data-interfaces.md           #   附录：接口字段字典（唯一出处）
├── backtest-tools/                  # 需求：回测工具化 + 实验室写路径（已交付，含 iter2）
│   ├── intent.md / spec.md / plan.md
│   ├── t1-factor-gap.md             #   上游：T1 因子能力缺口分析
│   ├── iter2-intent.md / iter2-spec.md / iter2-plan.md   # 第二轮迭代
│   └── change.md                    #   交付后变更记录（CHG-001~012）
├── 001-event-driven-rebalance/      # 需求：事件/阈值驱动调仓框架（已交付）
│   ├── intent.md / spec.md / plan.md
│   └── change.md                    #   交付后变更记录
├── plans/                           # 跨需求的设计/实施计划（非需求目录）
│   └── 2026-09-01-composition-book-{design,implementation}.md   # 组合台账
└── trading analysis/                # 交易分析文档（研究侧，非 SDLC）
    └── {YYYY-MM-DD}_{内容summary}.md  # 按日期命名，章节骨架见 AGENTS.md
```

## 约定

1. **新需求 = 新目录**：目录名用英文 kebab-case（如 `backtest-tools/`），内含该需求的 `intent.md` → `spec.md` → `plan.md`；交付后变更记入 `change.md`——**只 accepted 条目定义现状**，proposed / failed / deferred 不生效。
2. **跨需求引用写全路径**：如 `docs/data-access/spec.md`，避免目录移动后断链。
3. **非需求文档**：分析/计划类文档放 `trading analysis/`（按 `YYYY-MM-DD_主题` 命名）或 `plans/`，不混入需求目录。
4. **通用约定文档**（如构建规范）直接放 `docs/` 根下。
