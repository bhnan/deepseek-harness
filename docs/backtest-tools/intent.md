# Intent — 回测工具化（T1 因子模板 + DSL 扩展 + 正式落盘）

> **Plan 阶段产物（评审稿 v0.1）**。上游依据：`docs/backtest-tools/t1-factor-gap.md`（缺口分析，已确认）、`docs/data-access/spec.md` §5"未来扩展"注记（本次正式启用 lab 写路径）。
> 本需求与 `docs/data-access/intent.md`（数据访问接口，已交付）同源：把 backtest/ 模块能力工具化，让 Agent 能执行"验证一个 idea"的完整任务。

## 1. 背景与问题

- **资产**：`backtest/` 包核心质量很好——as_of 数据访问器（物理防未来函数）、Signal DSL 解释器、回测引擎（两阶段时间轴/T+1/涨跌停/停牌/泄漏自检护栏）、已知答案测试。
- **问题**（t1-factor-gap 实测）：
  1. **数据装载散落**：MarketData 的数据类型硬编码（closes/opens/financials/sector_*），每个回测脚本自己拼 DataFrame（499 只股票逐个读 parquet）；
  2. **DSL 因子原语不足**：T1 需要的波动率/52周高点/一致性/量比/beta/残差动量无法表达；
  3. **研究编排缺失**：参数矩阵、基准对比、样本内外分段、月度超额 t 检验——全在框架外，66 个回测研究大多独立脚本（idea_003 的验证完全绕过了框架）；
  4. **Agent 不可用**：以上能力没有工具化，Agent 无法执行"验证一个 idea"的任务。
- **要解决的问题**：把 T1（个股横截面因子）回测做成 Agent 可调用的工具——因子可定义、数据自动装载、统计口径统一、结果可正式落盘 lab。

## 2. 目标用户

- **Agent**（headless / GUI 会话），个人服务器场景（同 `docs/data-access/intent.md`）。
- 人通过对话间接使用（"验证一下 idea_005"）。

## 3. 核心需求

### 需求一：T1 因子模板回测（backtest_factor）

**用户故事**：用户说"验证一下 idea_005（低波动因子）"——Agent 把因子写成 DSL 表达式，调用回测工具，拿到统计检验结果，判断假设成立与否，必要时落盘结论。

**工具入参**（模板参数）：
- `factor`：因子定义（DSL 表达式，横截面排序依据）
- `universe`：股票池（B1 池，或显式列表）
- `rebalance`：调仓频率（daily / weekly / monthly）
- `top_n` + `order`：持 Top N + 排序方向（desc=动量 / asc=反转）
- `period`：区间（含样本内/外分段）
- `benchmark`：基准（指数代码，缺省中证500 sh000905）
- 过滤与执行参数（正负过滤、费用模型沿用 engine 缺省）

**出参**：年化/超额/夏普/最大回撤（全期+样本内外）、月度超额 t 统计、分组明细、护栏盖章。

### 需求二：DSL 因子原语扩展 + 数据装载

- DSL 新增 metric：`volatility(N)`、`high_gap(N)`、`pos_ratio(N)`、`volume_ratio(N)`、`beta(N)`、`resid_momentum(N)`（公式见 `docs/backtest-tools/t1-factor-gap.md` §1）
- MarketData/AsOfView 装载：个股 **volume**（hfq.parquet 已有）、**市场序列**（beta/残差的回归输入，index_daily.parquet 已有）
- 估值因子（pb/pe/mcap）：数据源用**百度股市通**（已拍板不自算）

### 需求三：估值数据扩采（数据工程，一次性 + 按需补齐）

- 估值（百度 PB/PE/市值）扩采至 **B1 全池 499 只**（现交集仅 187）
- **不做每日增量**（2026-08-27 讨论修正：回测仓库不需要每日追新）——数据只在"回测要覆盖到最近"时按需补一次（`scripts/collect_valuation_pool.py`，断点续传）

### 需求四：正式落盘 lab/runs（本次正式启用写路径）

- 回测运行可**正式写入 `lab/runs`**（不可变对象，含护栏盖章）；接受/拒绝结论在界面可见，效果不好就是拒绝，无需人工把关每一步

### 需求五：全市场数据底座（一次性采集，2026-08-27 新增）

- **动机**：B1 池 499 只是固定名单，回测存在幸存者偏差；财务/估值覆盖与行情池错位。用户确认可接受长时间后台采集
- **范围**：当前上市全市场（~5,400 只，含北交所）× ① 日线 hfq（复用 b1 采集器）② 三大报表（利润表扩采+资产负债表+现金流量表，东财）③ 估值三指标（百度）
- **方式**：三个独立后台任务（新浪/东财/百度三个源并行，互不冲突），各自断点续传+失败清单+限速；**串行 12~24h，并行 ~7h**
- **明确不做**：退市股（先不管）；point-in-time 历史成分（需付费源）
- **每日增量不做**：回测仓库按需补齐，不挂定时任务（2026-08-27 讨论修正）
- 注意：全市场日线建库**不改 `b1_state.json`**（B1 池语义不变），进度记独立状态文件；`labdata` 按路径读数据，天然兼容
- 写路径必须复用 `lifecycle/store.py`（版本化 + 不可变 + fail-fast），**只写 runs/evaluations，不改既有对象**

## 4. 约束

- **data/ 仍只读**：写权限仅限 `lab/runs` / `lab/evaluations`（本需求授权范围）；`lab/` 其他目录（ideas/signals/strategies/conclusions）本需求**不写**
- **引擎护栏不得绕过**：as_of 物理隔离、两阶段时间轴、T+1、泄漏自检——扩展只做加法（新 metric/新装载），不改护栏逻辑
- **口径单点**：统计检验（t 值/样本内外）只在模板实现一处；DSL metric 求值只在 dsl.py 一处
- **估值数据源**：百度股市通（已拍板不自算，出问题再说）
- **覆盖口径**：回测池 = B1 池 499 只（不做全市场）
- **接口形态**：注册进**现有 `trading-tools` 插件**（新增 trading_backtest_factor 等工具），CLI 侧同步提供 `tools/` 命令
- **性能**：全池回测 10 秒级（run_001 实测）；工具超时沿用插件配置（60s）

## 5. 成功标准（可量化验收）

1. **因子覆盖**：DSL 扩展后，T1 第一期 8 类因子（动量/反转/波动率/52周高点/一致性/量比/beta/残差）全部可表达；idea_004/005/008/017/018/019/020/028 可直接模板回测
2. **口径一致**：月度/周度调仓的收益计算与已知答案测试（tests/test_backtest_known_answers.py）一致；模板回测结果与手算 golden 一致
3. **落盘规范**：正式 run 落盘后 `lifecycle/store.py` 校验通过、`check_integrity()` 无报错、重复写被拒（不可变生效）
4. **全量回归**：`run_all_tests.sh` 全绿
5. **端到端**：Agent 通过 trading-tools 工具完成一次完整验证（如 idea_017 时序动量）：调工具 → 拿结果 → 落盘 run → 汇报结论

## 6. 非目标（out of scope）

- **T2 板块轮动模板 / T3 指数择时模板**：保留在 `docs/backtest-tools/t1-factor-gap.md`，后续再说
- **T4 事件 / T5 外部宏观 / T6 文本**：数据可得性未解
- **ROA / 资产增长 / FSCORE**：需资产负债表+现金流量表采集（单独立项）
- **估值自算**：已拍板用百度，不做
- **全市场覆盖**：回测池以 B1 池 499 只为准
- **不改引擎护栏核心逻辑**（as_of/两阶段/T+1/泄漏自检）
- **lab 其他目录的写能力**（ideas/signals/strategies/conclusions 的写入是未来独立需求）

## 7. 变更面

| 对象 | 变更 | 性质 |
|---|---|---|
| `backtest/dsl.py` | 新增 6 个 metric（ALLOWED_METRICS + 求值分支） | 加法 |
| `backtest/data.py` | MarketData/AsOfView 装载 volume + 市场序列访问 | 加法 |
| `tools/`（或新 `labtools/`） | 回测模板 + CLI 命令（tools backtest-factor 等） | 新增 |
| `~/.dsh/plugins/trading-tools/` | 注册新工具 | 加法 |
| 采集脚本 | 估值扩采 B1 全池 + 每日增量任务 | 新增 |
| `lab/runs` `lab/evaluations` | **获得写权限**（经 lifecycle/store.py） | 授权变更 |
| `pipeline/`、看板、既有 scripts | 不动 | — |

## 8. 边界与异常

- 因子历史不足（新上市股票）：该标的 NaN，不入池（对齐现有 DSL 语义）
- 数据缺失：估值/财报未覆盖的标的，对应因子返回 None 并计入 na，不伪造
- 区间无数据/非法参数：退出码与错误 JSON（同既有约定）
- 回测异常（护栏违规）：fail-fast 抛出，不静默跳过
- 落盘冲突：run id 已存在 → 拒绝（不可变），提示新建

## 9. 验证方式

1. **已知答案扩展**：tests/test_backtest_known_answers.py 增补新因子的手工可验算用例（如波动率/52周高点构造序列）
2. **golden 比对**：模板回测 vs 手算（固定窗口小池）
3. **全量回归**：run_all_tests.sh 全绿
4. **端到端抽查**：Agent 用 trading-tools 工具完成 idea_017（时序动量）完整验证链路，落盘 run 并核对

## 10. 待提出者确认

| 项 | 状态 |
|---|---|
| T2/T3 后续再说；正式回测可写 lab/runs；注册进现有 trading-tools | ✅ 已确认（2026-08-27） |
| 估值用百度不自算；覆盖以 B1 池为准 | ✅ 已确认 |
| 调仓频率集合：daily / weekly / monthly | ⏳ 请确认（建议就这三个） |
| 基准缺省：中证500（sh000905），可参数化 | ⏳ 请确认 |
| 第一期范围 = 需求一~四（T1 模板 + DSL 扩展 + 估值扩采 + 落盘） | ⏳ 请确认 |
