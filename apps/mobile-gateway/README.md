# @deepseek-ai/dsh-mobile-gateway

English | [中文](README.zh.md)

Mobile BFF for the DSH 随身工作台 Mini Program (`docs/001-mobile-workbench/`). A standalone node:http service that sits between the WeChat Mini Program and the running DSH web service; DSH is not modified and keeps model execution, tools, and durable sessions.

## Runtime chain

Mini Program → this gateway (owner-bound access service) → existing DSH web surface (`POST /api/<namespace>/<method>` RPC; `/auth/login` cookie sessions).

## Security model

- **Owner binding**: `POST /mobile/v1/auth/wechat` exchanges a `wx.login` code through `jscode2session`; only the openid configured as `MOBILE_GATEWAY_OWNER_OPENID` receives a mobile token. Rejections are uniform and leak no account facts.
- **Server-held DSH session**: the gateway performs DSH password login itself and retains the cookie in memory. The DSH cookie is never sent to the Mini Program; mobile clients authenticate with gateway-minted bearer tokens. A restart forces reauthentication.
- **Allowlist proxy**: only the unary endpoints in `src/allowlist.ts` (`session/list`, `session/create`, `session/prompt`, `session/cancel`, `session/page`) are forwarded; every other endpoint is rejected before any DSH traffic. The proxy never accepts arbitrary namespace/method forwarding.
- **Ownership check**: before forwarding a session-addressed call, the target session id must appear in the owner's `session/list`; `session/create` must carry a `workspaceId` and is refused a `cwd` outright.
- **No secrets in code or logs**: credentials load from environment/secret configuration; failure messages never include the password.

## HTTP surface

| Route | Auth | Behavior |
| --- | --- | --- |
| `GET /mobile/v1/health` | none | liveness |
| `POST /mobile/v1/auth/wechat` | none | `{code}` → `{token, tokenType, expiresAt}` |
| `POST /mobile/v1/auth/logout` | bearer | revokes the presented token |
| `POST /mobile/v1/rpc/<ns>/<method>` | bearer | allowlisted DSH RPC relay; body `{rpcId, args}`, reply is the DSH `server-response` envelope |
| `POST /mobile/v1/auth/dev` | bootstrap bearer | development-only login; issues an ordinary expiring mobile token |
| `WS /mobile/v1/remote.mux` | mobile bearer header | allowlisted `session/follow`, `session/control`, `workspace/follow` streams |

Errors use `{error: {code, message}}` with HTTP status (`401 mobile/auth-required`, `403 mobile/method-not-allowlisted`, `403 mobile/session-forbidden`, `502 mobile/dsh-unreachable`, …). DSH RPC failures stay inside a relayed 200 envelope (`result.ok === false`).

## Configuration (environment, all required unless noted)

| Variable | Meaning | Default |
| --- | --- | --- |
| `MOBILE_GATEWAY_PORT` | listening port | `8790` |
| `MOBILE_GATEWAY_HOST` | listener address | `127.0.0.1` |
| `MOBILE_GATEWAY_AUTH_MODE` | `wechat` or `development` | `wechat` |
| `MOBILE_GATEWAY_DEV_SECRET` | development bootstrap secret, at least 32 characters | development only |
| `MOBILE_GATEWAY_DEV_EXPIRES_AT` | absolute login expiry, at most 24 hours after startup | development only |
| `MOBILE_GATEWAY_DSH_BASE_URL` | DSH web origin, pathless | — |
| `MOBILE_GATEWAY_DSH_USERNAME` / `MOBILE_GATEWAY_DSH_PASSWORD` | DSH password-login account | — |
| `MOBILE_GATEWAY_WECHAT_APPID` / `MOBILE_GATEWAY_WECHAT_APPSECRET` | Mini Program identity | — |
| `MOBILE_GATEWAY_OWNER_OPENID` | the single bound owner | — |
| `MOBILE_GATEWAY_SESSION_TTL_MINUTES` | mobile token lifetime | `720` |
| `MOBILE_GATEWAY_MAX_REQUEST_BODY_BYTES` | request JSON cap | `1048576` |

Misconfiguration fails loud at startup. Development authentication requires `NODE_ENV=development` and exact loopback binding; WeChat credentials are not required in that mode. Bootstrap expiry also caps issued token lifetimes. WeChat mode rejects development credentials. Point `MOBILE_GATEWAY_DSH_BASE_URL` at a loopback address of the DSH host (or add the used authority to DSH `trustedHosts`), because DSH rejects requests from untrusted Host authorities.

## Run

```sh
pnpm --filter @deepseek-ai/dsh-mobile-gateway start   # tsx source launch
pnpm vitest run apps/mobile-gateway                   # focused tests
```

## Mux protocol and deployment

Use the mobile bearer token in the WebSocket Authorization header, not a URL query. Frames retain DSH's `open`/`cancel` requests and `item`/`end`/`error` responses. A root-session follow opens with `{type:"open", streamId, endpoint:"session/follow", payload:{args:{request:{address:{kind:"session",sessionId},assistantStream:true}}}}`. Workspace and control streams use `{args:{}}`. Logical cancellation unsubscribes; stopping a model run still uses the unary `session/cancel` RPC. Session follow checks owner-visible session IDs. Control and Workspace streams expose the configured single owner's global state. Clients must reconnect and resubscribe for fresh snapshots; the relay never retries model prompts on reconnect.

The relay refreshes its DSH cookie once on handshake HTTP 401, limits inbound payloads and active streams, bounds pending frames, closes slow connections, and checks token validity and heartbeat responses. Root sessions are supported; subagent follow addresses are rejected. Unary mobile requests still use `{rpcId,args:<request>}`; the adapter supplies DSH's named method arguments internally (`_request` for list, `request` for other allowed methods).

Build with `pnpm --filter @deepseek-ai/dsh-mobile-gateway build`; the generated `dist/gateway.cjs` bundles runtime dependencies and runs with Node 22.19+ or 24+. Deployment uses the systemd unit in `deploy/`. Run `init-dev-env.mjs` as root with DSH's environment file only for initial isolated development provisioning; it refuses to overwrite credentials. Never publish the development login through a public reverse proxy. For server smoke checks, bundle `deploy/smoke.ts` with the same esbuild options and execute with the gateway environment; it prints no secrets or conversation content.

## Remaining integration

The Mini Program must consume the gateway routes and replace its synthetic state. Dashboard HTTP adapters, formal WeChat AppID configuration, device validation, and mobile approval UI remain separate tasks. Unknown Workspace IDs still fail authoritatively at DSH (`session/workspace-attach-failed`); the gateway does not duplicate that registry. Development deployment is not production WeChat-login acceptance.
