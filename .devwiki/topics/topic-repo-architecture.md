---
{"id":"topic-repo-architecture","type":"topic","title":"仓库架构与运行（三层 + 目录导览）","aliases":["仓库总览","三层架构","目录导览","快速开始"],"status":"implemented","freshness":"fresh","verified_at":"2026-09-15","sources":[{"path":"README.md","sha256":"d4e6211594080843929b68708e164d6655d64e3789747ba2a78839cb30eb4b66"}],"relations":[{"type":"related","target":"topic-tools-data-access"},{"type":"related","target":"topic-tools-backtest"},{"type":"related","target":"topic-portfolio-book"},{"type":"related","target":"concept-docs-requirement-chain"},{"type":"related","target":"entity-trading-dashboard-plugin"}]}
---

# 仓库架构与运行（三层 + 目录导览）

## 一句话

A 股量化研究 + 每日盘后数据管道 + 复盘系统的混合仓库，配 DeepSeek Harness Web 交易看板插件与 Agent 取数 CLI（tools）；仓库以 `feat/trading-research` 分支托管于 [bhnan/deepseek-harness](https://github.com/bhnan/deepseek-harness)。

## 是什么（三层架构）

```
① 盘后数据管道（production）
   每交易日 16:45 cron → run_daily_pipeline.py：
   日历检查 → 市场快照 → 申万行业 → 事件 → 信号 → 复盘 → B1
   产出：schema 校验过的 JSON 资产（data/）+ sha256 manifest
        ▼
② 策略生命周期（lab/）
   Idea → Signal → Strategy → Experiment → Run → Evaluation → Conclusion
   全部 JSON 持久化；定义对象版本化、执行对象不可变
        ▼
③ 量化研究与消费端
   scripts/（validate / backtest / analyze）· tools/（只读取数 CLI）
   plugins/trading-dashboard（Web 看板，8 页签，只读展示）
```

## 边界（各目录职责）

| 目录 | 内容 |
|---|---|
| `pipeline/` | 盘后管道：`io.py` 是**资产写出唯一入口**（schema 校验 + 防 NaN + 原子写 + manifest）、各采集器、B1 股票池日线库 |
| `schemas/` | JSON Schema 契约：`assets/`（数据资产）、`lifecycle/`（11 件套）、`contracts/`、`viz/` |
| `lifecycle/` | 生命周期存储读写（版本化 / 不可变 / fail-fast 校验） |
| `lab/` | 研究仓库（gitignore，独立管理 ≈2.8G）：ideas / signals / strategies / experiments / conclusions / backtests |
| `backtest/` | 回测框架：`MarketData`（as_of 视图）、DSL（含 `sector_rank`）、`BacktestEngine`（t 收盘信号 → t+1 开盘执行，涨跌停/停牌/T+1/费用/护栏强制） |
| `tools/` | Agent 取数 CLI（只读）：`python -m tools <command>` |
| `scripts/` | 入口脚本：`run_daily_pipeline.py`、`review_agent.sh`、`export_*.py`、60+ 研究脚本 |
| `docs/` | 需求链文档（组织约定见 [docs 约定](../concepts/concept-docs-requirement-chain.md)） |
| `plugins/` | `trading-dashboard` 软链 → 看板插件源码仓库（见 [看板插件](../entities/entity-trading-dashboard-plugin.md)） |
| `data/` | 生成数据（大部分 gitignore）+ `.manifest.json` 资产完整性清单 |

## 数据资产与契约

- **落盘只有一条路**：`pipeline/io.py::write_asset()`——schema 校验 fail-fast、`allow_nan=False`、临时文件原子写、登记 `data/.manifest.json`（size + sha256）。
- 路径约定：`data/<domain>/<交易日>/<asset>.json`（如 `data/sector/2026-08-25/members_spot.json`）；源字段原样透传，系统计算字段进 `derived.*`。
- 策略生命周期护栏：as_of 视图物理隔离 / t+1 两阶段执行 / 泄漏自检 / 样本内外切分 / 全矩阵全报。

## 相关

- 取数层：[数据访问接口层（tools CLI）](topic-tools-data-access.md)；回测与实验室写路径：[回测工具化](topic-tools-backtest.md)；组合写路径：[组合台账](topic-portfolio-book.md)
- 策略研究侧知识：策略 Wiki [.wiki](../../.wiki/index.md)
- ⚠️ 已知文档滞后：`README.md` 的「文档索引」小节仍指向 `docs/{intent,spec,plan,data-interfaces}.md`，实际已迁入 `docs/data-access/` 目录（[docs/README.md](../../docs/README.md) 为准）；本页不复制该索引，只登记该缺口。

## 来源

[README.md](../../README.md)
