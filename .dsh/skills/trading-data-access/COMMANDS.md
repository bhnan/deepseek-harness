# 命令面参考（CLI Commands）

按数据层次组织，从时间到快照到周期到回测。

## 层 1 — 时间

```bash
tools dates                  # 最近 5 个交易日
tools dates -n 10            # 最近 10 个交易日
tools dates --start 2026-01-01 --end 2026-06-30   # 区间内交易日
tools latest                 # 最近有数据交易日
```

## 层 2 — 快照

```bash
tools market --date D                  # 大盘：5指数 + 宽度（涨跌家数/涨跌停/成交额）
tools sectors --date D                 # 申万一级行业全量（按涨跌幅排序）
tools sectors --date D --top 5         # 前5名
tools sectors --date D --bottom 5      # 后5名
tools universe --date D --symbols a,b              # 股票集合快照
tools universe --date D --symbols a,b --weights 0.5,0.5 --label my_portfolio
tools stock --date D --code C          # 单只个股快照
tools review --date D                  # 每日复盘（summary/regime/trend/risk）
tools events --date D                  # 公告/快讯
tools signals --date D                 # 策略信号扫描结果
```

## 组合账本（受控写入）

    tools portfolio-create --request <手工组合请求 JSON>
    tools portfolio-create-from-strategy --strategy-id <已归档策略 ID> --signal-date <信号交易日>
    tools portfolio-close --composition-id <组合 ID> --reason <原因>   # 冻结：停估值/调仓，账本保留
    tools portfolio-remove --composition-id <组合 ID>                  # 删除：先归档至 data/portfolio/backups/ 再移除

手工请求必须包含 id、name、cost_date 和 positions[{symbol,quantity,name?}]。成本价只能由 cost_date 的收盘价计算；不接受价格或权重字段。

close/remove 是组合生命周期管理：close 后 mark_to_market 跳过（status=closed），remove 把最终状态归档到 backups 后从账本移除；两者都拒绝有未成交订单（pending）的组合。DSH 工具名：trading_close_composition 与 trading_remove_composition。

策略模拟组合只能读取 data/signals/<signal_date>/signals.json 中该 strategy_id 的 derived.constituents。信号日收盘决定，下一个交易日开盘成交，初始资金 1,000,000 元、目标等权、100 股整手向下取整，余数留作现金。

DSH 工具名：trading_create_composition 与 trading_create_composition_from_strategy。两者都会写组合账本；先按 TOOL_CATALOG.md 核对前置条件。

## 实验室关联链路（lineage）

```bash
tools lineage --check                 # 一致性校验：孤儿节点/断链/反向索引漂移/注册表漂移
tools lineage --idea idea_014         # 派生某 idea 的完整链路（信号→策略→组合）
```

关联关系的唯一事实来源是各文件的原生键：`signal.idea_id`、`strategy.idea_id/signal_id`、`composition.definition.strategy_id`；`idea.linked_signals/linked_strategies` 仅为看板展示维护的反向索引（lab-sync signal 会自动追加，lineage --check 会发现漂移）。

## 层 2 — 个股专题

```bash
tools stock-news --code C                   # 近5日该股公告+快讯
tools stock-news --code C -n 20             # 近20日
tools stock-news --code C --start D --end D # 区间
tools financials --code C                   # PIT财报（缺省最近4期）
tools financials --code C --reports 8       # 最近8期
tools valuation --code C                    # PE_TTM/PB/市值序列
tools valuation --code C -n 20
```

## 层 3 — 周期视图

```bash
tools series --view '<json>'                   # N天周期统计（缺省5天）
tools series --view '<json>' --mode bars        # K线
tools series --view '<json>' --mode stats --granularity week
tools series --view '<json>' -n 20             # 20个交易日
tools review-digest                            # 复盘演变汇总（缺省5天）
tools review-digest -n 20
tools stock-profile --code C                   # 个股综合包（price+bars+news+financials+valuation+snapshot）
tools stock-profile --code C -n 10 --blocks price,news  # 只取价格+新闻
```

### `--view` 示例

| 目标 | 示例 |
|:---|---:|
| 指数 | `{"type":"index","symbols":["sh000001"]}` |
| 板块 | `{"type":"sector","symbols":["801010"]}` |
| 个股 | `{"type":"stock","symbols":["sz002074"]}` |
| 组合/信号候选 | `{"type":"universe","symbols":["sh600519","sz002074"],"weights":[0.7,0.3],"label":"测试"}` |

## 因子回测（T1）

```bash
# 动量 Top5，月频调仓，基准中证500
tools backtest-factor --factor '{"metric":"return","args":{"window":20}}' \
    --rebalance monthly --top-n 5 --order desc --benchmark sh000905

# 反转 = asc 排序
tools backtest-factor --factor '{"metric":"return","args":{"window":5}}' \
    --rebalance weekly --top-n 10 --order asc

# 带 FSCORE 过滤
tools backtest-factor --factor '{"metric":"return","args":{"window":5}}' \
    --filter '{"metric":"fscore","op":">=","value":6,"args":{}}' \
    --top-n 10 --order asc

# 组合 filter（iter2：AND/OR/NOT 任意嵌套）
tools backtest-factor --factor '{"metric":"market_cap","args":{}}' \
    --filter '{"operator":"AND","conditions":[{"metric":"pe_ttm","op":"<","value":0,"args":{}},{"metric":"market_cap","op":"<","value":50,"args":{}}]}' \
    --top-n 10 --order asc

# ⭐ 假设验证标准姿势（必带 --diagnostics，否则结论无 rank-IC 证据）
tools backtest-factor --factor '{"metric":"return","args":{"window":5}}' \
    --order asc --top-n 10 --diagnostics --ic-horizons '[5,20]' \
    --industry-neutral industry_rank --save --experiment-id idea_xxx

# PE_TTM 估值因子
tools backtest-factor --factor '{"metric":"pe_ttm","args":{}}' \
    --top-n 10 --order asc

# 正式落盘
tools backtest-factor --factor '...' --save --experiment-id idea_005
```

**可用 metric**：`return`, `volatility`, `high_gap`, `pos_ratio`, `volume_ratio`, `beta`, `resid_momentum`, `ma_ratio`, `pe_ttm`, `fscore`, `market_cap`, `roa`, `asset_growth` 等。

**回测护栏**：as_of（未来不可见）+ t+1_execution（信号日次晨开盘成交）+ leak_check（财报PIT）。

**判读**：超额显著为正 → 支持假设；超额为负或不显著 → 拒绝/存疑；护栏任一 false → 作废。
**诊断判读**（带 `--diagnostics` 时）：`|IC mean|≥0.03` 且 `|ICIR|≥0.5` 有择股信息；与 market_cap/反转相关 >0.6 → 疑似小盘溢价/反转的影子因子（详见 BACKTESTING.md）。

## 实验同步（lab-sync）

```bash
# 全链路：回测→Idea→Signal→Experiment→Run→Evaluation→Conclusion
tools lab-sync backtest <idea_id> --data '<json>'

# 单步
tools lab-sync idea <idea_id> --data '{"status":"testing","note":"..."}'
tools lab-sync experiment <signal_id> --data '{"purpose":"...","start":"...","end":"..."}'
tools lab-sync conclusion <idea_id> <experiment_id> --data '{"verdict":"...","summary":"..."}'
```

**DSH 工具名**：`trading_lab_sync`（通过 `.dsh/plugins/trading-tools` 注册）。