# 数据注意事项（Notes）

## 缺失处理

- 返回 `null`/空态，不伪造数据。
- 集合（universe）内无行情的股票标进 `na` 字段。
- 估值接口带 `coverage` 字段反映数据陈旧度。

## 日线滞后

`sw_daily.parquet` 和个股日线 parquet 可能滞后于快照数据（例如日线只到 08-18 而快照到 08-26）。bars 窗口无数据时返回空，属**正常数据状态**，选窗口时留意。

## 写入边界

- 除下列受控入口外，所有数据访问工具只读；不要直接编辑 data、lab 或 portfolio/compositions 下的 JSON。
- backtest-factor 默认只计算；save=true 才会写入不可变的 lab/runs。
- lab-sync 是实验室生命周期写入入口；只能同步已经得到的回测或评估证据。
- portfolio-create 只能从明确股票和数量创建手工组合，并从 cost_date 的收盘价计算成本。
- portfolio-create-from-strategy 只能使用已经归档的策略信号，建立 T+1 开盘成交的 1,000,000 元等权模拟组合。
- 写入成功后以工具返回的 ID 为准。若前置数据不存在或订单冲突，保留错误并修正输入，不要绕过工具手动改文件。

## 数据来源

| 数据 | 来源 |
|:---|---:|
| 个股日线 | `data/stock/daily/<symbol>/hfq.parquet` |
| 指数日线 | `data/market/index_daily.parquet` |
| 板块日线 | `data/sector/sw_daily.parquet` |
| PE_TTM/PB/市值 | `data/pit_valuation/`（按代码单 CSV） |
| 财报（PIT） | `data/pit_financial/factor_panel_b1.parquet` + `fscore_panel_b1.parquet` |
| 信号输出 | `data/signals/<date>/signals.json` |