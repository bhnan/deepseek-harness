# Mobile workbench delivery plan

English | [中文](plan.zh.md)

Status: draft

Documentation requested by 边浩男 on 2026-09-16; visual direction accepted. No implementation, test deployment, or production release is recorded as authorized by that request. The [specification](spec.md) defines the proposed behavior.

## Stages

- [x] Record accepted scope, server source inventory, interaction rules, technical proposals and prototype.
- [x] Map web RPC, mux, Workspace, and cookie-session login from reconnaissance; confirm that server-side session operations already exist and the BFF is an allowlisted adapter.
- [ ] Verify the deployed DSH version, RPC fields, mux events, and cookie expiry behavior on the server; compare local source with the running service.
- [ ] Inspect authentication, response fields, proxy/CORS, and error behavior for the three external dashboard applications; use the results to define separate data adapters.
- [ ] Establish a feature branch from this repository's `master`, preserving existing working-tree changes. Select a home for the Mini Program frontend and access service; proposed modules are `mobile-workbench` and `mobile-gateway`, with exact paths determined after repository inspection.
- [ ] Build one Taro WeChat slice with synthetic data: session drawer, one dashboard card/chart, composer and streamed response. Validate chart compatibility and keyboard behavior before expanding scope.
- [ ] Implement owner binding, server-side DSH cookie-session lifecycle, RPC allowlist, and Workspace/session authorization. Define mobile tool/approval policy before connecting existing sessions. Add a proposed Agent Note when implementation introduces non-trivial architecture.
- [ ] Implement independent dashboard/session state, draft retention, message deduplication, cancellation and reconnect recovery; persist model-visible context through existing DSH extension points.
- [ ] Add external data adapters and mobile views for the separately deployed trading, calendar and student portfolio services. Reuse source data and calculation semantics; avoid changing unrelated source services.
- [ ] Establish independent Mini Program and access-service builds/releases. Preserve existing web routes and deployments; assess and verify affected clients for later UI changes. A new H5 application is outside this release.
- [ ] Run focused verification and independent read-only review; resolve findings and record actual evidence.
- [ ] Prepare domain/TLS/AppID configuration, owner-bound login and release/rollback procedures. Obtain named production authorization, deploy, verify, and only then mark this plan completed.

## Verification and rollback

Required implementation evidence includes the Mini Program build, regression checks of existing PC and mobile-browser workflows, gateway authorization and session-isolation tests, retry/cancel/reconnect scenarios, adapter data checks, and phone screenshots of the sidebar, three dashboards and expanded chat. Use synthetic student records. Test foreground/background transitions on real WeChat iOS/Android. Source-level tests do not prove compatibility with the deployed DSH version.

Preserve the current DSH entry and data stores while validating a separately reachable candidate. Roll back frontend and gateway together to a recorded compatible version; retain existing DSH sessions and dashboard data. A failed Mini Program release must not interrupt the existing web service.

## Documentation evidence and handoff

Documentation verification on 2026-09-16: the three named translation pairs and requirement-document whitespace checks passed; `git diff --check` and `git diff --cached --check` passed. `pnpm run doc-sync` passed 27 gates and failed translation pairing for existing `docs/plans/2026-08-27-github-platform-installer-design.md` and `docs/plans/2026-08-27-github-platform-installer.md`, which lack bilingual counterparts. `pnpm run lint` failed at `packages/client/ui-layout/src/client/AppFrame.tsx:198` on `no-confusing-void-expression`. These files are outside this documentation change and were not modified here.

There is no application test or deployment evidence for this requirement yet. The prototype is a visual reference with sample values, not a deployed screenshot. External rollout prerequisites remain open, while document preparation can proceed.

Keep updating [intent](intent.md), [specification](spec.md), and this plan until the complete delivery is verified. Create `change.md` only for qualifying follow-up changes after this plan is explicitly completed.
