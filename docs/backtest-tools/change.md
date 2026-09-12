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
