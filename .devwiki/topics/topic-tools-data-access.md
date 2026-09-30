---
{"id":"topic-tools-data-access","type":"topic","title":"数据访问接口层（tools CLI）","aliases":["tools","数据访问","trading_data"],"status":"implemented","freshness":"fresh","verified_at":"2026-09-15","sources":[{"path":"docs/data-access/intent.md","sha256":"50fe764fd115049ea5cd017a0c1ee9cae1ed1cc7108956bef8f68eddd45d82f8"},{"path":"docs/data-access/spec.md","sha256":"279e85b58cbb01b4f6f8b7d906a33b619948b7d3df3e5cde2deced68cc4d77fe"},{"path":"docs/data-access/plan.md","sha256":"685c558b2cf773a58d7fc371cd1d0529bc2b7a555fd27094b9bba5efceaa0131"},{"path":"docs/data-access/data-interfaces.md","sha256":"9269caa58251733960f589e5f0e82a6a3bac1fe7fc6daec0b17cf2490a80c37f"}],"relations":[{"type":"related","target":"topic-tools-backtest"}]}
---

# 数据访问接口层（tools CLI）

## 一句话

仓库统一的**只读数据访问层**：`tools/` CLI（层 1 时间原语 → 层 2 单日快照 → 层 3 周期派生），Agent 与看板共用同一套口径；契约 = 只读红线 + 规范化唯一入口 + 聚合口径单点实现 + 缺失不伪造。

## 是什么（交付记录摘要）

需求（[intent.md](../../docs/data-access/intent.md)）由两个用户故事抽象而来：**周度趋势分析（周报）**与**个股综合分析**——"改参数即新需求"的通用底座。接口形态定稿为 **CLI**（`python -m tools <command>`，`.venv` Python），升级路径是 host.js 薄路由 `execFileSync` 调同一模块（[spec.md](../../docs/data-access/spec.md) §1）；已交付（docs/README 标注 data-access 已交付）。

分层（[data-interfaces.md](../../docs/data-access/data-interfaces.md) §3）：

- **层 1 时间原语**：`dates(n|区间)`（"有数据"= 当日 `index_spot` 落盘）、`latest`
- **层 2 单日快照**：`market` / `sectors` / `universe` / `review` / `events` / `signals` + 个股专题 `stock` / `stock-news` / `financials` / `valuation`（PIT 时点原则：按 `notice_date` 过滤）
- **层 3 周期派生**：`series(view, dates, {mode: stats|bars})`（两段式：归一化→统一统计）、`review-digest`、`stock-profile`（可选便利，纯组装）

## 关键设计决策

1. **View 统一模型**：指数/板块/个股/组合/信号候选统一为一个标的视图；K 线不另立一族，是 `series` 的 `mode:"bars"` 形态。
2. **两段式周期统计**：先归一化（View→值序列）再统一统计——层 3 收敛为一个通用接口，`period` 口径（首尾/高低点/持续性/regime_tally 等）**唯一实现于一处**。
3. **聚合口径**：统一按加权实现，`weights` 缺省=等权（权重 1）；NAV 递推 `NAV_t = NAV_{t-1}(1+r_t)`，NAV_0=1.0。
4. **板块成分不进 universe**：板块整体用官方点位；成分级明细是另一场景。
5. **review 不纳入 View 体系**：Agent 的文字判断是独立数据类（`review_digest` 单独提供 regime/trend/risk 演变）。

## 红线（必守规则）

- **只读**：任何命令不写 `data/` 或 `lab/`；读前 `verify_manifest` 完整性校验，损坏返回 `corrupted` 不输出半截数据。
- **规范化唯一入口**：`tools/normalize.py`（裸代码→前缀、名称→代码、`801xxx` 行业校验），禁止各命令自造。
- **缺失不伪造**：缺失日期→`not_found`；缺失字段→`null`；集合部分缺失→`na` 计数不参与平均；退出码 0/1/2，成功 JSON 到 stdout、错误走 stderr。
- **写路径隔离**：将来写 lab 的工具必须走 `lifecycle/store.py` 并单独审批，与读工具分开（spec §5 注记——已被 [backtest-tools](topic-tools-backtest.md) 与 lab-sync 落地）。

## 相关

- [Agent 工作流（策略 Wiki）](../../.wiki/topics/topic-agent-workflows.md)（本页工具是策略 Wiki 工作流 A「验证 idea」的取数层）
- [回测工具与实验室写路径](topic-tools-backtest.md)（同仓库工具面）

## 来源

[docs/data-access/intent.md](../../docs/data-access/intent.md) · [spec.md](../../docs/data-access/spec.md) · [plan.md](../../docs/data-access/plan.md) · [data-interfaces.md](../../docs/data-access/data-interfaces.md)
