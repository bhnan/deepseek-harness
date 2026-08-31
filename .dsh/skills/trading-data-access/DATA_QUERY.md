# 数据查询（Data Query）

A 股盘后数据快照与周期视图。

## 层 1 — 交易日

```bash
tools dates                          # 最近 5 个交易日
tools dates -n 10                    # 最近 10 个
tools dates --start 2026-01-01 --end 2026-06-30  # 区间
tools latest                         # 最近有数据交易日
```

## 层 2 — 当日快照

```bash
# 大盘
tools market --date 2026-08-28

# 申万一级行业
tools sectors --date 2026-08-28
tools sectors --date 2026-08-28 --top 5 --bottom 5   # 截断

# 股票集合快照（组合/信号候选）
tools universe --date 2026-08-28 --symbols sh600519,sz002074
tools universe --date 2026-08-28 --symbols a,b --weights 0.5,0.5 --label my_portfolio

# 个股
tools stock --date 2026-08-28 --code sh600519

# 复盘
tools review --date 2026-08-28

# 公告/快讯
tools events --date 2026-08-28

# 策略信号扫描结果
tools signals --date 2026-08-28
```

## 层 2 — 个股专题

```bash
# 区间相关公告+快讯
tools stock-news --code sh600519 -n 5
tools stock-news --code sh600519 --start 2026-01-01 --end 2026-06-30

# PIT 财报（缺省最近 4 期）
tools financials --code sh600519
tools financials --code sh600519 --reports 8

# 估值序列（PE_TTM / PB / 总市值）
tools valuation --code sh600519 -n 5
tools valuation --code sh600519 --start 2026-01-01 --end 2026-06-30
```

## 层 3 — 周期视图

把 N 天合成一个周期——stats（统计摘要）或 bars（K 线）。

```bash
# 指数周期统计
tools series --view '{"type":"index","symbols":["sh000001"]}' -n 5

# 板块 K 线
tools series --view '{"type":"sector","symbols":["801010"]}' -n 5 --mode bars

# 个股周期
tools series --view '{"type":"stock","symbols":["sz002074"]}' -n 20 --granularity week

# 组合净值聚合
tools series --view '{"type":"universe","symbols":["sh600519","sz002074"],"weights":[0.7,0.3]}' -n 5

# 复盘演变汇总
tools review-digest -n 5

# 个股综合包（价格+K线+新闻+财报+估值+快照）
tools stock-profile --code sz002074 -n 5
tools stock-profile --code sz002074 -n 10 --blocks price,news   # 只取子集
```

### `--view` JSON 格式

| 目标 | `type` | `symbols` 示例 | 可选 |
|:---|---:|:---|---:|
| 指数 | `index` | `["sh000001", "sh000300"]` | — |
| 板块 | `sector` | `["801010"]` | — |
| 个股 | `stock` | `["sz002074"]` | — |
| 集合 | `universe` | `["sh600519", "sz002074"]` | `weights`, `label` |

### `--mode` 可选值

| 模式 | 输出 |
|:---|---:|
| `stats`（缺省） | 首尾价/区间涨跌幅/波动率/正负天数/持续性 |
| `bars` | OHLC K 线序列 |