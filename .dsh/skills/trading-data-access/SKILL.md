---
name: trading-data-access
description: >-
  指导 Agent 用仓库内的 tools CLI 访问 A 股数据（大盘/板块/个股/组合/复盘/新闻/财报/估值）和
  执行因子回测、实验室生命周期同步（lab-sync）、策略→信号看板注册。适用于数据查询、
  量化研究验证、策略信号扫描、初始化手工持仓或把归档信号转为模拟盘等任务。优先走 tools，不裸读 data/ 文件。
whenToUse: >-
  用户要求分析大盘/板块/个股/组合/信号、生成周报或月报、查看某只股票的表现（价格/K线/新闻/
  财报/估值）、执行因子回测验证思路、同步回测结果到实验室生命周期（Idea→Signal→Conclusion）、
  将已验证的策略注册为每日信号（前端看板展示），或任何需要读取 A 股盘后数据进行分析的任务。
metadata:
  version: 1.4.0
---

# A 股交易数据分析 Skill

本 skill 教 Agent 通过仓库内 `tools/` CLI 完成以下四类任务：

| 任务域 | 说明 | 文档 |
|:---|---|:---|
| 📊 **数据查询** | 大盘快照/板块/个股/组合/复盘/新闻/财报/估值/周期视图 | [DATA_QUERY.md](./DATA_QUERY.md) |
| 🔬 **因子回测** | T1 横截面因子回测（全 metric+过滤/调仓频率/样本内外段）| [BACKTESTING.md](./BACKTESTING.md) |
| 🔄 **实验室同步** | 回测结果→Idea→Signal→Experiment→Run→Evaluation→Conclusion 全链路同步 | [LAB_SYNC.md](./LAB_SYNC.md) |
| 📡 **策略→信号** | 已验证 Idea 注册为每日扫描策略→前端信号看板展示 | [SIGNAL_DASHBOARD.md](./SIGNAL_DASHBOARD.md) |
| 📒 **组合账本** | 显式手工持仓初始化、归档策略信号→T+1 模拟组合、净值唯一来源 | [TOOL_CATALOG.md](./TOOL_CATALOG.md) |

## 快速参考

- **调用约定**：命令格式、输入规范、退出码 → [CONVENTIONS.md](./CONVENTIONS.md)
- **命令速查**：全部 CLI 命令按层组织 → [COMMANDS.md](./COMMANDS.md)
- **数据说明**：缺失处理、日线滞后、只读红线 → [NOTES.md](./NOTES.md)

**优先走 `./.venv/bin/python -m tools <command>`，不裸读 `data/` 文件。**

## 工具路由（必须遵循）

1. **标准数据访问 = `trading_data` 工具**：用与看板 `/api/trading` 一致的逻辑路径寻址（如 `market/{date}/index_spot.json`、`review/{date}/review.json`、`stock/sz002074/daily.json`），`{date}` 用 `date` 参数（缺省最近数据日）填充；不要直接读 `data/` 文件。见 [TOOL_CATALOG.md](./TOOL_CATALOG.md)。
2. 调用任何 trading_* 工具前，先按 [TOOL_CATALOG.md](./TOOL_CATALOG.md) 的先按任务选工具表匹配用户意图。
3. 每个工具的使用场景、必填输入、返回字段、下一步和不适用场景都在该目录中；不得凭工具名猜测参数或把分析用 weights 当作真实持仓。
4. trading_create_composition 只接受明确持仓的组合初始化请求，成本从 cost_date 收盘价读取；它不接受手工价格或权重。
5. trading_create_composition_from_strategy 只接受 strategy_id 和 signal_date，候选必须来自同日归档的 trading_signals 结果；信号日收盘决定、下一交易日开盘成交。
6. trading_backtest_factor 默认只计算，只有 save=true 才会写入实验运行；trading_lab_sync 会写入研究生命周期。任何写入都先确认对象、日期和来源。
7. 组合页面、模拟盘和后续分析都以组合账本为事实来源。写入成功后报告返回的 ID、预期成交或估值时间，不能声称尚未发生的收益。
