# Agent Note: 移动工作台采用纯微信 Taro 应用与独立 BFF

Status: proposed

[English](2026-09-17-mobile-workbench-miniprogram-bff.md) | 中文

## Problem

Owner 需要在手机上访问 DSH 会话与三个看板(交易、教学日历、学生成长档案)。已接受的需求(`docs/001-mobile-workbench/`)新增一个专用微信小程序,同时保持现有 PC 与手机浏览器入口完全不动,并且第一版禁止交付新 H5 应用。已部署的 DSH web 面是 `POST /api/<namespace>/<method>` 的一元 RPC、cookie 会话认证、没有 token API;三个看板数据源是本仓库之外、独立部署的服务端应用。实施需要为两个新部件——小程序前端和认证访问服务——选定归属,同时不能改动已部署的 DSH 进程,因为交付计划要求现有 DSH 入口保持原样并可独立回滚。

## Proposal

在 `apps/` 下新增两个产品装配,对齐 `apps/web` 的应用级构建先例:

- `apps/mobile-workbench`(`@deepseek-ai/dsh-mobile-workbench`):Taro 4 + React 18 + TypeScript,只构建微信目标。状态机是纯函数模块,承载 spec 不变量——`selectedSessionId`/`selectedDashboardId` 相互独立、草稿按会话隔离、流式 chunk 按 会话+消息 路由,切换会话不丢进行中的回复。首个切片运行在合成数据上。
- `apps/mobile-gateway`(`@deepseek-ai/dsh-mobile-gateway`):零框架的 node:http BFF,持有微信 owner 绑定(唯一配置的 openid)、服务端的 DSH cookie 会话(登录表单交换、cookie 重放、401 时恰好一次重登录重试),以及白名单 RPC 代理(`session/list`、`session/create`、`session/prompt`、`session/cancel`、`session/page`):转发前把每个会话 id 与 owner 可见的 `session/list` 核对,`session/create` 一律拒绝 `cwd`。

小程序使用网关铸造的 bearer token 认证;DSH cookie 永远不到手机。网关通过认证 WebSocket 中继 `session/follow`、`session/control` 和 `workspace/follow`，保留 DSH 流标识并检查根会话归属。它在上游拒绝 cookie 后刷新一次，并关闭认证过期、认证撤销、无响应或过载的连接。客户端重连后重新订阅；模型提示词不会重放。未知 Workspace ID 由 DSH 拒绝，网关不重复维护注册表。

没有 AppID 时，隔离开发环境使用固定配置的 owner 和随机引导密钥，通过回环地址与 SSH 转发访问。启动要求开发模式、回环监听和 24 小时以内的绝对到期时间；签发的 token 不得超过该时间。生产模式拒绝开发凭据。这使服务器联调无需暴露公开认证旁路。部署证据和前端剩余工作见 [002 change](../../../../docs/002-miniprogram-live-integration/change.zh.md)。

## Alternatives considered

- **Taro H5 + 小程序双端共享构建**(spec 修订前的方案):被需求修订否决——第一版只做微信端,浏览器继续由现有网页负责。
- **网关做成 DSH 插件**(扩展 `packages/api`):否决,因为它把移动端上线与 DSH 重新部署耦合;计划要求前端与网关一起回滚且不碰在用的 DSH 服务。
- **在 DSH 内加 token API**:否决——这会改动 DSH 登录端点,而在跑的服务保持权威是 spec 的约束;服务端持有 cookie 用同样的隔离达成了目的,无需改 DSH。
- **切片直接上 echarts**:推迟;切片用手绘净值折线探测 canvas API,把重量级图表库决策留到数据变真之后。

## Acceptance criteria

- `taro build --type weapp` 编译产出可加载的 `dist/`(app.json 与页面四件套);状态机不变量有通过的 node 侧单元测试;网关通过其 vitest 套件(owner 绑定、白名单在触碰 DSH 之前拒绝、归属拒绝、cookie 重登录重试、请求体上限)。
- 现有 web 入口不被触碰:本变更新增两个 workspace,不修改 `packages/` 运行时代码、`apps/web`、`apps/cli`。
- 没有任何文件系统路径跨越移动边界:不带 `workspaceId` 的 `session/create` 被拒绝,未知端点永远不会到达 DSH。

## Risks

- 网关是单 owner、内存态的 token 与 cookie 存储:进程重启会把手机登出,并与 DSH 浏览器会话共享同一个 cookie 罐;对 owner 个人部署可接受,对多用户不成立。
- Taro + pnpm 的幽灵依赖(例如 `babel-preset-taro` 要求应用自备 `@babel/preset-react`)使依赖升级不是机械操作;webpack 固定在 runner 精确要求的 `5.91.0`,更新的 webpack 会拒绝 runner 的 ProgressPlugin 选项。
- 合成数据 UI 不能证明对已部署 API 的兼容性;针对在跑服务的计划阶段核查(RPC 字段、mux 事件、cookie 过期)仍然开放,而且微信开发者工具与 AppID 就位之前,weapp 构建无法在真机上验证。
