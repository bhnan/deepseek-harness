# Mobile workbench specification

English | [中文](spec.zh.md)

Status: draft. This reference distinguishes the accepted UI behavior from proposed technical interfaces. Scope: [intent](intent.md).

## Screen and state

The header opens a project-grouped session drawer. The body displays the selected dashboard. The lower region contains the selected session label, composer, and three dashboard tabs. Opening chat shows history in a bottom sheet with a full-screen option. Keyboard appearance keeps the composer visible and may temporarily hide dashboard navigation. Closing chat does not cancel a run.

Maintain independent `selectedSessionId` and `selectedDashboardId`. Selecting a session loads its persisted history; selecting a dashboard preserves that session and its unsent draft. A newly selected session has its own draft. Results from an older request must not overwrite the current session or dashboard. Missing projects appear in an ungrouped section rather than receiving invented project assignments.

The first launch prompts the user to select or create a session before sending. Deleted or unauthorized sessions disable sending and request another selection. Existing sessions retain their actual identifiers and server-owned project/workspace association; titles alone never identify them.

## Dashboard scope and observed sources

Read-only server inspection on 2026-09-16 identified the following sources. This is source inspection, not a claim that these applications are already Mini Program compatible.

| Dashboard | Observed source | First mobile presentation |
| --- | --- | --- |
| Trading | `/root/.dsh/plugins/trading-dashboard`, `/api/trading/*` | Overview, composition list/detail, NAV, holdings, signal summaries |
| Teaching calendar | `/root/apps/teacher-calendar`, `/calendar/`, port 8787 | Current week, daily courses, class filter, semester selection and course schedule; month as a subsequent view |
| Student portfolio | `/root/apps/teacher-calendar/portfolio`, `/portfolio/`, port 8797 | Class selector, summary, student list/detail, homework ledger and learning-analysis summary |

The calendar and portfolio bridge plugins embed independent web applications with iframes through `apps-proxy`; the trading dashboard is a client plugin. Their browser UI does not automatically run in a native Mini Program. Preserve data semantics in adapters: missing homework is a count of occurrences, not a percentage; absent quotes or scores remain absent. Use synthetic student records in screenshots and tests.

## Mini Program frontend and existing web applications

The first release adds a dedicated WeChat Mini Program frontend, preferably using Taro, React, and TypeScript. Existing PC and mobile-browser applications retain their entries, pages, login, and workflows. A new H5 build, web-page migration, and replacement of the DSH web shell are outside this release. The new frontend renders the session drawer, chat, and three dashboards using existing server data through the access service; iframe pages require native Mini Program views.

Reuse compatible data types, calculations, and request adapters where practical. Existing browser components are not assumed portable. Later UI changes record their impact on PC, mobile browser, and Mini Program, implementing and validating each affected view separately. This process does not promise automatic UI synchronization, identical layouts, or simultaneous releases.

The planned runtime is Mini Program → authenticated access service → existing DSH RPC/mux and dashboard services. DSH retains model execution, tools, and durable sessions. The current design expects no DSH core changes; verify deployed APIs before treating that as proven. Record any missing capability and the smallest necessary backend change in this specification before expanding implementation.

## DSH protocol adapter proposal

Reconnaissance reports that the web surface has unary RPC at `POST /api/<namespace>/<method>` and one multiplexed WebSocket at `/api/remote.mux`. Session methods include `session/list`, `session/create`, `session/prompt`, `session/cancel`, `session/page`, and `session/follow`; prompt accepts a request ID, and follow provides a snapshot with persistent event increments. The workspace service groups ordered session IDs by directory and title; `workspace/follow` can supply the drawer's grouped view. Verify request fields, event formats, and the deployed version against the running server before implementation.

The mobile client should not introduce a second session REST API. Reuse DSH RPC and mux through a mobile BFF:

| Mobile behavior | Existing DSH operation | BFF responsibility |
| --- | --- | --- |
| Workspace session drawer | `workspace/follow`, `session/list` | Project real Workspace-ordered session IDs and metadata into groups; handle increments and recovery |
| Create and send | `session/create`, `session/prompt` | Authorize owner, Workspace, and session; forward request IDs for optimistic display and retry deduplication |
| History, streaming, cancellation | `session/page`, `session/follow`, `session/cancel` | Maintain mux subscriptions, event ownership, reconnect recovery, and cancellation status |
| Login | DSH password form `POST /auth/login`, cookie session | Bind WeChat identity to the single owner; establish and retain a DSH cookie session server-side, then call allowlisted methods for that owner |

Current authentication uses cookie sessions configured by `DSH_WEB_AUTH_*`; there is no token API. Prefer a BFF that holds the DSH login session server-side, avoids changing DSH login endpoints, and never exposes the DSH cookie to the Mini Program. WeChat login is limited to the configured owner; existing web authentication remains in place. The BFF proxies only listed RPC methods and mux events, validating Workspace and session ownership on every call; it never accepts arbitrary namespace/method forwarding from the client. Do not hardcode plaintext passwords in the BFF; load credentials from server secret configuration and restrict file access and logs. Define expiry, revocation, and reauthentication behavior.

Trading, calendar, and student portfolio data come from separate server applications outside this DSH repository. Treat them as independent external data adapters. Before implementation, inspect their authentication, response fields, CORS/proxy requirements, and failure behavior, then decide whether the same BFF should aggregate them. A read-only dashboard does not make chat tools read-only: mobile must restrict tools or preserve approval handling; if approval cannot be completed on mobile, show a blocked status and direct the user to desktop.

## Conversation and recovery

At send time, freeze the session ID and visible context: dashboard ID, selected entity IDs, filters, source time and a user-visible label. Validate entity access server-side, resolve necessary data there, and record every model-visible addition in the DSH session log. Later navigation never changes an already submitted message's context. Session switching and run cancellation remain separate actions.

Deduplicate retries using `clientMessageId` within the authorized session. A timed-out submission must be reconciled before retrying with the same ID; retries must not create another run. Stream events belong to their session/run and cannot render in a different conversation. After backgrounding or reconnecting, fetch authoritative history and run status; use replay only if the deployed adapter supports it. Show pending cancellation until acknowledged, and distinguish stopped, completed, failed, and awaiting approval.

## Placeholder content and real status

Portfolio and signal subtabs and the semester view require usable content, with exact fields and filters confirmed against the data source. Distinguish empty records, unavailable integration, and request failures; failures offer retry. Drawer update times come from the server; absent fields display unknown rather than invented times. Cloud connectivity reflects request or connection results, never a fixed online label. A successful build or developer-tool preview does not establish device validation.

## Failure and acceptance cases

- Expired login requires reauthentication and preserves drafts; unauthorized users receive no dashboard or session data.
- One unavailable dashboard shows an error/retry state without breaking the other tabs; stale data carries its timestamp.
- A switch during streaming preserves the original run and correctly routes later events; switching back restores its history.
- Chart, Markdown, long text and keyboard layout remain usable on phone web and WeChat iOS/Android; no raw HTML from model output executes.
- Tests demonstrate session isolation, duplicate-submit protection, cancel races, missing data, context logging, and regression checks of existing PC and mobile-browser login, chat, and dashboard access. Independently maintained clients need not produce identical screenshots.
