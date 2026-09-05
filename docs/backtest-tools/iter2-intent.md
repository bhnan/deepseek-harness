# Intent — 回测工具迭代 2（iter2）：正确性修复 + 多条件 filter + 时间换空间 + 输出丰富化 + 因子诊断 + 策略全局抽象

> **Plan 阶段产物（评审稿 v0.1）**。上游依据：`docs/backtest-tools/intent.md`（v1 已交付）、`docs/backtest-tools/spec.md`、本仓库 2026-09-04 实战暴露的问题清单（idea_026/030 验证过程中踩到的四个真实缺陷 + 关联检索缺失）。
> 本文档是 v1 的迭代 2：不改 v1 已交付功能的行为基线，只做加法与修复。

## 1. 背景与问题

v1 之后，在 idea_030（亏损股困境反转）验证实战中暴露五类问题：

1. **filter 数据装载耦合（正确性 bug，P0）**：`tools/backtest_factor.py` 只在**因子名**匹配时才加载原始财务面板（factor_raw/fscore_raw），而 filter 可以独立引用同数据源。factor=pe_ttm + filter=market_cap<50 时，market_cap 面板未加载 → 求值返回 NaN → `NaN<50` 恒 False → **全员静默淘汰**，返回空仓位、零收益、guardrails=true、状态 success——一个"看起来合法、实际无意义"的结果。实战中第 5 组实验（小盘∩PE）因此拿到空集。
2. **多条件 filter 缺失**：`--filter` 只接受单叶 `{metric,op,value}`；而 DSL 求值器（`backtest/dsl.py` evaluate）与 signal schema **本来就支持** `{operator:AND/OR/NOT, conditions:[]}` 组合节点。idea_029（量缩且价跌）、idea_025（质量且反转）、idea_014 变体（小盘+质量+正盈利）都需要多条件，目前靠"filter 一段 + 排序一段"硬凑，交集类条件（市值<X 且 PE<0）无法表达。
3. **性能：全量重读、列未裁剪**：`load_factor_panel_raw` 用 `pd.read_parquet(p)` 读**全表**（48.8 万行 × 全列），虽注释"含 market_cap_yi/pb/pe_ttm"但未用 `columns=` 裁剪。内存不充裕的部署上不能靠大缓存，**时间换空间**：pyarrow `columns=` 只取所需列 + 按需只加载 filter 真正要的面板（与问题 1 同源）。
4. **输出不足以支撑研究**：工具只返回 latest_holdings 一期持仓；月度收益序列、逐期持仓、换手率/成本、分位组单调性均无法从回测结果中直接获取——正交性/重叠度分析只能人肉单月粗查。
5. **因子诊断缺失**：rank-IC、与既有因子的横截面相关性、行业中性化没有内置，因子比较靠手工分层回测。

另有一项**用户明确提出**的需求（2026-09-04 对话确认）：

6. **策略全局抽象与关联检索**：实验室验证过的 idea → 信号 → 策略 → 组合 各自绑定 `strategy_id`，形成全局可检索的关联（"哪个组合对应哪个策略、该信号最近表现如何"）。当前关联靠原生键分散维护（signal.idea_id / strategy.idea_id,signal_id,composition_id / composition.definition.strategy_id + idea.linked_* + tools lineage），**但 lineage 输出里没有"信号近期表现"**（当日涨跌/净值曲线尾部），无法满足"这个信号最近表现如何"的检索目的；且回测与每日扫描是两段独立实现（`tools/backtest_factor.py` vs `collect_signals.run_stock_factor_scan`），同一份 strategy.factor_signal 配置在两侧语义可能漂移（实战已验证：market_cap 过滤在回测侧静默空集、在扫描侧正常）。

## 2. 目标用户

- Agent（headless / GUI），个人服务器场景（同 v1）。
- 人通过对话间接使用；看板「信号/组合/实验室」页的读者是次级用户（本轮不主动改 UI）。

## 3. 核心需求

### 需求一：filter 装载耦合修复（P0，正确性）

- 装载决策改为 **factor ∪ filter 的 metric 并集**：filter 引用的 metric 与 factor 同权参与"是否需要加载某面板"的判断。
- **数据缺失不得静默**：若 filter 引用的 metric 数据在决策日不可得（面板未加载/无行），按明确策略处理（见 §8 边界，缺省：显式警告 + 该股票不通过，与"值缺失"同语义；不得因"面板没加载"与"值真缺失"混为一谈——用加载状态区分）。
- 修复后第 5 组实验（factor=pe_ttm, filter=market_cap<50）必须能正确产出结果（非空集）。

### 需求二：多条件 filter（AND/OR/NOT 组合）

- `--filter` 放开为完整 DSL 组合节点：`{operator:AND/OR/NOT, conditions:[叶子|组合]}`，叶子仍是 `{metric,args,op,value}`；单叶兼容旧用法。
- 求值复用既有 `backtest/dsl.py evaluate`（已支持组合节点），不新写一套。
- 同步放开**每日扫描侧**（`run_stock_factor_scan` 的 `filt`）：同一份 strategy.factor_signal.filter 在回测与扫描两侧语义一致（这是策略全局抽象的必要条件，见需求六）。
- 扫描侧 filter 求值异常从静默 continue 改为：记录该股被跳过原因计数，整体仍继续（不打断扫描），但若异常率超过阈值或全部被跳过 → derived 里显式 `warning`。

### 需求三：时间换空间（性能，不改行为基线）

- `load_factor_panel_raw` / `load_fscore_raw` / `load_balance_raw`：`pd.read_parquet(..., columns=[...])` 只取 `symbol, notice_date` + 本面板被实际使用的字段（如 factor_panel 可能只用到 market_cap_yi；fscore 面板按 roa/gross_margin 等实际引用裁剪）。
- 列集合由"谁要用"推导：factor ∪ filter 用到哪个 metric 才取对应列；**不做进程内 LRU 大缓存**（用户明确：内存不充裕，时间容忍度高）。基准：全池 10 秒级目标不变，列裁剪后不劣于现状即可。
- 记录并输出各阶段耗时（数据装载/因子计算/回测），供性能回归对比。

### 需求四：输出丰富化（全部落 run JSON 留痕，工具返回保持精简摘要）

落盘 run JSON 新增（schema 扩展，向后兼容）：
- **逐期持仓**：每个调仓日的持仓列表（symbol/权重/进入日）
- **月度收益序列**：组合与基准的月度收益数组（供相关性/IC 复用）
- **分位组收益**：按因子值分 10 组（Q1~Q10）的等权收益与超额、**单调性检查**（Q10-Q1 价差方向与 t 值）
- **换手率与成本估算**：每次调仓的单边换手率、年化换手、按引擎费用模型的成本损耗估计

工具返回（trading_backtest_factor 与 CLI）保持现状摘要 + 一行提示"详细结果见 <run_path>"。

### 需求五：因子诊断内置

- **rank-IC**：每期因子值与下期收益的 Spearman 相关，输出均值/标准差/IR(t)/正期占比/衰减（按 horizon 1/5/20 可选）。
- **横截面相关性**：与既有因子（至少：return(20)/volatility(20)/market_cap/pe_ttm）的相关矩阵（spearman，均值或期末值），供判断"是否新因子"。
- **行业中性化**：两种形态、参数切换：
  - `industry_rank`：行业内分位排序后再合成（等权行业内，或行业内 rank 平均）；
  - `industry_neutral`：因子值对行业哑变量回归取残差再排序。
  - 行业分类：申万一级（`data/sector/sw_l1_info.json` + 成分映射，缺失行业记 NA 组）。

### 需求六：策略全局抽象与关联检索

- **绑定完备**：策略配置 `strategy.json` 作为全局抽象的唯一权威：`idea_id / signal_id / composition_id / factor_signal` 四者齐备；新建组合/信号时自动写入绑定（lab-sync 已自动维护 idea.linked_signals；补全 strategy 侧）。
- **一致性保障**：工具层唯一入口校验——回测与扫描**共用同一份 factor_signal 解析/求值实现**（把 filter/排序语义提取为共享函数，回测模板与 run_stock_factor_scan 都调它），消除两套实现漂移；`tools lineage --check` 增加"factor_signal 两侧可解析且 filter 引用面板可装载"的检查项。
- **检索能力**：`tools lineage` 输出扩展——每条链路附：
  - 信号近期表现：最近 N 个信号日 `change_pct`、`performance_curve` 尾部；
  - 组合近期表现：`nav_history` 尾部、`status`；
  - 检索形态：`lineage --idea <id>`（纵向：该 idea 全链路）、`lineage --strategy <id>`（横向：该策略绑定+两侧表现对比）。

## 4. 约束

- **不改 v1 行为基线**：既有单叶 filter、既有输出字段、既有护栏（as_of/T+1/泄漏自检）全部保持；扩展只做加法。
- **内存优先、时间换空间**：不引入大体积进程内缓存；列裁剪是主要手段（用户明确）。
- **配置单一事实来源**：strategy.factor_signal 一份配置，回测/扫描/诊断全部消费同一个解析实现；任何一侧不能有独立解释。
- **引擎护栏不得绕过**（沿用 v1 约束）。
- **data/ 仍只读**；写权限仍限 `lab/runs`/`lab/evaluations`（经 lifecycle/store.py），本轮不新增写面。
- **`pip` 依赖**：若 pyarrow/parquet 列裁剪需要额外依赖，优先用 pandas 既有 read_parquet columns 参数（应有），不加新依赖。
- **工具描述更新**：`~/.dsh/plugins/trading-tools/` 的 trading_backtest_factor 描述/参数同步（timer、参数、返回说明），只改描述不改执行协议。

## 5. 成功标准（可量化验收）

1. **正确性**（回归）：复跑 idea_030 正交性五组实验（含第 5 组 factor=pe_ttm + filter=market_cap<X），结果与"已知正确"对照一致：第 5 组不再空集，其余四组数值与旧实现完全一致（±1e-6，纯加法无行为漂移）。
2. **多条件**：AND/OR/NOT 组合 filter 单测通过（含嵌套）；同一 strategy 配置在回测与 run_stock_factor_scan 两侧产出成员一致（同一天扫描 vs 回测的期末持仓）。
3. **性能**：market_cap 因子全池回测耗时 ≤ 现状（或更优）；内存峰值下降（列裁剪生效，用 /usr/bin/time -v 对比）。
4. **输出**：run JSON 含逐期持仓/月度序列/分位组/换手成本四类新字段且 schema 校验通过、向后兼容（旧 run 仍可读）；工具返回仍是精简摘要。
5. **诊断**：rank-IC 与已知单调性直觉一致（如 20 日反转 IC 符号）；相关矩阵可输出；行业中性化两种形态都能跑通且不被异常数据打断。
6. **关联检索**：`lineage --idea idea_014` / `--strategy factor-small-cap-pure` 输出含信号近期表现与组合 NAV 尾部；`--check` 在修复前后状态保持 ok。
7. **全量回归**：`run_all_tests.sh`（unittest discover）全绿，含新增单测。

## 6. 非目标（out of scope）

- **看板 UI**：信号/组合/实验室页的展示改造（数据源准备好了，UI 另立需求）。
- **T2 板块轮动 / T3 指数择时模板**（沿用 v1）。
- **真实交易执行、券商接口**。
- **每日增量数据采集**（沿用 v1：按需补齐）。
- **不改引擎护栏核心逻辑**。
- **不改既有 run JSON 的旧字段语义**（只增不改）。
- **调优/超参搜索自动化**（分位组/IC 只做诊断输出，不做自动选参）。

## 7. 变更面

| 对象 | 变更 | 性质 |
|---|---|---|
| `tools/backtest_factor.py` | 装载并集（factor∪filter）；filter 组合节点；输出丰富化；诊断；耗时记录 | 修改+加法 |
| `tools/labdata.py` | raw 面板列裁剪（columns=）+ 列集合推导 | 修改 |
| `backtest/dsl.py` | 组合 filter 校验放开（validate 侧）；NaN 归属区分（加载缺失 vs 值缺失） | 修改 |
| `pipeline/collect_signals.py` | 扫描侧 filter 复用共享解析；求值异常计数+warning；空集显式 note | 修改 |
| 共享解析层（新工具函数，放 `backtest/` 或 `tools/`） | factor_signal 解析/求值单一实现，供回测与扫描共用 | 新增 |
| `schemas/`（backtest run schema) | 新增字段（逐期持仓/月度序列/分位组/换手/诊断） | 加法 |
| `tools/lineage.py` | 输出扩展：信号近期表现 + 组合 NAV + 横向检索 + check 新项 | 修改 |
| `tools/lab_sync.py` | （如需要）strategy 绑定字段自动填充 | 小改 |
| `~/.dsh/plugins/trading-tools/` | trading_backtest_factor 描述/参数说明同步 | 描述级 |
| `.dsh/skills/trading-data-access/` | BACKTESTING.md / COMMANDS.md 同步新参数与新输出 | 文档 |
| 测试 | 新增：组合 filter 单测、列裁剪等价性、两侧一致性、lineage 表现输出 | 新增 |

## 8. 边界与异常

- **filter 引用未装载面板**（修复后）：不区分"加载失败"与"值缺失"升级为显式：加载状态在求值前确认，缺面板 → run 携带 `warning: filter 引用的 X 面板未装载`，工具返回可见；空集结果附带醒目 warning（不断言为策略无效）。
- **多条件 filter 空集**：同上——返回空结果 + warning，不抛错（避免打断 collect_signals 等调用方）。
- **分位组不足 10 档**（股票数 < 10）：按实际组数输出，标注 n。
- **行业中性化缺行业映射**：未匹配行业入 NA 组并计数输出，不中断。
- **rank-IC 期数不足**（样本太短）：输出已计算期数 + 提示。
- **性能目标未达成**：允许列裁剪+串行加载为基线；若仍超目标，回报用户再决定缓存策略（本轮不做缓存）。
- **扫描侧异常股**：单股求值异常跳过并计数（现状行为），但计数>0 时 derived 附 `warning`；全部跳过 → 空集显式 note（已有）。

## 9. 验证方式

1. **单测新增**（tests/）：组合 filter 求值（AND/OR/NOT/嵌套）、列裁剪等价性（裁剪 vs 全量同输入同结果）、空集 warning、rank-IC 自构造小池、行业中性化形态跑通、lineage 表现字段。
2. **真实实验回归**：idea_030 正交性五组（含 trips 第 5 组）新旧对比；idea_014 Top10/Top20 复跑数值一致。
3. **两侧一致性**：同一 strategy.factor_signal 在扫描路径与回测路径的期末持仓对比（同一决策日）。
4. **全量回归**：unittest discover 全绿 + py_compile。
5. **端到端抽查**：`tools lineage --strategy factor-small-cap-pure` 输出含信号表现与 NAV；`trading_backtest_factor` 工具调用一次带多条件 filter 的官方用例。

## 10. 待提出者确认

| 项 | 状态 |
|---|---|
| 迭代范围 = 需求一~六（全集一次做完） | ✅ 已确认（用户 2026-09-04：全集） |
| 输出丰富化全部落 run JSON，工具返回保持精简摘要 | ✅ 已确认 |
| 行业中性化两种形态都做（行业内 rank + 回归剥离），参数切换 | ✅ 已确认 |
| 验收 = 单测 + 真实实验回归对比（idea_030 五组作基准） | ✅ 已确认 |
| 空集/缺面板处理：显式 warning + 返回空结果（不硬报错） | ⏳ 待确认（推荐；理由：不打断每日扫描） |
| 需求六形态：lineage 扩展 + strategy.factor_signal 单一实现（不动 UI） | ⏳ 待确认 |
| 分位组默认 10 档（Q1~Q10）；rank-IC horizon 1/5/20 可选 | ⏳ 待确认 |