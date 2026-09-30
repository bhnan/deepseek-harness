# Wiki schema

页面类型与目录见 `config.json`（profile: software，3 类页面）。核心约定：**页面是节点，关系是主体**——每页正文必须写明上下游（需求从哪来、交付了什么、约束了谁），frontmatter 的 relations 供 Agent 机械遍历。来源统一为 `docs/` 需求链文件（`sources` 带 sha256 指纹）。

## 页面类型

| type | 目录 | 边界 | 正文强制小节 |
|---|---|---|---|
| `topic` | `topics/` | 一个需求/交付面的**交付记录摘要**（如数据访问接口层、回测工具化、组合台账、事件调仓框架），对应 `docs/<需求>/` 的 intent→spec→plan→change 链。 | 一句话 / 是什么（交付记录摘要）/ 边界 / 相关 / 来源 |
| `entity` | `entities/` | 一个模块/接口的知识页（如 PortfolioBook、tools CLI、factor_signal）。 | 构成 / 边界 / 消费方 |
| `concept` | `concepts/` | 领域规则与设计权衡（如受控写入纪律、护栏红线、聚合口径单点）。 | 陈述 / 适用条件 / 反例 |

## 状态与字段约定

- 允许 status（frontmatter 契约仅此六种）：proposed / accepted / implemented / released / superseded / unknown。本仓库映射：已交付需求=`implemented`，已否决/撤销=`superseded`，只拍板未实现=`accepted`。
- `verified_at` 填交付/验收落定日期；`freshness` 由源文件哈希自动复核。
- **只记 accepted 的 change.md 条目为现状**：proposed / failed / deferred 变更不定义行为（对齐 ai-native-sdlc 约定）。完成度以 plan/验收为准，不把「已实现」当「已部署授权」。

## relations 惯用方向（只用标准六种）

- topic → related → topic（同一工具链上下游，如取数 → 回测 → 组合 → 事件调仓）
- entity → depends_on → entity（模块依赖）
- topic → implements → concept（交付实现某条开发约定）

**跨库引用（本 Wiki ↔ 策略 Wiki `.wiki/`）不用 relations**（relations 只在本库解析）：一律用相对 Markdown 链接，如 `../../.wiki/threads/thread-methodology.md`，并在链接文字里标注「（策略 Wiki）」。

## 与 docs/ 需求链的一致性

- `docs/<需求>/` 的 intent → spec → plan → change 是唯一事实源；Wiki 冲突时改 Wiki 并在 `log.md` 记一行。
- 正文引用需求文件用相对链接（如 `../../docs/backtest-tools/spec.md`）。
- 新需求交付后的回写责任：更新对应 topic 页 + `index.md`/`overview.md` + `log.md` 一行。
