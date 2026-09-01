# @bhn/trading-tools

该 DSH 插件把交易仓库的 `python -m tools` CLI 注册为 `trading_*` 原生工具。运行时只需要 `repoRoot`（默认 `/root/bhn/trading`），并使用该目录下的 `.venv/bin/python`。

默认注册 19 个工具：市场、个股、信号、研究与实验室工具为只读或显式保存；组合账本只有两个受控写入入口：

- `trading_create_composition`：由明确股票、数量和成本日初始化手工持仓。
- `trading_create_composition_from_strategy`：由归档策略信号建立 T+1 开盘成交的 100 万元等权模拟组合。

工具选择、参数、返回字段、前置条件和后续动作由仓库的 `.dsh/skills/trading-data-access/TOOL_CATALOG.md` 统一维护。不要在插件内复制策略候选、价格或组合账本写入逻辑。

运行本插件的布线测试：

    node --test plugins/trading-tools/test/portfolio-tools-wiring.test.mjs
