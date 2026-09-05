# Spec — 回测工具迭代 2（iter2）：细粒度取数 + 多条件 filter + 输出丰富化 + 因子诊断 + 策略全局抽象

> **Design 阶段产物 v0.1（评审稿）**。输入：`docs/backtest-tools/iter2-intent.md`（已确认 `006a5d3`/`dd21dc1`）。
> 上游资产：`backtest/` 包（护栏核心，不改逻辑）、`tools/backtest_factor.py`（v1 模板）、`pipeline/collect_signals.py`（每日扫描）、`docs/backtest-tools/spec.md`（v1 已交付）。

## 1. 设计决策（固化 intent §10 + 实现决策）

1. **数据需求声明机制（三步走）**：idea 用 `data_hint` 粗粒度声明 → signal 形式化时 `required_fields` **强制精确声明**（schema 已有该字段，本次转强制）→ strategy 继承 signal 声明并校验（factor/filter 实际引用 ⊆ 声明）。装载器按 **factor ∪ filter ∪ required_fields** 的并集决定装载哪些面板、哪些列——"策略要什么数据，就取什么数据"。
2. **metric → 面板 → 列映射表单点维护**：全部收敛在 `tools/labdata.py`（`PANEL_REQUIREMENTS` 常量表），装载器与校验器（lineage --check）共用同一张表，杜绝第三次"两套实现"。
3. **filter 组合节点复用既有 DSL**：`backtest/dsl.py` 的 `validate`/`evaluate` 已支持 `{operator:AND/OR/NOT, conditions:[...]}`（代码核实过），`--filter` 参数从"单叶"放开为"单叶或组合"，单叶完全向后兼容。
4. **共享解析层（策略全局抽象的核心）**：新建 `backtest/factor_signal.py`，把"factor_signal 解析 → filter 求值 → 横截面排序选股"抽为**唯一实现**；`tools/backtest_factor.py` 与 `pipeline/collect_signals.py` 都调它，消除两侧语义漂移（当前实测：market_cap 过滤在回测侧空集、扫描侧正常）。
5. **时间换空间**：所有 raw 面板 `read_parquet(columns=[...])` 列裁剪；**修复合并重复读取**（`load_factor_panel` + `load_factor_panel_raw` 同一文件一次回测最多读 3 遍 → 统一一次列裁剪读取 + 视图共享）；不引入大体积进程内缓存，耗时记录进输出。
6. **输出丰富化**：payload/run JSON 扩展可选字段（逐期持仓 / 月度收益 / 分位组 / 换手成本 / 诊断 / 耗时 / 警告），**向后兼容**（旧字段语义不动，旧 run 可读）；工具返回保持精简摘要 + `run_path` 提示。
7. **因子诊断**：rank-IC（缺省 horizon 1/5/20，可参数化）、与既有因子横截面 Spearman 相关矩阵、行业中性化两形态参数切换（`industry_rank` 行业内排序 / `industry_neutral` 行业哑变量回归残差）。
8. **lineage 扩展**：`--strategy` 横向检索 + 每条链路附信号 `performance_curve` 尾部与组合 `nav_history` 尾部；`--check` 新增"声明覆盖性"检查项。
9. **看板 UI（纯前端加法）**：实验室/信号/组合三页增加关联标识与近期表现入口，不动既有版面与图表逻辑（AGENTS.md §2.4/2.5/2.7 已核实页面结构）。
10. **工具注册表同步**：`trading_backtest_factor`（参数+描述）、`trading_lab_sync`（data 示例）；其余 19 个工具不受影响。

## 2. 架构与数据流

```
Agent → trading_backtest_factor / tools backtest-factor（CLI）
  → tools/backtest_factor.py（模板编排）
      ├─ backtest/factor_signal.py ←── 共享解析层（新建，唯一实现）
      │     parse(factor_signal) → required data 集合
      │     evaluate_filter(expr, view, sym, universe) → bool
      │     pick(view, factor, top_n, order, pos_filter, filter) → [symbols]
      ├─ tools/labdata.py（装载，按 PANEL_REQUIREMENTS 并集 + columns= 裁剪）
      ├─ backtest.data.MarketData / backtest.dsl（求值，不改护栏）
      └─ backtest.engine.BacktestEngine（护栏执行，不改）
  → 结果 JSON（试算，含丰富输出+warnings+timings）/ lab/runs（save=true）

每日扫描：pipeline/collect_signals.run_stock_factor_scan
  → 同一 backtest/factor_signal.py（pick/evaluate_filter 共享）
  → derived（constituents/dsl_status/performance_curve）
```

## 3. metric → 面板 → 列 映射表（labdata 单点维护）

`PANEL_REQUIREMENTS`（常量，`tools/labdata.py`），lineage --check 与装载器共用：

| metric | 面板文件 | 所需列 | 装载入口（现状） | 修复后 |
|---|---|---|---|---|
| pe_ttm | `pit_financial/factor_panel_all.parquet` | symbol, notice_date, pe_ttm | load_pe_ttm_wide（宽表 pivot+ffill） | 不变（已按符号+区间裁剪） |
| fscore | `pit_financial/fscore_panel_all.parquet` | symbol, notice_date, fscore | load_fscore_wide（宽表 pivot+ffill） | 不变 |
| market_cap | 同上 factor_panel | symbol, notice_date, market_cap_yi | load_factor_panel_raw（**只看 factor 名**） | **按并集** + columns 裁剪 |
| pb | 同上 factor_panel | symbol, notice_date, pb | （经 financials 面板） | 按并集 |
| roa | `pit_financial/fscore_panel_all.parquet` | symbol, notice_date, roa | load_fscore_raw（**只看 factor 名**） | **按并集** + columns 裁剪 |
| asset_growth | `pit_financial/raw_balance_sheets/*.csv` | TOTAL_ASSETS/TOTAL_ASSETS_YOY | load_balance_raw（**只看 factor 名**） | **按并集** |
| closes/opens/volumes | `stock/daily/{sym}/hfq.parquet` | — | load_universe | 不变 |
| market_closes | `market/index_daily.parquet` | — | load_market_closes（基准） | 不变 |

**合并重复读取**：`load_factor_panel`（financials 视图，全列 484 万行）与 `load_factor_panel_raw`（市值视图）目前独立各读一遍同一 parquet；修复为一次列裁剪读取 + 视图层共享（MarketData 已接受同源 DataFrame，仅需在 `tools/backtest_factor.py` 装载处合并）。

## 4. 数据需求声明契约（字段级）

| 对象 | 字段 | 规则 |
|---|---|---|
| idea | `data_hint`（新，可选） | 粗粒度数据域标签，如 `["行情","估值","规模","财务"]` 或 metric 名；不参与装载，仅供初判 |
| signal | `required_fields`（已有，**转强制**） | formalized 后必须非空；值域 = metric 名（close/volume/pe_ttm/pb/market_cap/fscore/roa/gross_margin/leverage/asset_growth，schema 增 enum 建议） |
| strategy | 继承 signal 声明 | strategy.json 顶层 `required_data`（新，可选字段，缺省取 signal.required_fields）；factor/filter 实际引用 ⊆ 声明，`lineage --check` 报 issue |
| backtest_factor 入参 | `required_fields`（新，可选） | 显式传入则以此为准（仍需覆盖 factor/filter 引用）；缺省按 factor ∪ filter 自动推导 |

**装载算法**（tools/backtest_factor.py 装载处，替换现有 3 个 `if metric in factor` 判断）：
1. 递归收集 filter 表达式的全部叶子 metric + factor.metric；
2. 并集（∪ 显式 required_fields）→ 查 `PANEL_REQUIREMENTS` → 需要哪些面板；
3. 每个面板只读一次，`columns=` 只取所需列 + symbol/notice_date；
4. 面板文件整体缺失 → fail-fast 错误（`panel_missing`），不让"没取到数据"伪装成"取到了但没人通过"。

## 5. filter 组合节点（接口与语义）

- **语法**：叶子 `{metric, args?, op, value}`；组合 `{operator: "AND"|"OR"|"NOT", conditions: [叶子|组合]}`（递归嵌套）；空 conditions 拒绝。
- **校验**：复用 `backtest.dsl.validate`（已支持组合，含未知 metric/未来引用窗口拦截）；`--filter` JSON 解析失败 → 退出码非零 + 错误信息。
- **空集语义**（intent 已确认）：
  - 真空集（声明齐全、有数据，但确实无股票通过）→ 正常返回空结果，`warnings` 附醒目条目，不硬报错、不打断扫描；
  - 假空集（声明缺失/面板缺失导致 NaN 淘汰）→ 装载算法第 4 步已 fail-fast，不会走到求值。
- **扫描侧同步**：`run_stock_factor_scan` 改调共享 `factor_signal.pick`；求值异常从静默 continue 改为跳过 + 计数，计数 >0 时 derived 附 `warning`；全部跳过 → 空集显式 note（现有行为保留）。

## 6. 输出丰富化（payload / run JSON 扩展，全可选向后兼容）

`schemas/lifecycle/backtest_run.json` 与 payload 新增（均 optional，旧字段语义不动）：

| 字段 | 结构 |
|---|---|
| `holdings_history` | `[{date, symbols:[{symbol, weight}], turnover, cost}]`（每次调仓） |
| `monthly_returns` | `{dates:[], portfolio:[], benchmark:[]}` |
| `quantile_groups` | `{n, groups:[{q, avg_ret, excess, n_stocks}], q10_minus_q1:{value, t}}`（n 缺省 10，可参数化） |
| `turnover` | `{annual_turnover, avg_cost_drag}`（引擎费用模型） |
| `diagnostics` | `{rank_ic:{h1|h5|h20:{mean,std,ir,pos_ratio}}, factor_corr:[[...]], industry_rank:{...}\|industry_neutral:{...}}`（形态参数切换） |
| `timings` | `{load_s, factor_s, backtest_s}` |
| `warnings` | `[string]`（空集、行业 NA 组、IC 样本不足等） |

工具/CLI 返回：保留 v1 摘要字段（metrics/guardrails/latest_holdings）+ `warnings` + `run_path` 提示（save=true 时）。

## 7. lineage 扩展（tools/lineage.py）

- **`--strategy <id>` 横向检索**：该策略的 idea/signal/composition 绑定 + 两侧表现——回测侧最近 run metrics（`lab/runs` 按 strategy 挂链）、扫描侧 `performance_curve` 尾部、组合侧 `nav_history` 尾部。
- **每条链路附近期表现**（数据契约实测：signals derived **无** change_pct 字段，只有 `performance_curve: [{t,v}]`；组合有 `nav_history: [{date,nav}]`）：
  - 信号：`performance_curve` 最近 N 点（缺省 10）；
  - 组合：`nav_history` 最近 N 点 + `status`；
- **`--check` 新增检查项**：
  - `declared_vs_referenced`：strategy factor/filter 引用的 metric ⊆ required_fields/required_data，缺失报 issue；
  - `declared_known`：required_fields 值域在 `PANEL_REQUIREMENTS` 已知集内。

## 8. 看板 UI（trading-dashboard 插件，纯前端加法）

数据全部来自既有只读接口（lab/list.json 已透传 idea.linked_* / strategy 绑定字段；signals/组合数据已有），**不需要新路由**（若实现中发现需要聚合，只加 route.js 只读派生，不加写路径）。

| 页 | 加法（基于 AGENTS.md §2.4/2.5/2.7 现结构） |
|---|---|
| 实验室 | 假设详情页「策略版本」区旁新增「关联组合」标识（strategy.composition_id → 组合名/状态）；点结论详情沿用现有弹窗 |
| 信号 | 策略卡新增绑定徽标（idea_id/signal_id 短标签）+ 「组合」入口（若有 composition_id，点击跳组合页） |
| 组合 | 模拟盘卡新增「所属策略」标签（definition.strategy_id）+ 「信号近期表现」小字（最近 change 与 NAV 尾值） |

不改：既有图表、下钻逻辑、schema 校验降级行为。

## 9. 工具注册表同步清单（`~/.dsh/plugins/trading-tools/lib/index.js`，工作区外）

| 工具 | 变更 |
|---|---|
| `trading_backtest_factor` | `filter` 参数描述改"DSL 布尔筛选 JSON（支持 AND/OR/NOT 组合）"；新增可选参数 `required_fields`（JSON 数组）、`diagnostics`（布尔）、`industry_neutral`（枚举 none/industry_rank/industry_neutral）、`quantiles`（整数）、`ic_horizons`（JSON 数组）；description 补"空集带 warning、详细结果落 run JSON" |
| `trading_lab_sync` | `data` 参数示例补充 `required_fields`（signal 创建）与丰富输出字段名；description 微调 |
| 其余 19 个 | 不动 |

改后验证：`node --input-type=module -e "import(...)"` 模块加载 + 参数表冒烟。

## 10. 必守规则

1. **不改引擎护栏核心逻辑**（as_of 物理隔离/两阶段时间轴/T+1/泄漏自检）——扩展只做加法。
2. **不改既有字段语义**：v1 输出字段、旧 run JSON、旧单叶 filter 全部保持。
3. **配置单一事实来源**：strategy.factor_signal + required_fields 一份配置，回测/扫描/诊断/校验（lineage --check）全部消费同一实现（`backtest/factor_signal.py` + `labdata.PANEL_REQUIREMENTS`）。
4. **data/ 仍只读**：写权限仍限 `lab/runs`/`lab/evaluations`（经 lifecycle/store.py）。
5. **不引入大体积进程内缓存**（用户明确：时间换空间）；`read_parquet columns=` 是主要手段。**例外（用户 2026-09-05 批准）：新增 `scipy` 依赖**，用于 Spearman 秩相关与显著性 p 值（rank-IC / factor_corr），是唯一新增依赖。
6. **空集不硬报错**（不打断 collect_signals），但"假空集"（装载缺失）必须 fail-fast。
7. **扫描/回测两侧一致性**：同一 strategy 配置在两侧产出同一成员（同决策日）。

## 11. 边界与异常

| 场景 | 行为 |
|---|---|
| filter 引用 metric 的面板文件缺失 | fail-fast：`panel_missing` 错误（含缺哪个面板） |
| 声明缺失（required_fields 没写，且未传显式入参） | 缺省按 factor∪filter 自动推导 + warnings 提示"建议补声明"；lineage --check 记 issue |
| 真空集（数据齐全无股票通过） | 正常返回 + `warnings` 醒目条目 |
| 分位组股票不足 n 档 | 按实际组数输出，每组标注 n_stocks |
| 行业映射缺失股票 | 入 `NA` 组并计数，输出不中断 |
| rank-IC 期数不足 | 输出已计算期数 + 提示"样本不足" |
| 性能未达标（列裁剪后仍 > 现状） | 结果附 timings，回报用户再定缓存策略（本轮不做） |
| 扫描侧单股求值异常 | 跳过 + 计数，计数>0 时 warning；全部跳过 → 空集显式 note |
| 旧 run JSON 读取 | 新字段 optional，旧文件不受影响 |

## 12. 验证方式（对应 intent 成功标准 1~8）

1. **回归**：idea_030 正交性五组重跑，第 5 组（factor=pe_ttm + filter=market_cap<50）不再空集；其余四组数值与旧实现一致（±1e-6）。
2. **单测新增**：
   - `tests/test_dsl_composite_filter.py`：AND/OR/NOT/嵌套求值 + 单叶兼容 + 非法组合拒绝；
   - `tests/test_labdata_column_pruning.py`：columns 裁剪与原全量读取同输入同结果（等价性），PANEL_REQUIREMENTS 表结构校验；
   - `tests/test_factor_signal_shared.py`：共享解析层回测/扫描两侧同决策日选股一致；
   - `tests/test_lineage_performance.py`：--strategy 输出含 performance_curve/nav_history 尾部；--check 声明覆盖性 issue 检出；
   - `tests/test_backtest_warnings.py`：真空集 warning、面板缺失 fail-fast。
3. **全量回归**：`unittest discover -s tests` 全绿（现有 145 + 新增）。
4. **工具层**：插件模块加载验证；trading_backtest_factor 带组合 filter 与 required_fields 冒烟一次。
5. **端到端**：`tools lineage --strategy factor-small-cap-pure` 输出完整；看板三页关联标识目检（web 插件重载，走 DSH 重启/热更新路径）。