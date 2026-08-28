# docs — 文档目录

按**需求（initiative）分目录**组织，每个目录容纳该需求完整的 SDLC 产物链（Plan → Design → Build），互不混放。

## 目录结构

```
docs/
├── README.md                        # 本文件：组织约定
├── data-access/                     # 需求：数据访问接口（tools CLI，已交付）
│   ├── intent.md                    #   Plan：需求（用户/约束/成功标准/非目标）
│   ├── spec.md                      #   Design：施工图（设计决策/架构/命令面/红线）
│   ├── plan.md                      #   Build：实施计划（里程碑/风险，已批准执行）
│   └── data-interfaces.md           #   附录：接口字段字典（唯一出处）
└── backtest-tools/                  # 需求：回测工具化（进行中）
    ├── intent.md                    #   Plan：需求（T1 因子模板 + DSL 扩展 + 落盘）
    └── t1-factor-gap.md             #   上游：T1 因子能力缺口分析
```

## 约定

1. **新需求 = 新目录**：目录名用英文 kebab-case（如 `backtest-tools/`），内含该需求的 `intent.md` → `spec.md` → `plan.md` 及配套分析文档。
2. **跨需求引用写全路径**：如 `docs/data-access/spec.md`，避免目录移动后断链。
3. **通用约定文档**（如将来有的构建规范）直接放 `docs/` 根下。
