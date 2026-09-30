# intent.md — 事件/阈值驱动的调仓框架（首用于短期反转）

> Status: confirmed（意图已确认，进入 Design）
> 需求目录：docs/001-event-driven-rebalance/

## 1. Problem（问题）

- 现状：回测层、信号扫描层、组合层**全部只支持日历驱动调仓**（daily/weekly/monthly/every_N_trading_days）。任何"条件满足才动作"的事件驱动逻辑都无法端到端表达与执行。
- 已证实的具体痛点（来自 2026-09 反转验证）：纯日历周频反转①换手失控（年化 45x+）；②全市场抓到"跌停/退市式飞刀"（年化 -38%，剔除微盘后更差 -49%），根源是"跌幅最大"无法区分「错杀」与「崩坏」。
- 结论：需要一套**事件/阈值触发**的进出机制——仅在满足用户自定义事件条件时建仓/平仓，而非每期无脑重排；用事件特征来过滤飞刀、并大幅降低换手。

## 2. Users（用户/角色）

- 研究侧（本 agent + 用户）：在回测里**定义并验证**任意事件驱动策略。
- 信号侧（看板用户）：信号页按事件触发输出信号（而非仅定时扫描）。
- 组合侧：事件触发驱动组合账本自动调仓（受控写入、需审批）。

## 3. Constraints（约束）

- 数据只读红线；trading-tools 为 CLI 插件，改动走 `tools/` + `backtest/`。
- 内存有限：回测须能串行/低瞬时占用。
- 现有可用因子/metric：return、volatility、ma_ratio、high_gap、pos_ratio、volume_ratio、beta、resid_momentum、pe_ttm、fscore、market_cap、roa、asset_growth；**无** intraday 下影线/跌停开板字段（若需要须新增数据）。
- 组合层若是"真实账本自动调仓"属**受控写入**，须遵守既有 portfolio 账本/审批边界（close/remove/near_stop 等），不可绕过。
- **产出字段契合现有呈现形式**：回测沿用现有 run JSON（metrics/guardrails/holdings_history/monthly_returns/turnover/diagnostics/required_fields）；信号沿用信号卡（strategy_id、derived{dsl_rules、constituents、change_pct、performance_curve}）；组合沿用账本/holdings 结构。事件驱动仅做**最小扩展**（如 dsl_rules 内新增事件触发字段），不另立平行格式、不破坏看板消费方。

## 4. Success（成功标准，可量化）

1. 引擎能表达**用户自定义**的事件条件 + 触发式进出（B 档状态机），并产出可复现回测（护栏 as_of/t+1/leak_check 全过）。
2. **换手降本（量化）**：事件驱动版年换手 ≤ 10x（对比日历周频基线 ~45x，降幅 ≥ 75%）。
3. **全市场有效性（量化）**：全市场口径下，事件驱动版月度超额 t 由日历周频的 -1.478 转为 **≥ +2**（超额由负转正且可复现显著）。
4. 信号层按同一事件 DSL 输出触发信号；组合账本按事件触发受控调仓；**三层产出字段与现有呈现 schema 兼容（最小扩展、不破坏现有消费方）**。

## 5. Non-goals（非目标）

- 不做生产环境自动下单。
- 首个验证对象是短期反转；框架本身通用，但第一版不承诺涵盖所有因子类型。
- 不引入外部实时行情源（沿用既有盘后每日数据管道）。

## 6. Change surface & edges（改动面与边界）

- `backtest/dsl.py`：事件条件 DSL 的解析与求值（扩展/复用现有 fatigue/repair 原语）。
- `backtest/engine.py`：触发式状态机（entry→hold→exit），替代纯日历调仓。
- `backtest/factor_signal.py`：回测与每日扫描共享的事件求值。
- `tools/backtest_factor.py` + `tools/cli.py`：CLI 暴露事件 DSL 与触发语义。
- lab 策略注册 schema：`frequency` 之外增加事件触发配置。
- `tools/portfolio.py` + 组合账本：事件触发的受控自动调仓（复用 close/remove/near_stop 边界与审批）。
- 边界情形：无事件触发时的空仓语义、连续触发/重复进入、冷却期、因子数据缺失（NaN/空集）、涨跌停/停牌当日不可成交。

## 7. Validation（验证方式）

- 以 H1（缩量超跌）/ H2（深度超跌阈值）为**示例事件**（而非写死），跑 B1 → 全市场，对比日历频的换手/超额/t。
- 护栏全过 + 状态机路径测试（进入/持有/出场/异常）。
- 信号与组合层做端到端手工验证并保留命令输出记录。

## 8. Assumptions（已判定）

- 真实实现采用 **B 档（触发式状态机）**；backtest 必须率先支持；A 档（阈值当 filter）仅作为中途方向验证的过渡，不计入最终交付。
- 事件信号**可自定义、非写死**：提供事件 DSL 让用户组合条件。
- **选股分工（已确认）**：先"建合格池"（硬过滤剔 ST/退市/微盘/低流动性，可选 fscore）防飞刀 → 在池内用事件**触发择时**进出，而非"全市场事件海选 top10"；仓位设上限 N（触发即买、不强制每期填满）。
- **事件 DSL 三角色**：`Universe` 池约束（always-on）／`Entry` 入场事件／`Exit` 出场事件（含冷却/持有上限）。复用并扩展 `backtest/dsl.py` 现有原语（分位/斜率/阳线数/回撤修复/量比/阈值比较），不另起炉灶。

## 9. Decisions（已拍板，定稿）

- **D1 组合层边界 = B**：事件驱动作用于真实账本自动调仓（受控写入 portfolio 账本、需审批）。此处是模拟盘账本，非真金实银下单（"不做生产环境自动下单"仍成立）。
- **D2 成功验收 = B（量化）**：换手 ≤10x + 全市场月度超额 t ≥ +2，见 §4。
- **产出字段契合现有呈现**：回测/信号/组合三层沿用现有 JSON schema，事件驱动只做最小扩展（见 §3）。