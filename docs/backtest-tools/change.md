# Post-completion changes

> 适用范围：iter2 计划（`iter2-plan.md`，Status: completed 2026-09-05）完成后的用户请求修复与功能调整。
> 涉及两个仓库：主仓库 `/root/bhn/trading`（下称 main）与插件单源仓库 `/root/.dsh/plugins`（下称 plugins，dashboard 改动需 `node build.mjs` 重建 + profile 同步 + `systemctl restart dsh-web`）。

## CHG-001 — 信号扫描可拔插化 + 停用门控
- Date / source: 2026-09-04，用户："信号的收集的代码是不是可以抽象一下，做成信号可拔插的……信号那里就可以标记关闭之类的，但是保留，不每天更新"
- Status: completed
- Problem and intended behavior: 原 `collect_signals` 主循环内联按 `signal_type` 分支，新增信号类型要改主循环；且扫描**完全不检查** `scan_config.enabled`——停用策略仍会被扫描排队。期望：信号类型可注册扩展；停用策略保留展示（最后组合快照 + 净值曲线）但不扫描、不排队。
- Approach and scope: `pipeline/collect_signals.py` 新增 `SCAN_HANDLERS` 注册表 + `@register_scan(signal_type)`（`factor_ranking`/`sector_rotation` 已注册）；`list_strategies` 输出 `enabled`；主循环对停用策略走 `_frozen_derived`（`dsl_status: "disabled"`）；`scanned_count` 只计启用策略；`schemas/assets/signals.json` 的 `dsl_status` 枚举增加 `disabled`。
- Baseline reference: iter2-spec 信号扫描节；AGENTS.md §2.5
- Result and verification: main `e78e819`。`collect_signals('2026-09-10')` 重生成快照：注销的 factor-pe-ttm-value 消失（scanned_count 6→4）；`_frozen_derived` 冒烟返回 disabled 结构；客户端 zod passthrough 兼容（无降级）。全量 unittest OK。
- Remaining work: 无

## CHG-002 — 组合生命周期管理（close/remove）+ DSH 工具注册
- Date / source: 2026-09-04/09-11，用户："组合的模拟盘，不用了就可以删掉了……把投资组合的那两个工具也加进来"
- Status: completed
- Problem and intended behavior: 组合账本只有创建，无关闭/删除通道；误用的模拟盘（如 idea_026 勘误后的 factor-pe-ttm-value）无法退场。期望：close=冻结（停估值/调仓、账本保留），remove=归档后删除；并以 DSH 工具暴露。
- Approach and scope: `pipeline/portfolio_book.py` 新增 `close()`/`remove()`（拒绝 pending；remove 归档至 `data/portfolio/backups/`）；`tools/portfolio.py`/`tools/cli.py` 增 `portfolio-close`/`portfolio-remove`；插件 `trading-tools/lib/index.js` 注册 `trading_close_composition`/`trading_remove_composition`。
- Baseline reference: docs/plans/2026-09-01-composition-book-implementation.md；TOOL_CATALOG.md 组合账本节
- Result and verification: main `e78e819`；plugins 工具注册随 iter2 P4 批次入库（`node --input-type=module` 加载 OK，fake-ctx 23 工具注册成功），`systemctl restart dsh-web` 后生效。实操：`portfolio-remove strategy:factor-pe-ttm-value` → 归档 `backups/20260904-181719-removed-*.json`，账本移除 ✅。文档：COMMANDS.md/TOOL_CATALOG.md 已更新。
- Remaining work: 无

## CHG-003 — Idea→Signal→Strategy→Composition 关联链路显式化
- Date / source: 2026-09-04，用户："实验室的 idea 和信号和组合应该有个关联标识的，并且要同时下掉 idea 26 的信号和组合"
- Status: completed
- Problem and intended behavior: 关联仅靠命名约定散落各处，无一致性校验，反向索引（idea.linked_*）与原生键会漂移。期望：关联明确、可校验、新建时自动维护。
- Approach and scope: 原生键为唯一事实来源（`signal.idea_id`、`strategy.idea_id/signal_id`、`composition.definition.strategy_id`，现存组合 definition 补齐 idea_id/signal_id）；`idea.linked_signals/linked_strategies` 为展示用反向索引；`tools/lab_sync.py` `cmd_signal` 创建后自动追加反向索引；`tools/lineage.py`（main `c1ada64`）提供 `tools lineage --idea/--check`：派生全链路 + 校验孤儿/断链/反向索引漂移/注册表漂移。
- Baseline reference: iter2 P3/P4 lineage 与绑定工作（`test_portfolio_binding.py`）
- Result and verification: 首次 `--check` 抓到 17 个 idea 反向索引缺失 + 1 个未注册遗留策略 enabled 标志不一致，全部修复后 `ok: true`；`--idea idea_014` 输出完整链路（signal_026/027 → 两策略 → 各自组合及状态）。全量 unittest OK。
- Remaining work: 看板实验室页的链路可视化（可选，未立项）

## CHG-004 — 组合页"相对基准 --"修复（基准净值入账本）
- Date / source: 2026-09-11，用户截图："这里显示都是相对基准 --，没有显示转了多少个点，亏了多少个点"
- Status: completed
- Problem and intended behavior: 组合卡片"相对基准"恒为 `--`。根因三层：①账本 `nav_history` 从不写 `benchmark_nav`；②管线时序——`portfolio`（估值）排在 `index_daily`（写指数日线）之前，当天基准收盘尚未落盘；③前端 `finiteOrNull(null)` 因 `Number(null)===0` 把基准缺失当 0 → 除零 → `Infinity` → `fmtPct` 渲染 `--`。期望：卡片显示相对基准的百分点数（±x.xx%，红绿着色），无基准数据时诚实回退"无基准"。
- Approach and scope: main：`portfolio_book._marked_state` 每个 NAV 点附 `benchmark_nav`（sh000905，以组合首个净值日为基期 1.0；指数资产缺失则字段省略不伪造）+ `_benchmark_closes` 缓存；`run_daily_pipeline.py` 把 `index_daily` 提前到 `portfolio` 之前；存量组合历史点一次性回填（`index_daily.parquet` + 当日 `index_spot.json` 收盘回退）。plugins：`portfolio-model.js` finiteOrNull 空值守卫 + `app.jsx` excess 非有限守卫。
- Baseline reference: iter2 P5 组合卡改动；schemas/assets/signals.json 不涉及（组合走 portfolio/list.json）
- Result and verification: main `1e60ed9`、plugins `e45e2aa`；`client.js` 重建 + profile 同步 + 重启后 `GET /api/trading/portfolio/list.json` 五组合 `benchmarkNav` 全部有值（如 top10 nav 0.973844 / bench 0.994643 → 相对 -2.09%）；详情页"净值 vs 基准"双曲线随之恢复。相关测试 OK。
- Remaining work: 基准目前固定 sh000905；可配置基准（沪深300 等）未立项，用户提出再做

## CHG-005 — 信号页占位符修复（非扫描日涨跌 + 僵尸 pending）
- Date / source: 2026-09-11，用户截图："信号这里也有一些占位符，是不是缺少了什么东西"
- Status: completed
- Problem and intended behavior: ①非扫描日分支不算当日涨跌（只有调仓日算）→ 月频策略卡片涨跌恒 `--`；②`strategy:factor-fscore-reversal` 卡着 2023-11-21 的僵尸 pending 订单（`settle` 只匹配当天日期，永不成交），"pending 优先"逻辑导致卡片显示从未成交的旧候选 + "尚未持仓"误文案，而组合实际有 10 只持仓。期望：沿用持仓的卡片每天有当日涨跌；僵尸订单清理且留痕。
- Approach and scope: `collect_signals` 抽 `_spot_change_pct_map`/`_rows_change_pct`，非扫描日对持仓（或 pending 候选）算 a_spot 等权平均涨跌，取不到则字段缺席不伪造；`portfolio_book` 新增 `cancel_pending()`（留痕 `cancelled_orders`，持仓/净值不动），用它清理该僵尸订单。
- Baseline reference: iter2 P0（run_stock_factor_scan 共享层）；CHG-001 注册表结构
- Result and verification: main `ea56a9f`。重生成 2026-09-10 快照：FSCORE+反转 显示真实 10 只持仓 + 涨跌 -2.67%；小盘三卡 -1.03/-1.02/-1.38%；Pair Discovery 与 legacy 卡保持诚实空态。全量 211 例 unittest OK。
- Remaining work: 无

## CHG-006 — 策略卡主数值位显示最新净值（消除 "--" 占位）
- Date / source: 2026-09-11，用户截图圈出卡片大数字位的"--"
- Status: completed
- Problem and intended behavior: 信号卡复用股票/策略共用模板 `EntityCard`，大数字槽位是现价（`last_price`）——策略无现价，恒为 `--`。期望：策略卡主数值位显示有意义的量（最新净值）。
- Approach and scope: plugins `adapters.jsx`：`adaptStrategy` 从 `derived.performance_curve` 尾点取净值生成 `primary_text`（"净值 0.986"）；`EntityCard` 优先渲染 `primary_text`，回退现价格式化，两者皆无才 `--`；股票卡不受影响。
- Baseline reference: CHG-005 同页
- Result and verification: plugins `e257ac1`；`node build.mjs` 重建（bundle 含 `primary_text`）+ profile 同步 + 重启；API 验证四张有组合的策略卡净值有值、无组合策略保持 `--`。
- Remaining work: 无

## CHG-007 — 周频调仓机制性修复（过期 pending 自愈 + 扫描节奏保持）
- Date / source: 2026-09-11，用户："你修复一下 按照weekly进行处理，然后确保调仓能够正确执行 调仓的实现是依靠什么呢，定时任务吗"
- Status: completed
- Problem and intended behavior: CHG-005 只做了僵尸订单手工清理（cancel_pending），机制缺陷仍在：①`queue_strategy` 遇任何在途 pending 直接抛错，而 `settle` 只成交 `execution_date==当天` 的订单——任何一次成交失败（如停牌缺开盘价）都会产生新僵尸单，永久阻塞周频/月频调仓（9-07 FSCORE 组合实际发生）；②handler 遇僵尸单既不扫描也不排队，信号页永显"等待 2023-11-21 开盘执行"。期望：策略按 weekly 正常运转、调仓可自愈执行；同步修正 lab 注册表 signal_009 `frequency: monthly→weekly`（与其 statement/部署配置矛盾）。
- Approach and scope: main：①`portfolio_book.queue_strategy` 新增 `_supersede_stale_pending`——新信号 signal_date ≥ 旧单 execution_date 时自动归档旧单（留痕 `cancelled_orders`）并放行新单，未到期在途单冲突仍拒绝；②`collect_signals._scan_factor_ranking` 改节奏保持语义——僵尸单视为不存在，扫描日严格按"每周第一个交易日"判定，非扫描日显示真实持仓；③`lab/signals/signal_009/v001.json` frequency 修正。测试：账本自愈/冲突保留/链路恢复三用例。
- Baseline reference: CHG-005（同问题手工清理的前置）；iter2 P4 组合账本
- Result and verification: main `f833e21`。实盘验证：9-11 管道信号卡从"等待 2023-11-21"变为"非扫描日（weekly）· 沿用 2026-09-11 已执行组合"+真实持仓，周五未插入计划外调仓；`rebalance_due(2026-09-14, weekly)=True`（下周一首次正常周频扫描，周二开盘成交，排队时自动归档僵尸单）。组合相关 14 例 + 全量 218 例 unittest OK。
- Remaining work: 2026-09-14/15 首次自愈调仓待审计 agent 实证（见 CHG-008）

## CHG-008 — 调仓审计 agent 定时任务（17:45 核查 + 受控自愈）
- Date / source: 2026-09-11，用户："能不能设置一个corn定时任务，去让agent调用工具执行调仓呢"
- Status: completed
- Problem and intended behavior: 常规调仓由 16:45 管道确定性执行（CHG-007），但无独立核查——僵尸单/漏成交/扫描失败只能靠人发现。期望：cron→headless agent 每日核查调仓真实执行情况，异常用受控工具修复并出报告；LLM 不进入资金执行路径。
- Approach and scope: 新增 `scripts/rebalance_audit_agent.sh`（复用 review-agent 的 `dsh --profile headless` 模式），注册 `data/cron/tasks.json`（`rebalance-audit-agent`，每交易日 17:45）。核查项：僵尸单→`cancel_pending` 修复；扫描排队失败→重跑 `collect_signals`（仅一次）；漏成交/净值缺失→诊断出报告。结果落 `data/portfolio/audit/<日期>.json`；仅允许两类写操作，不碰持仓/净值/价格。
- Baseline reference: CHG-007；review-agent.sh 模式
- Result and verification: 任务已注册（tasks.json 校验通过）；审计 prompt 含逐组合判定规则（queued_ok/fixed_stale_pending/settle_failed/scan_failed/nav_missing）与硬约束。首跑待下一个交易日 17:45 由 dsh 调度器触发。
- Remaining work: 首跑观察；若 dsh 不热加载任务表需 `systemctl restart dsh-web`

## CHG-009 — 组合基准数据源迟到根治（腾讯源补当日 + 账本自愈回填）
- Date / source: 2026-09-11，用户截图："怎么无基准了"（随后："把这个问题解决了"）
- Status: completed
- Problem and intended behavior: 9-11 五组合卡片"无基准"、净值图基准线尾端断点。根因：16:45 管道 `collect_index_daily` 重写 parquet 时新浪源（`stock_zh_index_daily`）尚无当日 bar（实测重抓仍缺），`mark_to_market` 拿不到当日收盘 → 当日点缺 `benchmark_nav`，且 `mark_to_market` 幂等跳过使缺口永久化。期望：数据源缺当日自动补源；已产生的缺口在数据到位后自愈；存量数据立即修复。
- Approach and scope: main：①`collect_index_daily` 新浪缺当日时用腾讯源（`stock_zh_index_daily_tx`，实测当日即有）补该日行，volume 置 NaN（TX 无 volume 列，不把成交额冒充成交量），`export_index_daily.py` volume NaN→null 防 JSON 断裂；②`portfolio_book.mark_to_market` 新增 `_backfill_benchmark`——历史点缺 `benchmark_nav` 且指数数据到位后自动补齐（只补缺失字段，口径不变）；③存量修复：重取 parquet + 备份后回填五组合 09-11 基准点。
- Baseline reference: CHG-004（benchmark_nav 入账本的前置）
- Result and verification: main `cf38665`。parquet 09-11 行落库（中证500 收 7580.54）；五组合 09-11 benchmark_nav 回填（备份 `backups/20260911-benchmark-backfill/`），API 终验"缺基准点: 无"（如 fscore-reversal nav 0.9596 / bench 0.9533）。测试新增 TX 补源落库用例，全量 218 例 OK。
- Remaining work: 无（自愈机制上线，后续迟到缺口下个交易日自动消除）

## CHG-010 — 账本逐日开/收净值 + 组合页开收净值K线
- Date / source: 2026-09-11，用户："组合的持有k线丢失了。这个k线应该是和组合的收益绑定，而不是股票绑定" → "只需要增加一个对于每个组合的日线（OHLC）记录" → "从存储的中去掉（高低点）" → "需要记录open和close" → "组合k线的绘制就是基于这个数据绘制就可以了"
- Status: completed
- Problem and intended behavior: 组合账本每日只落一个收盘净值点，无 K 线可画；用户明确设计决策：**记录 open/close 两个精确值，不做盘中高低近似**（日线数据不存在盘中极值，宁缺毋假）；K线必须收益绑定（账本净值）而非当前成分现算。
- Approach and scope: main：`_marked_state` 净值点新增 `open`（持仓×今开+现金，精确；调仓日等于开盘瞬间市值；缺今开省略不伪造）与 `close`（=nav 显式承载K线契约）；`portfolio_market.quote` 恢复 open/close 两字段。plugins：ui.jsx 新增 `OpenCloseBars` 开收柱渲染器 + `resampleOpenClose` 周/月聚合（共用 `PriceKline`/`resampleBars` 零改动，独立组件编码"无影线"语义）；组合详情新增开收K线卡；`route.js` normalizeNavPoint 透传 open/close。存量点精确回填：逐日重放持仓×a_spot 今开，重放收盘与已记录 nav 核验一致才写入（0902 信号纠偏改写过的 09-01 点核验不符被拒，宁缺毋假）。
- Baseline reference: CHG-004/CHG-005 同一账本；docs/plans/2026-09-01-composition-book-*.md
- Result and verification: main `f833e21`、plugins `0834ce1`。回填核验：fscore-reversal 9/10、small-cap 三组合 6/6、6/6、5/5、holdings 10/11 可绘开收柱；`route` 11 例 + `smoke` 1 例（mock 补 react-dom/client 与 localStorage 过期桩，main `ff1b214`）。刷新后组合详情出现"组合日K（开/收净值）"卡。
- Remaining work: 09-01 两点无蜡烛（0902 纠偏历史不可精确重放，接受）；新点自 09-14 起逐日自动累积

## CHG-011 — 信号详情改用策略组合真实净值K线（替代当前候选现算聚合）
- Date / source: 2026-09-11，用户截图："信号这里貌似也是填的当前选到股票所对应的 K 线。而不是回测过程中所有交易组合（过程中会调仓）结果的 K 线。是不是同样可以按上面的逻辑去处理呢？记得做好 Git，如果之前的没 Git 处理一下"
- Status: completed
- Problem and intended behavior: 信号详情"配对候选·聚合K线"用**当前选中的股票**现算等权聚合——每次调仓整段历史重算（重构偏差），不代表策略真实历史表现。期望：有模拟组合的策略改画组合账本真实净值；Git 落库（含此前未提交的全部工作）。
- Approach and scope: plugins：抽出共享 `NavOpenCloseCard`（组合详情/信号详情复用）；Signals 拉取 `portfolio/list.json` 按 strategyId 匹配模拟组合，有组合则候选区改开收净值K线（含历史全部调仓），无组合（板块轮动配对）保持聚合K线，前向跟踪候选（固定种子）聚合保留。Git：main 5 个提交（`f833e21`/`cf38665`/`49aff8f`/`9d436dc`/`ff1b214`）+ plugins 2 个（`0834ce1`/`4b2428f`）补齐落库。
- Baseline reference: CHG-010 同一渲染器；CHG-003 关联链路（strategyId 匹配）
- Result and verification: plugins `4b2428f`；`node build.mjs` 重建 + 插件测试 12/12；hotReload（pluginDir 直指源码仓库）生效无需重启。FSCORE 详情出现"策略组合 · 开收净值K线（账本逐日，含历史调仓）"。
- Remaining work: 无

## CHG-012 — 回测净值通用导出 + 信号详情回测卡（基准标注 + 对数坐标）
- Date / source: 2026-09-11，用户："不能显示完整的回测期间的所有 K 线吗？" → "这个功能应该对每个策略都有效，而不是只对一个有效。你把它做成一个通用接口" + "并且标明回测基准是什么？" → "为啥中证500的基线是平的呀？"
- Status: completed
- Problem and intended behavior: 信号详情只有实盘段（08-31 起）净值，缺完整回测期间（2020-01~2026-08）表现；且回测曲线导出最初只硬编码 FSCORE 一个策略。三项期望：①回测全期间可视化；②通用接口（任意 factor_ranking 策略可用）；③标明回测基准。附加缺陷：线性共享 y 轴下策略涨 5.1 倍、基准 1.47 倍，基准波动仅占图高约 20%，视觉成贴底直线（数据本身正常：0.83~1.68、1613 个不同值）。
- Approach and scope: main：`scripts/export_backtest_nav.py` 通用导出——配置从 lab 生命周期推导（策略最新版 factor_signal + signal_id/idea 链路定位验证实验的 dataset/period，零硬编码），CLI 无参导出全部可推导策略、带参指定；资产 `data/backtest/<id>/nav.json` 经通用资产路由放行（无需 host 改动）。plugins：`BacktestNavCard` 回测折线卡（回测净值+基准），基准三处标注（标题/图例/说明行：中证500 sh000905）；`LineChart` 加可选 `logScale`（默认关闭，现有消费者零变化）+ 1/2/5×10^k 净值刻度网格，回测卡启用。设计决策：回测段（引擎仅产出每日收盘净值）画折线、实盘段（账本有开/收）画开收柱，分卡标注不拼接。
- Baseline reference: CHG-011 同页；exp_009/exp_026/027/030 验证实验
- Result and verification: main `e8cf926`+`3010e15`、plugins `53be847`+`4b4b2f3`+`78e29ce`。四策略资产各 1614 点，与验证记录核对：纯小盘 85.2%/t=5.32、fscore4 83.3%/t=5.24、Top10 90.2%/t=4.89（经 idea→linked_signals 链路定位 exp_030 补齐其缺失的 signal_id 关联）、fscore反转 29.1%/t=3.04（数据时点差异，已知）全一致；API 资产可访问；插件测试 12/12；对数坐标下基准 2022 回撤清晰可见。
- Remaining work: 回测段蜡烛化需引擎扩展输出每日开盘净值（可选，未立项）；sector rotation 无横截面回测自动跳过（设计如此）
