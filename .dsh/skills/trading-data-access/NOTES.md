# 数据注意事项（Notes）

## 缺失处理

- 返回 `null`/空态，不伪造数据。
- 集合（universe）内无行情的股票标进 `na` 字段。
- 估值接口带 `coverage` 字段反映数据陈旧度。

## 日线滞后

`sw_daily.parquet` 和个股日线 parquet 可能滞后于快照数据（例如日线只到 08-18 而快照到 08-26）。bars 窗口无数据时返回空，属**正常数据状态**，选窗口时留意。

## 只读红线

- **本 CLI 只读**，不写 `data/` 或 `lab/` 目录下任何文件。
- 写 lab 文件（如回测落盘、lifecycle 同步）是 `tools lab-sync` 的职责，通过 `lifecycle/store.py` 写入，不手动编辑 JSON。
- 验证策略注册到 `lab/strategies/` 是例外——那属于**配置定义**而非数据写入。

## 数据来源

| 数据 | 来源 |
|:---|---:|
| 个股日线 | `data/stock/daily/<symbol>/hfq.parquet` |
| 指数日线 | `data/market/index_daily.parquet` |
| 板块日线 | `data/sector/sw_daily.parquet` |
| PE_TTM/PB/市值 | `data/pit_valuation/`（按代码单 CSV） |
| 财报（PIT） | `data/pit_financial/factor_panel_b1.parquet` + `fscore_panel_b1.parquet` |
| 信号输出 | `data/signals/<date>/signals.json` |