# 策略→信号看板（Signal Dashboard）

将已验证的 Idea 注册为**每日扫描策略**，自动出现在前端信号页。

## 整体流程

```
回测验证 → lab-sync 同步到 lab → 注册策略 → pipeline 每日扫描 → 前端信号卡展示
```

## 1. 注册策略

在 `lab/strategies/<strategy_id>/versions/v001/` 下创建 `strategy.json`：

```json
{
 "strategy_id": "factor-pe-ttm-value",
 "signal_type": "factor_ranking",          // 必填：标记扫描类型
 "factor_signal": {                         // 因子扫描配置
   "metric": "pe_ttm",
   "args": {},
   "order": "asc",
   "top_n": 10,
   "rebalance": "monthly",
   "filter": null
 },
 "strategy_schema": {                       // 策略元信息
   "identity": {
     "id": "factor-pe-ttm-value",
     "name": "PE_TTM 估值因子",
     "description": "低PE选股"
   }
 }
}
```

然后在 `lab/strategies/index.json` 的 `strategies` 数组加入该 id：

```json
{"strategies": ["style-rotation-signal-driven-pair-discovery", "factor-pe-ttm-value", "..."]}
```

## 2. 策略类型

| `signal_type` | 扫描函数 | 数据源 | 输出格式 |
|:---|---:|:---|:---|
| `sector_rotation` | `run_sector_rotation_scan()` | `sw_daily.parquet`（31 个申万行业） | 板块配对（疲劳×修复）|
| `factor_ranking` | `run_stock_factor_scan()` | B1 池日线 + 因子面板（PE_TTM/FSCORE parquet） | top_n 持仓 + 当日涨跌 |

### factor_ranking 配置字段

| 字段 | 缺省 | 说明 |
|:---|---:|:---|
| `metric` | `pe_ttm` | 因子 metric 名称 |
| `args` | `{}` | 因子参数 |
| `order` | `asc` | `asc`=反转/低估值, `desc`=动量/高估值 |
| `top_n` | `10` | 持仓数 |
| `rebalance` | `monthly` | 仅描述，扫描每日跑 |
| `filter` | null | 可选 DSL 筛选 `{"metric":"fscore","op":">=","value":6,"args":{}}` |

## 3. 每日扫描

`pipeline/collect_signals.py` 每日盘后自动调用：

- 遍历 `lab/strategies/index.json` 注册表
- 按 `signal_type` 分发到对应扫描函数
- 结果写到 `data/signals/<date>/signals.json`

## 4. 验证信号输出

```bash
# 查看当日信号
cat data/signals/2026-08-28/signals.json

# 查看注册的策略
cat lab/strategies/index.json
```

## 5. 前端信号卡展示

前端读取 `data/signals/<date>/signals.json`，每张策略卡显示：

| 要素 | 数据字段 |
|:---|---:|
| 策略名称 | `strategy_name` |
| 信号状态备注 | `derived.signal_note` |
| 当日涨跌幅 | `derived.change_pct` |
| 持仓列表 | `derived.constituents[]`（symbol + name + weight）|
| DSL 规则 | `derived.dsl_rules`（fatigue/repair/pairing）|