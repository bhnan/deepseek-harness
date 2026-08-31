---
name: trading-data-access
description: >-
  指导 Agent 用仓库内的 tools CLI 访问 A 股数据（大盘/板块/个股/组合/复盘/新闻/财报/估值）和
  执行因子回测、实验室生命周期同步（lab-sync）、策略→信号看板注册。适用于数据查询、
  量化研究验证、策略信号扫描等任务。优先走 tools，不裸读 data/ 文件。
whenToUse: >-
  用户要求分析大盘/板块/个股/组合/信号、生成周报或月报、查看某只股票的表现（价格/K线/新闻/
  财报/估值）、执行因子回测验证思路、同步回测结果到实验室生命周期（Idea→Signal→Conclusion）、
  将已验证的策略注册为每日信号（前端看板展示），或任何需要读取 A 股盘后数据进行分析的任务。
metadata:
  version: 1.2.0
---

# A 股交易数据分析 Skill

本 skill 教 Agent 通过仓库内 `tools/` CLI 完成以下四类任务：

| 任务域 | 说明 | 文档 |
|:---|---|:---|
| 📊 **数据查询** | 大盘快照/板块/个股/组合/复盘/新闻/财报/估值/周期视图 | [DATA_QUERY.md](./DATA_QUERY.md) |
| 🔬 **因子回测** | T1 横截面因子回测（全 metric+过滤/调仓频率/样本内外段）| [BACKTESTING.md](./BACKTESTING.md) |
| 🔄 **实验室同步** | 回测结果→Idea→Signal→Experiment→Run→Evaluation→Conclusion 全链路同步 | [LAB_SYNC.md](./LAB_SYNC.md) |
| 📡 **策略→信号** | 已验证 Idea 注册为每日扫描策略→前端信号看板展示 | [SIGNAL_DASHBOARD.md](./SIGNAL_DASHBOARD.md) |

## 快速参考

- **调用约定**：命令格式、输入规范、退出码 → [CONVENTIONS.md](./CONVENTIONS.md)
- **命令速查**：全部 CLI 命令按层组织 → [COMMANDS.md](./COMMANDS.md)
- **数据说明**：缺失处理、日线滞后、只读红线 → [NOTES.md](./NOTES.md)

**优先走 `./.venv/bin/python -m tools <command>`，不裸读 `data/` 文件。**