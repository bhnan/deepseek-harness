# Mobile workbench delivery plan

English | [中文](plan.zh.md)

Status: in_progress

The user reports an implemented Mini Program UI prototype with switchable tabs in developer tools. Portfolio, signal, and semester views remain placeholders; drawer update times and cloud status use synthetic values. This progress is user-reported and was not independently tested this turn. The [specification](spec.md) defines acceptance behavior.

## Remaining work from prototype to usable release

| Order | Work | Completion evidence |
| --- | --- | --- |
| 1 | Locate the implemented prototype repository, branch, launch command, and build output | Continue from the existing implementation and record reproducible launch and tab checks |
| 2 | Connect gateway authentication, Workspace, and session RPC/mux | Real sessions support list, create, switch, send, streaming, cancellation, and recovery without duplicate sends |
| 3 | Connect dashboard sources and replace synthetic status | Times come from server fields; connection status reflects real requests or connections; missing data and failures are explicit |
| 4 | Complete portfolio, signal, and semester content | Portfolio list/detail; signals with stock name/code, date, and summary; semester selector and course schedule. Confirm exact fields and filters against sources first |
| 5 | Formal AppID and device validation | Configure AppID and required networking; record device checks for login, keyboard, charts, scrolling, streaming, and background recovery |
| 6 | Regression and release preparation | Existing PC and mobile web workflows work; record build, review, and rollback evidence before authorized release |

Steps 2 and 3 depend on real service interfaces; layouts and synthetic fixtures for step 4 can proceed first. The formal AppID is pending for device validation and does not block gateway development. Semester content is included in this completion scope; month view remains subsequent scope.

## Stages

- [x] Record accepted scope, server source inventory, interaction rules, technical proposals and prototype.
- [x] Map web RPC, mux, Workspace, and cookie-session login from reconnaissance; confirm that server-side session operations already exist and the BFF is an allowlisted adapter.
- [ ] Verify the deployed DSH version, RPC fields, mux events, and cookie expiry behavior on the server; compare local source with the running service.
- [ ] Inspect authentication, response fields, proxy/CORS, and error behavior for the three external dashboard applications; use the results to define separate data adapters.
- [ ] Locate and record the implemented prototype repository, branch, and modules, preserving existing working-tree changes; select an implementation location only for missing access-service modules.
- [ ] Verify the user-implemented Taro WeChat prototype and complete missing elements: session drawer, one dashboard card/chart, composer and streamed response. Validate chart compatibility and keyboard behavior before expanding scope.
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

User-reported prototype progress is recorded; application test, real-data integration, and deployment evidence remain to be added. The repository prototype image is a visual reference, not evidence that the current application has been verified.

Keep updating [intent](intent.md), [specification](spec.md), and this plan until the complete delivery is verified. Create `change.md` only for qualifying follow-up changes after this plan is explicitly completed.
