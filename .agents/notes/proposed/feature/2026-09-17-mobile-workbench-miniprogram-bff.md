# Agent Note: Mobile workbench as weapp-only Taro app plus standalone BFF

Status: proposed

English | [中文](2026-09-17-mobile-workbench-miniprogram-bff.zh.md)

## Problem

The owner needs phone access to DSH sessions and the three dashboards (trading, teaching calendar, student portfolio). The accepted requirement (`docs/001-mobile-workbench/`) adds a dedicated WeChat Mini Program while preserving the existing PC and mobile-browser entries untouched, and forbids a new H5 application in the first release. The deployed DSH web surface is unary RPC at `POST /api/<namespace>/<method>` behind cookie-session authentication with no token API, and the three dashboard sources are separate server applications outside this repository. The implementation needed a home for two new pieces — the Mini Program frontend and an authenticated access service — without modifying the deployed DSH process, because the delivery plan requires the current DSH entry to stay intact and roll back independently.

## Proposal

Add two product assemblies under `apps/`, mirroring the `apps/web` precedent for app-level builds:

- `apps/mobile-workbench` (`@deepseek-ai/dsh-mobile-workbench`): a Taro 4 + React 18 + TypeScript app building the WeChat target only. Its state machine is a pure module encoding the spec's invariants — independent `selectedSessionId`/`selectedDashboardId`, per-session drafts, and stream chunks routed by session+message pair so a switch never loses an in-flight reply. The first slice runs on synthetic data.
- `apps/mobile-gateway` (`@deepseek-ai/dsh-mobile-gateway`): a zero-framework node:http BFF holding the WeChat owner binding (one configured openid), the DSH cookie session server-side (login form exchange, cookie replay, single re-login retry on 401), and an allowlisted RPC proxy (`session/list`, `session/create`, `session/prompt`, `session/cancel`, `session/page`) that validates every session id against the owner-visible `session/list` before forwarding and refuses `cwd` on session creation.

The Mini Program authenticates with gateway-minted bearer tokens; the DSH cookie never reaches the phone. The gateway relays `session/follow`, `session/control`, and `workspace/follow` over an authenticated WebSocket, preserving DSH stream identifiers and checking root-session ownership. It refreshes a rejected upstream cookie once and closes expired, revoked, unresponsive, or overloaded connections. Clients reconnect and resubscribe; model prompts are never replayed. Unknown Workspace IDs are rejected by DSH rather than a duplicate gateway registry.

Without an AppID, isolated development uses a fixed configured owner and a random bootstrap secret over loopback plus SSH forwarding. Startup requires development mode, loopback binding, and an absolute expiry within 24 hours; issued tokens cannot outlive that expiry. Production rejects development credentials. This enables server integration without exposing a public authentication bypass. Deployment evidence and remaining frontend work live in [002 change](../../../../docs/002-miniprogram-live-integration/change.md).

## Alternatives considered

- **Shared Taro H5 + Mini Program dual build** (the pre-revision spec): rejected by the accepted intent revision — the first release is weapp-only, and existing web pages stay authoritative for browsers.
- **Gateway as a DSH plugin** (extend `packages/api`): rejected because it couples mobile rollout to DSH redeploys; the plan requires rolling back frontend and gateway together without touching the working DSH service.
- **Token API inside DSH**: rejected — it changes DSH login endpoints, which the spec forbids while the deployed service remains authoritative; the server-held cookie reproduces the same isolation without a DSH change.
- **echarts-based chart in the slice**: deferred; the slice probes the canvas API with a hand-rolled NAV polyline, keeping the heavy charting-library decision out until data is real.

## Acceptance criteria

- `taro build --type weapp` compiles and emits a loadable `dist/` (app.json, page quadruples); the state machine invariants have passing node-safe unit tests; the gateway passes its vitest suite (owner binding, allowlist rejection before any DSH traffic, ownership rejection, cookie re-login retry, body caps).
- Existing web entries are untouched: the change adds two new workspaces and does not modify `packages/` runtime code, `apps/web`, or `apps/cli`.
- No filesystem path crosses the mobile boundary: `session/create` without `workspaceId` is rejected, and unknown endpoints never reach DSH.

## Risks

- The gateway's single-owner, in-memory token and cookie store means a restart logs the phone out and concurrent DSH browser sessions share one cookie jar; acceptable for the owner's personal deployment, wrong for multi-user.
- Taro + pnpm phantom dependencies (for example `babel-preset-taro` requiring the app to provide `@babel/preset-react`) make dependency upgrades non-mechanical; webpack is pinned to the runner's exact `5.91.0` because newer webpack rejects the runner's ProgressPlugin options.
- Synthetic-data UI proves nothing about deployed-API compatibility; plan-stage verification against the running server (RPC fields, mux events, cookie expiry) remains open, and the weapp build is not exercised on a real device until WeChat DevTools and an AppID exist.
