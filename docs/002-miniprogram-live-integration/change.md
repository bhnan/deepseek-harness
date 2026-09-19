# 002 change record

English | [中文](change.zh.md)

Created at the user's explicit request to record gateway deployment before the overall 002 plan is complete. This does not claim completed Mini Program integration.

## CHG-001 — Server gateway and mux relay

- Date and authority: 2026-09-18; 边浩男 requested server gateway creation and a record in the latest SDLC change.md.
- Status: development gateway deployed; client wiring, dashboard adapters, and formal WeChat login remain separately verifiable.
- Code: worktree `/Users/bhn/Desktop/funny_project/dsh-miniprogram`, branch `feat/miniprogram-adaptation`, module [apps/mobile-gateway](../../apps/mobile-gateway/README.md).
- Changes: reuse HTTP gateway, fix RPC named-argument encoding, add authenticated mux relay, one handshake-401 login refresh, token invalidation disconnects, heartbeat and bounded queues, and expiring loopback-only development authentication. Existing DSH and Caddy configuration was not changed.
- Security: development mode requires explicit NODE_ENV, server-fixed owner, random bootstrap secret, and expiry within 24 hours; production configuration rejects development authentication. Secrets and DSH cookies are excluded from logs and documentation.

### Deployed instance

| Item | Address or location |
| --- | --- |
| SSH | `root@123.56.81.22` |
| systemd | `dsh-mobile-gateway.service`, enabled and verified active/running |
| Internal base | `http://127.0.0.1:8790`; actual 8790 replaces the proposed 3090 in the specification |
| Health | `GET /mobile/v1/health` |
| Development login | `POST /mobile/v1/auth/dev`, bootstrap Bearer Authorization; returns application token |
| Session proxy | `POST /mobile/v1/rpc/session/list`, plus create, prompt, cancel, page; application Bearer |
| Stream relay | `ws://127.0.0.1:8790/mobile/v1/remote.mux`; application Bearer Authorization |
| DSH upstream | `http://127.0.0.1:3080` |
| Current release | `/opt/dsh-mobile-gateway/releases/20260918-02`, selected by current symlink |
| Configuration | `/etc/dsh-mobile-gateway.env`, root-owned 0600, excluded from Git |

### Local integration

Keep this tunnel running locally; if local port 8790 is occupied, change the left-hand port and client base.

```sh
ssh -N -L 127.0.0.1:8790:127.0.0.1:8790 root@123.56.81.22
```

Developer tools use `http://127.0.0.1:8790` and `ws://127.0.0.1:8790/mobile/v1/remote.mux`. These local addresses do not work on a physical phone. An authorized operator retrieves the bootstrap credential from the server configuration through SSH into private local integration configuration; never post, commit, or package it for production. The application token issued by development login authenticates both RPC and mux; the bootstrap credential is not itself an application token.

Bootstrap credentials expire approximately 23 hours after initialization. Application tokens last at most one hour and never beyond bootstrap expiry. Expired credentials require controlled rotation; startup refuses expired development configuration. Formal release switches to WeChat authentication, removes development configuration, and configures domain/TLS. No public listener on 8790 or public development-login proxy was added; this verifies binding, not cloud firewall configuration.

### Verification evidence

- `pnpm exec tsc -p apps/mobile-gateway/tsconfig.json --noEmit`: passed.
- `pnpm exec vitest run apps/mobile-gateway`: 3 files, 34 tests passed, including real WebSocket relay, unauthorized rejection, session ownership, revoked-token disconnect, stale-cookie reconnect, and development-auth restrictions.
- `pnpm --filter @deepseek-ai/dsh-mobile-gateway build`: passed; self-contained gateway.cjs produced.
- Server smoke: health passed, tokenless RPC returned 401, real session/list succeeded (142 sessions on final release verification); workspace/follow, session/control, and session/follow each delivered opening frames. No model prompt was sent and existing sessions were not modified.
- Independent read-only review identified handshake cookie refresh and missing-Pong detection issues; both were fixed and re-reviewed with no remaining critical findings. The reviewer did not independently rerun tests.

### Follow-up and rollback

Focused source/new-test/deployment lint and the three edited documentation pairs passed. The broad doc-sync run reported unclassified `WorkspaceUploadRequest` and `WorkspaceUploadValue` documentation links in the existing Workspace controller; broad doc-sync and lint were stopped without completing their repository-wide builds. These runs are not recorded as passing. Gateway source and documentation remain local worktree changes, not a pushed Git commit.

The Mini Program still needs gateway wiring and real-event consumption. Dashboard HTTP adapters, complete model-generation/cancellation integration, formal AppID, device validation, and existing-web regression are not established by this smoke. Do not mark the overall 002 plan completed until all its acceptance work finishes.

To stop this initial release, run `systemctl disable --now dsh-mobile-gateway.service`, retaining release files and configuration. Later rollback switches current to a recorded compatible release and restarts the gateway; development credentials must remain valid. Restart revokes all in-memory application tokens and requires client login.
