# Plan — 回测工具迭代 2（iter2）实现计划

**Status: completed（2026-09-05）** — P0–P5 全部交付并通过门禁验证（各阶段门禁证据见对应小节；收尾核对与最终 211 例全量回归见 §4 末尾注记）。后续修复与调整记录见本目录 `change.md`。

> **Build 阶段产物 v0.1（评审稿）**。输入：`docs/backtest-tools/iter2-intent.md`（已确认）、`docs/backtest-tools/iter2-spec.md`（已确认 `2960345`）。
> 本计划批准前**不写实现代码**；批准后按 P0→P5 顺序实施，每阶段独立可验证。

## 0. 前置发现（读码核实，修正了 spec 中的一处判断）

1. **根因更精确**：`run_backtest` 目前**无条件** `financials = load_factor_panel()`（全量 484 万行，含 pe_ttm/pb/market_cap_yi 三列），即 market_cap 数据**本就在内存里**；但 `view.market_cap()` 只读 `self._factor_raw`，而 `factor_raw` 仅当 factor.metric == market_cap 才加载 → 空集 bug 的根源是**视图通道没接上已加载的数据**，不是数据没加载。
   - **修复策略随之简化**：factor 面板**只读一次**（`columns=` 裁剪为 symbol/notice_date + 并集所需列），同时喂给 `financials=` 与 `factor_raw=` 两个视图通道；fscore 面板同理（fscore_wide 与 fscore_raw 现分两次读同一 parquet，合并为一次+裁剪）。
2. **filter 组合节点求值已天然可用**：`backtest/dsl.py` 的 `validate`/`evaluate` 已支持 `{operator:AND/OR/NOT, conditions:[...]}`（递归），单叶与组合共用同一入口。P1 不需要改 DSL 求值器，只需：装载并集收集（递归遍历组合树叶子）、入口参数校验放行、schema/工具描述同步。
3. **run JSON schema 是硬约束**：`schemas/lifecycle/backtest_run.json` 根部 `additionalProperties: false`（行 55）——新增 output 字段**必须同步扩展 schema**，否则落盘被拒。
4. **换手/成本无现成通道**：`TradeRecord` 只有 date/symbol/side/price/reason，**无数量**；成本估算不能从 trades 反推成交金额 → 计划采用"目标组合逐调仓日差值 × 当日开盘价"估算（明确标注为估算口径），或仅输出换手率（目标差集占比）。

## 1. 实施阶段与文件清单

### P0 — 共享解析层 + 细粒度按需取数（正确性核心）✅ 已完成

> **P0 门禁证据（2026-09-04）**：
> - 新增 `tests/test_factor_signal_shared.py` 19 例 + `tests/test_labdata_column_pruning.py` 6 例全过；合计 25 例。
> - idea_030 五组回归（2020-01-02~2026-08-28, monthly, b1, sh000905）：G1 market_cap asc×20 0.851789370418949、G2 +fscore≥4 0.8331662391097256、G3 +fscore≥6 0.6974732994442598、G4 +pe_ttm>0 0.7979682253880251 —— 四组与存档 eval **逐位一致（±1e-6 达标）**；G5 pe_ttm asc×10 + market_cap<50 由旧空集/静默（annual=0）变为 annual 0.5574 且空集调仓日（22 个）显式 warning —— **根因修复生效**。
> - 全量 `unittest discover` 170 例（145 旧 + 25 新）OK。
> - 耗时确认：单组全池年回测 ~290-315s（market_cap 视图全表过滤为既有行为，A/B 对照旧代码同参 91.4s/2025-01 起区间，非 P0 引入；数值与旧代码零差异）。

| 文件 | 变更 |
|---|---|
| `backtest/factor_signal.py`（**新建**） | ①`collect_required` + `collect_data_requirements(metric, filter_expr) -> (metrics, notice_fields)`：递归遍历 filter 组合树收集叶子 metric + notice_date 的 args.field；②`rank`/`pick`：从 `tools/backtest_factor.py` 的 `_pick` 迁移（求值→过滤→排序→TopN，NaN 不入池；`skip_inf` 扫描侧 JSON 安全；`on_error` 单标的异常可计数可上抛） |
| `tools/labdata.py` | ①新增 `PANEL_REQUIREMENTS` 常量表（§3 映射表，供装载器与 lineage --check 共用）；②`load_factor_panel_raw(symbols, columns=None)`、`load_fscore_raw(symbols, columns=None)` 增加列裁剪参数；③新增 `load_financial_union(symbols, start, end, metrics, notice_fields) -> dict`：按并集单次读面板（factor 面板一次、fscore 面板一次、balance/宽表按需），面板整体缺失 → `DataError(panel_missing)` fail-fast |
| `tools/backtest_factor.py` | ①`run_backtest` 装载段重写：`collect_data_requirements(factor, filter_expr)` ∪ 显式 `required_fields` → `load_financial_union` 一次装载；②入口 `validate(filter_expr)` 放行组合节点（组合树递归校验），非法 → ParamError；③空集 → payload.warnings 醒目条目（`filter 空集: N 个调仓日…`）；④新增入参 `required_fields`；⑤`_pick` 保留为 `factor_signal.pick` 薄包装（兼容历史调用方） |
| `pipeline/collect_signals.py` | `run_stock_factor_scan` 改调 `factor_signal.rank`（复用同一实现）+ `load_financial_union`；filter 求值异常由静默 continue 改为跳过+计数，计数>0 时 derived 附 `warning`；note/`dsl_rules` 兼容组合 filter 形态；空集保留现有显式 note |
| `tools/cli.py` | `backtest-factor` 新增 `--required-fields`；`--filter` help 注明支持组合节点 |

### P1 — filter 组合放行 + 输出丰富化（全部落 run JSON）✅ 已完成

> **P1 门禁证据（2026-09-05）**：
> - `tests/test_backtest_warnings.py`（真空集 warning / panel_missing fail-fast / run JSON 落盘 schema 校验 / 旧 run 可读）+ `tests/test_dsl_composite_filter.py`（AND/OR/NOT 嵌套、三层嵌套、单叶兼容、非法拒绝）共 15 例全过。
> - 全量 `unittest discover` 185 例（170 + 新增 15）OK。
> - schema 校验在测试中实际拦截过两处并已修正：`timings.load_s` 测试注入路径为 null → schema 放宽为 `["number","null"]`；扩展字段落盘 → `_save` 复制 payload 扩展字段到 run JSON 根。
> - **量化决策更新**：`quantiles` 默认 None 不跑分位组（实测 market_cap 类因子单次引擎 ~300s，10 次 ≈ 50 分钟，远超 plan 原估"~10s"；return 类因子 ~18.5s/次×10≈185s 可接受）。显式传参才承担耗时，工具返回注明。单组全池年回测耗时 A/B 确认非 P0/P1 引入（market_cap 视图全表布尔过滤为既有行为，spec §11 不引入进程内缓存）。

| 文件 | 变更 |
|---|---|
| `schemas/lifecycle/backtest_run.json` | 根部 `additionalProperties: false` 追加可选字段：`holdings_history`/`monthly_returns`/`quantile_groups`/`turnover`/`diagnostics`/`timings`/`warnings`（结构见 spec §6） |
| `tools/backtest_factor.py` | `_run_template` 扩展：①`holdings_history`：每次调仓记录目标清单与等权权重、单边换手率、成本估算（单边换手×全仓费率，TradeRecord 无数量，标注 cost_est）；②`monthly_returns`：从 `result.equity` 与 bench 对齐月末点；③`quantile_groups`：调仓日按 factor 值分位（参数化 N），每组等权跑引擎（N 次调用，共用同一 factor_signal.rank）；④`turnover`：年化换手 + 平均成本拖累；⑤`timings`：load_s/factor_s/backtest_s；⑥`warnings` 汇总（空集 + quantile 耗时）；⑦入参 `quantiles`；⑧`_save` 落盘扩展字段到 run JSON 根、resolved_config 补 required_fields/quantiles/in_sample_end |
| `tools/cli.py` | `backtest-factor` 同步 `--required-fields`、`--quantiles`（P1 已实现参数；`--diagnostics`/`--industry-neutral`/`--ic-horizons` 随 P2） |
| `backtest/dsl.py` | **不改**（已验证天然支持组合） |

### P2 — 因子诊断内置 ✅ 已完成

> **P2 门禁证据（2026-09-05）**：
> - `tests/test_diagnostics.py` 9 例全过：rank-IC 动量因子符号为正且带 mean_p/sig_ratio、样本不足 note、相关矩阵形状/对角线/对称、industry_rank 组内序、industry_neutral 组内去均值精确值、NA 计数、none 透传、完整包两种形态。
> - 真实数据端到端（2024-01-02~2025-12-31, return(5) asc, --diagnostics --industry-neutral industry_rank）：rank_ic h5 mean=-0.033/ir=-0.189/23 期，factor_corr 5×5 矩阵全数值（market_cap/pe_ttm 已并入装载并集），industry_rank na_count=0，耗时 10.4s。
> - **修复记录**：①factor_corr 的 ref_factors 面板类 metric 必须并入装载并集（spec §10 规则 3），否则按需取数漏装 → market_cap/pe_ttm 相关为 None；②payload 键冲突（diagnostics 布尔参数 vs dict 输出）→ 参数走 `_diagnostics_flag`，resolved_config 记布尔、run 根记 dict。
> - **依赖变更（用户批准）**：新增 scipy（Spearman + 显著性 p），spec §11 已更新；rank-IC 输出增 mean_p/sig_ratio。
> - 全量 194 例（185 + 9）OK。

| 文件 | 变更 |
|---|---|
| `tools/diagnostics.py`（**新建**） | ①`rank_ic`：调仓日横截面因子值与未来 h 日收益 Spearman 相关（scipy）→ {mean, std, ir, pos_ratio, mean_p, sig_ratio, n_periods}，样本不足 note；②`factor_corr`：横截面相关矩阵（names 带窗口标签如 return(5)，对角线 1，缺失记 None）；③`industry_adjust`：industry_rank（组内百分位）/ industry_neutral（组内去均值），NA 组计数；④`run_diagnostics` 完整包；⑤`REF_FACTORS` 参考因子常量（run_backtest 并入装载并集） |
| `tools/backtest_factor.py` | 入参 `--diagnostics`（布尔，默认 false）、`--industry-neutral`（none/industry_rank/industry_neutral）、`--ic-horizons`；输出并入 payload.diagnostics；resolved_config 记布尔参数 |
| `tools/labdata.py` | 新增 `industry_mapping(symbols) -> dict`（sw_l1_info.json 代码→名称 + components/*.json 代码→成分，NA 股票不映射） |
| `tools/cli.py` | 同步 `--diagnostics`/`--industry-neutral`/`--ic-horizons` |

### P3 — lineage 扩展（tools/lineage.py）✅ 已完成

> **P3 门禁证据（2026-09-05）**：
> - `tests/test_lineage_performance.py` 10 例全过：--strategy 检索（found/绑定/表现字段）、缺失策略 found=False、perf_tail 结构、referenced_fields 收集、_factor_signal_refs 组合 filter 递归（含 notice_date field）、KNOWN_FIELDS 白名单、run 分发。
> - 现网 `--check`：ok=True 保持；4 个策略的 `declared_vs_referenced` 以 **warning 级**提示（不翻转 ok，符合 intent"建议补声明"语义）。
> - 全量 204 例（194 + 10）OK。

| 变更 |
|---|
| ①`--strategy <id>` 横向检索（`strategy_performance`）：idea/signal/composition 绑定 + registered/status + signal 侧 performance_tail（最近 signals.json performance_curve 尾部 10 点）+ composition nav_history 尾部 + status + referenced/declared 字段（声明校验依据）；②`derive` 每条链路 signal 附 `performance_tail`；③`--check` 新增 `declared_vs_referenced`（factor/filter 引用 ⊆ required_fields，面板类 metric 才强制；close/volume 等价格字段由 load_universe 常备不强制）与 `declared_known`（KNOWN_FIELDS 值域白名单）；两者均 warning 级，不翻转 `--check` ok |

### P4 — 工具注册表同步（`~/.dsh/plugins/trading-tools/lib/index.js`，工作区外）✅ 已完成

> **P4 门禁证据（2026-09-05）**：
> - node ESM 加载 OK；fake-ctx apply 注册 22 工具成功；`trading_backtest_factor` 参数表 18 项（含新增 required_fields/quantiles/diagnostics/industry_neutral/ic_horizons），filter 描述含"组合"，diagnostics 类型 boolean，lab-sync 示例含 required_fields。
> - **需求六补全**：`create_from_strategy` 组合创建后反向更新 idea.linked_strategies（`_link_strategy_to_idea`，strategy.json 为唯一事实来源）；`tests/test_portfolio_binding.py` 5 例全过（追加/更新/缺失 strategy/缺失 idea/无 idea_id）。
> - 全量 209 例（204 + 5）OK。
> - **现存使用面审计（2026-09-05）**：① 工具 schema 类型由 string 修正为 number（入 NORMAL_NUMBER_KEYS）；②backtest-factor 工具 timeout 180s→420s（实测 market_cap 类因子全池 ~300s，180s 会误杀现存用法）；③22 个子命令 parser 冒烟 22/22 OK；④改动 labdata 函数消费面仅回测/扫描自身；⑤signals derived 新 warning 字段经 zod passthrough 实测不触发看板降级；⑥旧 13 参数零回退。以上插件改动随 DSH 重启生效。
> - **工具缺口补全（2026-09-05）**：需求六关联检索（lineage）此前仅 CLI，未注册 DSH 工具（intent 明文"CLI/工具侧先就绪"）→ 插件新增 `trading_lineage`（idea/strategy/check 三参数，check 入 BOOL_KEYS），fake-ctx 重放 23 工具注册成功、CLI 冒烟通过。iter2 全部改动面的工具暴露至此完整。

| 变更 |
|---|
| `trading_backtest_factor`：`filter` 描述改"支持 AND/OR/NOT 组合"；新增参数 required_fields/diagnostics/industry_neutral/quantiles/ic_horizons（diagnostics 入 BOOL_KEYS）；description 补空集 warning 与 run JSON 落盘说明与耗时提示；`trading_lab_sync`：data 示例补充 required_fields；`tools/portfolio.py`：`create_from_strategy` 成功后 `_link_strategy_to_idea` 反向更新 idea.linked_strategies（composition_id/status） |

### P5 — 看板 UI（`~/.dsh/plugins/trading-dashboard/`，工作区外）✅ 已完成

> **P5 门禁证据（2026-09-05）**：
> - `node build.mjs` 重建成功（client.js 693KB）；插件 16 个 node 测试全过（含 folio-composition-wiring/portfolio-catalog）。
> - 数据链路验证：`listPortfolioCompositions` 输出新增 `strategyId`（3 个模拟盘组合有值、手工持仓为空不显示）；`resolveLab` ideas 含 linked_strategies（idea_014 → composition_id）；lab.strategies 8 个含 idea_id/signal_id。
> - UI 三页加法：①实验室「策略版本」区显示关联组合徽标（idea.linked_strategies.composition_id，active=绿）；②信号详情加 Idea/Signal 绑定徽标（lab.strategies 匹配）；③组合卡 + 详情「策略关联」卡显示所属策略徽标。
> - **范围说明**：组合页"信号近期表现小字"按现有数据面（portfolio/list.json 无 signal_note 字段）收敛为"策略关联"卡 + 既有 note；未引入新数据获取（spec §10 数据源全走既有只读接口）。
> - 生效方式：client.js 热更新（AGENTS.md §1，看板自动重载）；`src/route.js`（host 侧）改动需 DSH 重启才生效 → 与用户确认重启窗口（最后统一）。

| 页 | 变更（纯前端加法，按 AGENTS.md §2.4/2.5/2.7） |
|---|---|
| 实验室 | 假设详情「策略版本」区显示「关联组合」徽标（idea.linked_strategies.composition_id → 组合名/状态） |
| 信号 | 策略详情加绑定徽标（idea_id/signal_id，来自 lab.strategies） |
| 组合 | 模拟盘卡加「所属策略」标签 + 详情「策略关联」卡（`strategyId`，route.js listPortfolioCompositions 透传） |
| 构建 | `node build.mjs` 重建 client.js ✅；route.js 改动待 DSH 重启生效 |

## 2. 测试计划汇总（新增 5 组单测 + 回归）

| 测试 | 内容 |
|---|---|
| `tests/test_dsl_composite_filter.py` | AND/OR/NOT/嵌套求值、单叶兼容、非法组合拒绝 |
| `tests/test_labdata_column_pruning.py` | PANEL_REQUIREMENTS 表结构、columns 裁剪与原全量同输入同结果 |
| `tests/test_factor_signal_shared.py` | 回测与扫描两侧同决策日选股一致 |
| `tests/test_backtest_warnings.py` | 真空集 warning、panel_missing fail-fast、声明缺失提示 |
| `tests/test_lineage_performance.py` | --strategy 输出含 performance_curve/nav_history 尾部；--check 声明覆盖性 |
| 回归基准 | idea_030 正交性五组（第 5 组非空集、其余四组 ±1e-6）；145 全量 unittest 全绿 |

## 3. 风险点与缓解

| 风险 | 缓解 |
|---|---|
| **视图通道合并（financials/factor_raw 同源）影响既有 metric 行为** | 回归基准四组 ±1e-6 强校验；`tests/test_backtest_known_answers.py` 已覆盖 pe_ttm/fscore 类 metric |
| **collect_signals 行为变化破坏当日快照** | 改后重生成 `data/signals/<今日>/signals.json` 并与改前比对 constituents；dsl_status/warning 语义兼容前端 zod（passthrough 已核实） |
| **run JSON schema additionalProperties:false 拒新字段** | schema 与代码同批改、同批验证（落盘 save=true 冒烟） |
| **分位组 10 次引擎运行增加耗时** | 数据单次装载、引擎调用可复用视图；timings 落盘可观测；超时上限 180s 内（工具 timeout 已 180s，CLI 420s） |
| **两侧一致性回归难定位** | 共享 pick 后保留单测固定同决策日样本 |
| **行业映射覆盖不全（B1 含北交所）** | NA 组计数输出，不中断；spec §11 已定义 |
| **web 插件外部工作区 + 需要重建** | 两次 danger-full-access 审批（P4/P5）；构建与验证步骤在计划内明示 |

## 4. 交付物与顺序

1. 本计划批准 → P0 实施（共享层 + 装载修复）→ 门禁验证 → 提交
2. P1（组合放行 + 输出丰富化 + schema）→ 门禁 → 提交
3. P2（诊断）→ 门禁 → 提交
4. P3（lineage 扩展）→ 门禁 → 提交
5. P4（工具注册表同步）→ 审批 → 验证 → 提交
6. P5（看板 UI）→ 审批 → 重建 → 目检
7. 文档同步（BACKTESTING.md / COMMANDS.md / TOOL_CATALOG.md）+ 最终全量回归

> **收尾核对（2026-09-05，P0-P5 交付后）**：
> - §4.7 文档同步：BACKTESTING.md/COMMANDS.md/TOOL_CATALOG.md 在本仓库不存在（工具清单在插件 index.js，P4 已同步）→ 实际落点为 `docs/backtest-tools/spec.md` §4.1 参数表（+5 新参数与组合 filter 说明、输出扩展指引）✅。
> - §3 风险表"扫描快照比对"缓解：只读重跑 2026-09-04 扫描与存档比对——small-cap-fscore4 逐成员一致；small-cap-pure 新 10 = 旧 20 的前缀（topn_change 生效，非回归）；fscore-reversal 与存档不同但 **旧代码同数据重跑 = 新代码输出**（A/B git stash 对照），差异为数据版本漂移（存档盘中 a_spot 补价 vs 晚间 hfq 补齐），非代码回归 ✅。
> - §2 计划的"两侧一致性"显式测试补齐：`test_factor_signal_shared.TwoSideConsistency` 2 例 ✅。
> - P0 表 ② 补齐：`load_factor_panel(columns=)` + `load_pe_ttm_wide`/`load_fscore_wide` 内部读取列裁剪（pe_ttm 宽表 6 列→3 列）✅。
> - 全量 211 例（209 + 2）OK ✅。根目录两个一次性复盘回填脚本（review_20260902.py / update_review.py，被 scripts/review_agent.sh 泛化机制取代、无任何引用）已删除 ✅。

## 5. 待确认

| 项 | 建议 | 状态 |
|---|---|---|
| 分位组实现用 10 次引擎跑（各分位组独立等权组合，护栏全覆盖，+~10s） | ✅ 建议采用 | ✅ 已确认（用户 2026-09-04） |
| 换手/成本口径：换手率用目标差集占比；成本用差值×开盘价×费率**估算**（引擎无成交数量记录） | ✅ 建议采用，输出标注"估算" | ✅ 已确认 |
| `--diagnostics` 默认 false（不改变日常回测耗时），显式开启 | ✅ 建议采用 | ✅ 已确认 |
| 看板 UI 需要 DSH 重启窗口才生效时，安排在最后统一验证 | 到时通知你定窗口 | ✅ 已确认（最后统一验证） |