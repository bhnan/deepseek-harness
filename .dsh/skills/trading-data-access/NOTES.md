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

## 数据访问与来源

**标准访问 = `trading_data` 工具（逻辑路径，与看板 `/api/trading` 一致），不要直接读 `data/` 文件。** 下表是底层存储布局，仅供排障参考；`{date}` 用具体日期或 `trading_data` 的 `date` 参数（缺省=最近数据日）替换。

| 逻辑路径（trading_data） | 底层存储 | 覆盖 |
|:---|---:|---:|
| `market/{date}/index_spot.json`、`a_spot.json`、`breadth.json`、`quotes_subset.json` | `data/market/<date>/` | 逐日 |
| `review/{date}/review.json` | `data/review/<date>/` | 逐日（Agent 生成） |
| `sector/{date}/sw_l1_spot.json`、`members_spot.json` | `data/sector/<date>/` | 逐日 |
| `events/{date}/announcements.json` | `data/events/<date>/` | 逐日 |
| `signals/{date}/signals.json` | `data/signals/<date>/` | 逐日 |
| `watchlist.json` | `data/watchlist.json` | 用户配置 |
| `stock/{code}/daily.json`（日线导出） | `data/stock/daily/<sym>/hfq.parquet` | 全市场 5,550 只 |
| `index/{code}/daily.json` | `data/market/index_daily.parquet` | 5 大指数 |
| `sector/{code}/daily.json` | `data/sector/sw_daily.parquet` | 31 申万一级 |
| 估值（`trading_valuation`） | `data/pit_valuation/{pe_ttm,pb,market_cap_yi}/<6位code>.csv` | 全市场 5,551 只 |
| 财报（`trading_financials`） | `data/pit_financial/raw_profit_sheets\|raw_balance_sheets\|raw_cashflow_sheets/<SYM>.csv` + 规范化面板 `factor_panel_*.parquet` | 全市场 5,551 只 |
| 交易日历 | `data/calendar/trade_dates.json` | 全历史 |
| 全市场清单 | `data/reference/all_a_codes.json` | 5,551 只（含北交所） |
| 原油（外部研究数据，直接读 parquet） | `data/macro/oil/wti_spot_fred.parquet`、`brent_spot_fred.parquet` | FRED/EIA 现货 1986 起 |
| 生命周期（`trading_lab_sync`） | `lab/{ideas,signals,strategies,experiments,runs,evaluations,conclusions}` | 版本化/不可变 |

**PIT 说明**：财报/估值带 `NOTICE_DATE` 时点字段，回测引擎 `as_of` 视图只暴露 `NOTICE_DATE ≤ 决策日` 的数据——财务类因子无需自己对齐披露时点。
**原油数据**：单源 FRED（EIA 官方），cron `oil-daily` 每天 16:30 更新；回测对齐「油价观测日 D → A 股交易日 D+1」，日更最新观测为 T-2；详见 `data/macro/oil/README.md` 与 DATA_QUERY.md「外部数据 — 原油」。
**采集进度**：`data/logs/*_state.json`（估值/日线/财报采集断点续传状态，内部用）。