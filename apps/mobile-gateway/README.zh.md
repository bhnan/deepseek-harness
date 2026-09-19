# @deepseek-ai/dsh-mobile-gateway

[English](README.md) | 中文

DSH 随身工作台小程序的移动 BFF（`docs/001-mobile-workbench/`）。独立的 node:http 服务连接微信小程序和运行中的 DSH web 服务；不修改 DSH，模型执行、工具和持久会话仍由 DSH 负责。

## 运行链路

小程序 → 本网关（绑定 owner 的访问服务）→ 现有 DSH web 接口（`POST /api/<namespace>/<method>` RPC；`/auth/login` cookie 会话）。

## 安全模型

- **Owner 绑定**：`POST /mobile/v1/auth/wechat` 通过 `jscode2session` 交换 `wx.login` code；只有与 `MOBILE_GATEWAY_OWNER_OPENID` 一致的 openid 能获取移动 token。拒绝响应统一，不泄露账号信息。
- **服务端持有 DSH 会话**：网关自行执行 DSH 密码登录并在内存保存 cookie。DSH cookie 不发送给小程序；移动客户端使用网关签发的 bearer token。重启后需要重新认证。
- **白名单代理**：只转发 `src/allowlist.ts` 中的一元端点（`session/list`、`session/create`、`session/prompt`、`session/cancel`、`session/page`）；其他端点在访问 DSH 前拒绝。代理不接受任意 namespace/method 转发。
- **归属检查**：转发针对会话的调用前，目标会话 id 必须存在于 owner 的 `session/list` 中；`session/create` 必须携带 `workspaceId`，并直接拒绝 `cwd`。
- **代码和日志不含密钥**：凭据从环境或密钥配置加载；失败消息不包含密码。

## HTTP 接口

| 路由 | 认证 | 行为 |
| --- | --- | --- |
| `GET /mobile/v1/health` | 无 | 存活检查 |
| `POST /mobile/v1/auth/wechat` | 无 | `{code}` → `{token, tokenType, expiresAt}` |
| `POST /mobile/v1/auth/logout` | bearer | 撤销当前 token |
| `POST /mobile/v1/rpc/<ns>/<method>` | bearer | 白名单 DSH RPC 中继；请求体 `{rpcId, args}`，响应为 DSH `server-response` 信封 |
| `POST /mobile/v1/auth/dev` | 引导 bearer | 仅开发登录；签发普通的限时移动 token |
| `WS /mobile/v1/remote.mux` | 移动 bearer 请求头 | 白名单流：`session/follow`、`session/control`、`workspace/follow` |

错误使用 `{error: {code, message}}` 和 HTTP 状态（`401 mobile/auth-required`、`403 mobile/method-not-allowlisted`、`403 mobile/session-forbidden`、`502 mobile/dsh-unreachable` 等）。DSH RPC 失败保留在转发的 200 信封内（`result.ok === false`）。

## 配置（环境变量，除注明外均必填）

| 变量 | 含义 | 默认值 |
| --- | --- | --- |
| `MOBILE_GATEWAY_PORT` | 监听端口 | `8790` |
| `MOBILE_GATEWAY_HOST` | 监听地址 | `127.0.0.1` |
| `MOBILE_GATEWAY_AUTH_MODE` | `wechat` 或 `development` | `wechat` |
| `MOBILE_GATEWAY_DEV_SECRET` | 开发引导密钥，至少 32 字符 | 仅开发模式 |
| `MOBILE_GATEWAY_DEV_EXPIRES_AT` | 登录绝对到期时间，距启动不超过 24 小时 | 仅开发模式 |
| `MOBILE_GATEWAY_DSH_BASE_URL` | DSH web 源地址，不含路径 | — |
| `MOBILE_GATEWAY_DSH_USERNAME` / `MOBILE_GATEWAY_DSH_PASSWORD` | DSH 密码登录账号 | — |
| `MOBILE_GATEWAY_WECHAT_APPID` / `MOBILE_GATEWAY_WECHAT_APPSECRET` | 小程序身份 | — |
| `MOBILE_GATEWAY_OWNER_OPENID` | 唯一绑定的 owner | — |
| `MOBILE_GATEWAY_SESSION_TTL_MINUTES` | 移动 token 有效期 | `720` |
| `MOBILE_GATEWAY_MAX_REQUEST_BODY_BYTES` | 请求 JSON 上限 | `1048576` |

错误配置在启动时明确报错。开发认证要求 `NODE_ENV=development` 并严格绑定回环地址；该模式不要求微信凭据。引导密钥到期时间也限制签发 token 的有效期。微信模式拒绝开发凭据。将 `MOBILE_GATEWAY_DSH_BASE_URL` 指向 DSH 主机的回环地址（或把使用的地址加入 DSH `trustedHosts`），因为 DSH 拒绝不受信任的 Host。

## 运行

```sh
pnpm --filter @deepseek-ai/dsh-mobile-gateway start   # tsx source launch
pnpm vitest run apps/mobile-gateway                   # focused tests
```

## Mux 协议与部署

移动 bearer token 放在 WebSocket Authorization 请求头，不放在 URL 查询参数。帧保留 DSH 的 `open`/`cancel` 请求和 `item`/`end`/`error` 响应。根会话订阅使用 `{type:"open", streamId, endpoint:"session/follow", payload:{args:{request:{address:{kind:"session",sessionId},assistantStream:true}}}}`。Workspace 和控制流使用 `{args:{}}`。逻辑取消只取消订阅；停止模型运行仍使用一元 `session/cancel` RPC。会话订阅检查 owner 可见会话 ID。控制流和 Workspace 流暴露所配置单一 owner 的全局状态。客户端必须重连并重新订阅以取得新快照；中继不会在重连时重试模型提示词。

中继在握手 HTTP 401 时刷新 DSH cookie 一次，限制入站负载和活动流数，约束待发帧，关闭慢连接，并检查 token 有效性与心跳响应。支持根会话；拒绝 subagent 订阅地址。移动端一元请求仍使用 `{rpcId,args:<request>}`；适配器在内部补充 DSH 命名方法参数（列表为 `_request`，其他允许方法为 `request`）。

运行 `pnpm --filter @deepseek-ai/dsh-mobile-gateway build` 构建；生成的 `dist/gateway.cjs` 包含运行时依赖，使用 Node 22.19+ 或 24+ 运行。部署使用 `deploy/` 中的 systemd 单元。仅在首次隔离开发配置时，以 root 身份加载 DSH 环境文件运行 `init-dev-env.mjs`；它拒绝覆盖凭据。绝不通过公开反向代理暴露开发登录。服务器冒烟测试使用相同 esbuild 参数打包 `deploy/smoke.ts`，再加载网关环境执行；它不输出密钥或对话内容。

## 剩余集成

小程序还需接入网关路由并替换合成状态。看板 HTTP 适配器、正式微信 AppID 配置、真机验证和移动审批 UI 是独立任务。未知 Workspace ID 仍由 DSH 权威拒绝（`session/workspace-attach-failed`）；网关不重复维护该注册表。开发部署不代表生产微信登录验收通过。
