---
{"id":"entity-trading-dashboard-plugin","type":"entity","title":"交易看板插件（trading-dashboard）","aliases":["看板","dashboard","trading-dashboard","插件接线"],"status":"implemented","freshness":"fresh","verified_at":"2026-09-15","sources":[{"path":"AGENTS.md","sha256":"e996b7523abd4bb9ae6347c752d9340f4ddf5c659d1e52342ca205158ddc16b6"}],"relations":[{"type":"depends_on","target":"topic-tools-data-access"},{"type":"related","target":"topic-repo-architecture"},{"type":"related","target":"concept-docs-requirement-chain"}]}
---

# 交易看板插件（trading-dashboard）

## 构成

嵌入 DeepSeek Harness Web 的 **A 股盘后看板**，入口在 GUI 左侧边栏底部「交易看板」按钮，以覆盖面板渲染（同时只存在一个看板实例，与教师日历/档案等面板互斥）。**只读**：全部数据来自 `/api/trading/*` 只读接口与 `lab/`，不写任何数据。

8 个页签与其数据来源：

| 页签 | 关键内容 | 数据来源 |
|---|---|---|
| 大盘概览 | 5 大指数卡、市场宽度、Agent 盘后复盘（regime/trend/risk 徽标）、申万一级涨跌榜 Top6 | `data/market/`、`data/review/`、`data/sector/` |
| 板块 | 申万一级全列表（涨跌幅/PE/成分数/成交额）+ 板块复盘 + 行业 K 线/成分股 Top5 | `data/sector/` |
| 个股 | 搜索、K 线（日/周/月）、简单分析（MA5/20/60、区间位置）、相关公告新闻 | `data/stock/`、`data/events/` |
| 组合 | 自选组合等权净值聚合、模拟盘净值 vs 基准 + 持仓表（`near_stop` 警示） | `data/portfolio/`、`data/watchlist.json` |
| 信号 | 策略信号卡（DSL 执行状态、配对候选、前向跟踪候选） | `data/signals/` + `lab/` 策略注册表 |
| 新闻 | 公告（自选范围）+ 快讯合并时间线、详情弹窗 | `data/events/` |
| 实验室 | Idea → Signal → Experiment → Conclusion（→ Strategy）生命周期链路 | `lab/` |
| 定时 | 全局定时任务表（计划/最近状态/立即运行/启停） | `data/cron/tasks.json` + 交易日历 |

## 边界

- **只读展示**：异常降级到「数据异常(schema)」「加载中/未生成」空态，绝不带病渲染；旧日期数据自动回退到最近有数据的交易日。
- 跨页下钻（概览→板块、板块→个股、信号→板块/个股、组合/信号→个股）与导航栈保留来源；详情区自动滚动进视口。
- 热更新：client 页面源码变更后页面自动重载并恢复打开状态（需 rebuild 产物，见下）。

## 消费方 / 接线（改动生效规则）

看板是 DSH 插件，链路是**三层**，改错层等于改动不生效：

```
① 开发入口本仓库 plugins/trading-dashboard → 符号链接
        ▼
② 插件单源仓库 /root/.dsh/plugins/trading-dashboard（src/ + client.js 产物）
        ▼  profile /root/.dsh/profiles/web 按协议安装
③ node_modules/@bhn/trading-dashboard（file: 拷贝快照）+ cordis.patch.yml + systemd dsh-web
```

| 改了什么 | 生效方式 |
|---|---|
| `src/client/*.jsx`（页面） | 在 `/root/.dsh/plugins/trading-dashboard/` 跑 `node build.mjs` → client.js 热更新，无需重启 |
| `src/route.js`、`src/host.js`（host 侧） | profile 里是 **file: 拷贝快照**：需 `cp` 到 `node_modules/@bhn/trading-dashboard/src/` + `systemctl restart dsh-web` |
| trading-tools（`lib/index.js`） | profile 是 **link: 符号链接**：重启 `dsh-web` 即生效 |

判断实际加载哪一份：`ls -la /root/.dsh/profiles/web/node_modules/@bhn/` 看是符号链接还是真实目录。

## 相关

- 工具链数据面：[数据访问接口层（tools CLI）](../topics/topic-tools-data-access.md)
- 仓库分层与目录：[仓库架构与运行](../topics/topic-repo-architecture.md)
- 策略侧知识（看板「实验室」「信号」页消费）：[.wiki](../../.wiki/index.md)

## 来源

[AGENTS.md](../../AGENTS.md)（插件功能与接线说明的唯一出处）
