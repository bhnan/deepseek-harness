# DSH 交易工具目录

本目录是 `trading_*` 工具的任务路由表。先按用户意图选工具，再根据返回字段决定下一步；除受控写入工具外，不要直接读写 `data/`、`lab/` 或组合账本 JSON。

## 标准访问接口（统一入口）

**`trading_data`** 是 A 股数据的**标准只读访问接口**——用与看板 `/api/trading` 完全一致的逻辑资源路径寻址，Agent 无需（也不应）直接读 `data/` 文件。

| 参数 | 说明 |
|:---|:---|
| `path` | 逻辑资源路径（必填）：`market/{date}/index_spot.json`、`review/{date}/review.json`、`sector/{date}/sw_l1_spot.json`、`events/{date}/announcements.json`、`signals/{date}/signals.json`、`market/{date}/breadth.json`、`watchlist.json`、`stock/{code}/daily.json`、`sector/{code}/daily.json`、`index/{code}/daily.json`、`aggregate.json?symbols=...`、`lab/list.json`、`latest.json` 等 |
| `date` | 可选：填充 `path` 中 `{date}` 占位符（缺省=最近有数据交易日） |

示例：
- `trading_data(path="market/{date}/index_spot.json")` → 最近一天 5 大指数
- `trading_data(path="review/{date}/review.json")` → 最近复盘
- `trading_data(path="stock/sz002074/daily.json")` → 个股日线 K 线
- `trading_data(path="aggregate.json?symbols=sz002074,sh601398")` → 等权净值 K 线

**与语义命令工具的关系**：`trading_data` 是通用标准入口（按路径取任意已落盘资产 + 看板派生接口）；下方的语义命令工具（`trading_market`/`trading_series`/`trading_stock_profile` 等）是按任务封装的便捷形态。简单取数优先 `trading_data`，复杂分析用语义工具。寻址与看板 `data/` 布局一致，`{date}` 可替换为具体日期。

## 先按任务选工具

| 用户目标 | 第一步 | 常见下一步 | 不要直接做 |
|:---|:---|:---|:---|
| “今天/某天市场怎么样” | `trading_latest` 或 `trading_dates` 确定交易日 | `trading_market`、`trading_sectors`、`trading_review` | 用自然日猜交易日 |
| “这只股票如何” | `trading_stock` | `trading_stock_profile`，或按问题补 `stock_news` / `financials` / `valuation` | 把单日快照当长期结论 |
| “这些股票/组合表现如何” | `trading_universe` | `trading_series`（周期）、`trading_stock_news`（原因） | 将候选权重当成真实持仓 |
| “策略今天给了什么信号” | `trading_signals` | 读 `derived.constituents`；需要模拟盘时用策略建组合工具 | 从提示词或手工列表重建策略候选 |
| “验证一个因子/策略” | `trading_backtest_factor`（B1 池默认，`--save` 落盘） | 判读指标 → `trading_lab_sync` 记录 → **报告用户等审批** → 全市场回测 → **再审批** → 注册策略 → **三审批** → 模拟组合 | 只凭一次 B1 回测宣称全市场有效；跳过用户审批直接注册策略或建组合 |
| “把已有持仓放进看板” | `trading_create_composition` | 等待每日收盘估值，再查看组合页 | 手工编辑组合 JSON 或传价格/权重 |
| “把策略信号变成模拟盘” | `trading_create_composition_from_strategy` | 下一个交易日开盘成交；当日收盘估值 | 传任意股票、价格或权重绕过归档信号 |

## 只读数据工具

| DSH 工具（CLI） | 何时使用 | 必填输入 | 返回、后续动作 | 前置条件与不适用场景 |
|:---|:---|:---|:---|:---|
| `trading_dates` (`dates`) | 找可用交易日或构造分析窗口 | 无；`dates` 或 `start`+`end` 二选一 | `dates[]`；把返回日期传给后续快照/周期工具 | 数据日历必须已有记录；不要把它当实时交易日历 |
| `trading_latest` (`latest`) | 用户只说“最新/今天”时定位实际有数据的交易日 | 无，可选 `asof` | `date`；作为所有单日查询的统一日期 | 只返回已有数据日，不保证盘中实时 |
| `trading_market` (`market`) | 看大盘指数、市场宽度和成交额 | `date` | 指数与市场宽度；再用 `sectors` 或 `review` 解释 | 该日期必须有市场快照；不用于个股判断 |
| `trading_sectors` (`sectors`) | 看申万一级行业强弱和领涨/领跌 | `date`；可选 `top`/`bottom` | 行业排序；再选行业成分或复盘验证 | 仅行业层，不用于单只股票基本面 |
| `trading_universe` (`universe`) | 对一组代码做单日横截面快照 | `date`、`symbols`；可选 `weights`/`label` | 成分股行情、集合统计与 `na`；可接 `series` | `weights` 只用于分析加权，不会创建真实组合 |
| `trading_stock` (`stock`) | 快速查看某股单日行情 | `date`、`code` | 开高低收、量额、涨跌幅；再决定是否查新闻/估值 | 单日数据不能代替周期走势 |
| `trading_review` (`review`) | 读取当日盘后复盘和风险判断 | `date` | summary、regime、trend、risk、watch points；可接 `review_digest` | 复盘文件需已生成；不用于生成新的复盘 |
| `trading_events` (`events`) | 查当日公告和全局快讯 | `date` | 事件列表；可与个股行情交叉核对 | 不按单股精确筛选，单股请用 `stock_news` |
| `trading_signals` (`signals`) | 查看某日期持久化的策略扫描结果 | `date` | 策略状态、`derived.constituents`、说明；可接模拟组合创建 | 没有归档文件时先等每日流水线；不能传它的输出以外的候选给策略建组合工具 |
| `trading_stock_news` (`stock-news`) | 解释单股异动或收集公告/快讯时间线 | `code`；时间范围可选 | 匹配的公告和快讯；再与 `stock` / `series` 对照 | 不保证覆盖所有外部新闻；不用于市场全貌 |
| `trading_financials` (`financials`) | 看 PIT 财报、同比和 EPS | `code`；可选 `reports` | 最近报告期与 notice date；可接 `valuation` | 财报有披露时点；不要用未来报告期做历史判断 |
| `trading_valuation` (`valuation`) | 看 PE_TTM、PB、市值和覆盖度 | `code`；时间范围可选 | 估值序列、统计和 coverage；可接 `series` / 因子研究 | coverage 低时先说明数据陈旧；不用于实时盘口 |
| `trading_series` (`series`) | 比较多日/周/月趋势、K 线、波动和持续性 | `view` JSON；时间范围可选 | `stats` 或 `bars`；再写研究结论 | `view` 仅定义分析集合；不写入组合 |
| `trading_review_digest` (`review-digest`) | 汇总一个窗口内市场复盘演变 | 时间范围可选 | regime/trend/risk 演变；可用于周报/月报 | 依赖逐日复盘文件；不替代单日原始复盘 |
| `trading_stock_profile` (`stock-profile`) | 需要一份个股综合资料包 | `code`；可选日期与 `blocks` | 价格、K 线、新闻、财报、估值、快照；再按证据回答 | 简单单日问题先用 `stock`，避免过度读取 |
| `trading_backtest_factor` (`backtest-factor`) | 检验一个明确的因子假设 | `factor`；可选区间、调仓、股票池等；**假设验证必带 `diagnostics`**（rank-IC/因子相关/行业中性化；`ic_horizons`、`industry_neutral` 可选）；组合 filter `{operator:AND/OR/NOT,conditions:[...]}`；`quantiles` 分位组（耗时≈N×单次，慎用） | 收益、超额、夏普、回撤、样本内外；diagnostics.rank_ic / factor_corr；再决定是否记录生命周期 | 默认只计算；`save=true` 会写入 `lab/runs`（含丰富输出字段），需用户明确希望保存 |
| `trading_lineage` (`lineage`) | 查假设→信号→策略→组合的关联与近期表现，或做一致性校验 | `idea`（单链路）/ `strategy`（横向检索）/ `check`（校验，布尔） | 链路绑定、signal 表现尾巴、composition NAV 尾部、声明缺失 warning | 只读；声明缺失为提示级，不翻转 ok |

## 受控写入工具

这些工具是唯一允许由 Agent 改变交易研究/组合状态的入口。写入前先复述将要创建的对象、日期和来源；成功后只依据返回的 `composition_id` 或生命周期 ID 继续，不假设写入成功。

| DSH 工具（CLI） | 使用场景 | 必填输入 | 返回与后续动作 | 前置条件 | 不要使用于 |
|:---|:---|:---|:---|:---|:---|
| `trading_create_composition` (`portfolio-create`) | 初始化已知的人工真实持仓 | `request` JSON：`id`、`name`、`cost_date`、`positions[{symbol,quantity,name?}]` | `composition_id`、`status`、持仓数、现金；收盘后由流水线估值并显示在看板 | 明确股票和数量；`cost_date` 有收盘价；组合 ID 稳定 | 不能传任意成本价或权重；不能用于策略选股 |
| `trading_create_composition_from_strategy` (`portfolio-create-from-strategy`) | 把已归档策略信号变成一个模拟组合 | `strategy_id`、`signal_date` | `composition_id`、`pending`、`execution_date`、候选数、现金；等 T+1 开盘成交 | `trading_signals` 已返回该策略且有 `derived.constituents` | 不能传 `symbols`、`weights`、价格或自选候选；不能用于当日收盘成交 |
| `trading_lab_sync` (`lab-sync`) | 将已完成的研究证据同步至 Idea→Signal→Experiment→Run→Evaluation→Conclusion | `action_name`、`data`，有些动作还需 ID | 创建/更新的生命周期 ID；再登记策略或继续实验 | 先有真实回测指标和结论 | 不能用来伪造实验结果或直接创建交易持仓 |

### 手工持仓示例

```json
{
  "request": "{\"id\":\"holdings-main\",\"name\":\"当前持仓\",\"cost_date\":\"2026-08-28\",\"positions\":[{\"symbol\":\"sh601398\",\"quantity\":300},{\"symbol\":\"sz002074\",\"quantity\":100},{\"symbol\":\"sz002261\",\"quantity\":100}]}"
}
```

成本由 `cost_date` 的收盘价读取。人工组合的初始本金是这些持仓成本之和；它不使用模拟盘的 100 万初始资金规则。

### 策略信号到模拟盘的完整流程

1. 先调用 `trading_signals`，确认目标日期、`strategy_id` 和 `derived.constituents` 已经归档。
2. 调用 `trading_create_composition_from_strategy`，只传 `strategy_id` 与 `signal_date`。
3. 组合账本建立为 `pending`：信号日收盘决定，`execution_date`（下一个交易日）开盘成交。
4. 每个候选按目标等权分配 1,000,000 元；实际成交按 A 股 100 股整手向下取整，余数保留为现金。
5. 每个交易日收盘，流水线以收盘价记录净值；看板与后续读取都以该组合账本为唯一来源。
6. 同一份待成交订单再次请求会幂等返回；有不同的未成交订单时会明确失败，不能静默覆盖。

## 因子验证到策略上线的完整流水线

**任何因子从验证到上信号、再到模拟组合，都必须走以下四阶段。每阶段结束后向用户报告、等审批，不许跳过。**

```
B1 回测 ──→ 报告&审批 ──→ 全市场回测 ──→ 报告&审批 ──→ 注册策略 ──→ 报告&审批 ──→ 模拟组合
```

### 阶段一：B1 池验证
- `trading_backtest_factor --save`（`--universe b1` 为默认）
- `trading_lab_sync backtest <idea_id>` 记入实验室，`idea_status` 保持 `testing`
- **报告用户，等审批**

### 阶段二：全市场验证
- `trading_backtest_factor --universe all --save --experiment-id <new_id>`
- lab_sync 更新结论（verdict = `validated` / `rejected`）
- **报告全市场结果差异，等审批**

### 阶段三：注册策略→每日信号
- 写入 `lab/strategies/<id>/versions/v001/strategy.json`，更新 `index.json`
- pipeline 下一个交易日自动扫描 → 前端信号页可见
- **报告已上线，等审批是否建组合**

### 阶段四：创建模拟组合
- `trading_create_composition_from_strategy --strategy-id <id> --signal-date <date>`
- 下个交易日开盘成交，收盘后首次估值

### idea_status 规则

| 阶段结束时 | status | verdict |
|:---|---:|:---:|
| B1 通过、等审批 | `testing` | `inconclusive` |
| B1 未通过（明确方向为负） | `rejected` | `rejected` |
| 全市场通过 | `validated` | `validated` |
| 已注册策略 | `validated`（不变） | `validated`（不变） |
| 用户审批拒绝 | 维持现状 | 维持现状 |

## 工具调用后的回答规则

- 查数据：引用工具返回的日期、字段和 coverage/空态，不补造数字。
- 给建议：先区分工具事实、基于事实的推断与未覆盖风险。
- 写入后：说明创建了什么、何时会成交/估值、下一次可以查什么；不要声称已经产生尚未发生的收益。
- 工具失败：保留错误中的日期、代码或前置条件，改用对应的读取工具诊断；不要退回到裸读 JSON。
