# @deepseek-ai/dsh-mobile-gateway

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

Errors use `{error: {code, message}}` with HTTP status (`401 mobile/auth-required`, `403 mobile/method-not-allowlisted`, `403 mobile/session-forbidden`, `502 mobile/dsh-unreachable`, …). DSH RPC failures stay inside a relayed 200 envelope (`result.ok === false`).

## Configuration (environment, all required unless noted)

| Variable | Meaning | Default |
| --- | --- | --- |
| `MOBILE_GATEWAY_PORT` | listening port | `8790` |
| `MOBILE_GATEWAY_DSH_BASE_URL` | DSH web origin, pathless | — |
| `MOBILE_GATEWAY_DSH_USERNAME` / `MOBILE_GATEWAY_DSH_PASSWORD` | DSH password-login account | — |
| `MOBILE_GATEWAY_WECHAT_APPID` / `MOBILE_GATEWAY_WECHAT_APPSECRET` | Mini Program identity | — |
| `MOBILE_GATEWAY_OWNER_OPENID` | the single bound owner | — |
| `MOBILE_GATEWAY_SESSION_TTL_MINUTES` | mobile token lifetime | `720` |
| `MOBILE_GATEWAY_MAX_REQUEST_BODY_BYTES` | request JSON cap | `1048576` |

Misconfiguration fails loud at startup. Point `MOBILE_GATEWAY_DSH_BASE_URL` at a loopback address of the DSH host (or add the used authority to DSH `trustedHosts`), because DSH rejects requests from untrusted Host authorities.

## Run

```sh
pnpm --filter @deepseek-ai/dsh-mobile-gateway start   # tsx source launch
pnpm vitest run apps/mobile-gateway                   # focused tests
```

## Not in this increment

Stream methods (`session/follow`, `session/control`, `workspace/follow`) arrive with the mux relay increment; until then the Mini Program slice runs on synthetic data and the drawer's workspace grouping is not yet backed by `workspace/follow`. Workspace-registry validation of `workspaceId` is part of that increment; unknown ids currently fail at DSH (`session/workspace-attach-failed`). Approval-pending runs surface as ordinary run state; the mobile tool/approval policy is defined separately per the requirement docs.
