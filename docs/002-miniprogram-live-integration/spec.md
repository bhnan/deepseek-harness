# Integration and completion specification

English | [中文](spec.zh.md)

Status: implementation specification pending API verification. Scope: [intent](intent.md).

## Integration rules

### Server and addresses

Server SSH: `root@123.56.81.22`. Read-only inspection confirmed active `dsh-web.service`, `teacher-calendar.service`, and `student-portfolio.service`. Internal addresses below are for a gateway on the same server; Mini Program clients cannot reach the server through these loopback addresses.

| Service | Existing address or route | Evidence |
| --- | --- | --- |
| DSH web entry | `https://123.56.81.22/` | Caddy proxies to `http://127.0.0.1:3080` with `tls internal` |
| DSH login | `POST http://127.0.0.1:3080/auth/login` | Reconnaissance; login fields and cookie behavior await integration checks |
| DSH unary RPC | `POST http://127.0.0.1:3080/api/<namespace>/<method>` | Reconnaissance; session operations described below |
| DSH event channel | `ws://127.0.0.1:3080/api/remote.mux`; externally `wss://123.56.81.22/api/remote.mux` | Reconnaissance path; handshake and events await integration checks |
| Trading data | `http://127.0.0.1:3080/api/trading/` | Plugin route source; portfolio list is `GET /api/trading/portfolio/list.json` |
| Teaching calendar | `http://127.0.0.1:8787`; web entry `https://123.56.81.22/calendar/` | apps-proxy strips the `/calendar` prefix |
| Student portfolio | `http://127.0.0.1:8797`; web entry `https://123.56.81.22/portfolio/` | apps-proxy strips the `/portfolio` prefix |

Calendar source confirms `GET /api/calendar/bootstrap`, `GET /api/calendar/semesters`, and `GET /api/calendar/:sid/schedule`, where sid identifies a semester. Student portfolio source confirms `GET /api/portfolio/classes`, `GET /api/portfolio/classes/:cid/students`, and `GET /api/portfolio/students/:sid`, where sid identifies a student. Through the web proxy, prepend `/calendar` or `/portfolio`, for example `https://123.56.81.22/calendar/api/calendar/semesters`. These configuration and source checks do not establish authenticated requests, response fields, or end-to-end correctness.

The new Mini Program gateway has no confirmed deployment address. A proposed same-host listener is `http://127.0.0.1:3090` (check availability when deploying), exposed through HTTPS/WSS on a domain still to be configured. Finalize the domain, public paths, and WeChat login route before deployment; 3090 is proposed, not an existing service. The current IP entry's internal-CA certificate is not evidence of completed production Mini Program networking.

The Mini Program calls existing DSH RPC/mux and independent dashboard services through an authenticated access service. Reuse Workspace groups and real session IDs; support listing, creation, switching, history, sending, streaming, cancellation, and reconnect recovery. Restrict authentication to the configured owner and retain DSH cookies and credentials server-side. Verify fields, request deduplication semantics, and event formats against the deployed version; document missing capabilities before selecting minimal additions.

## Content and status

| Area | Required content and behavior |
| --- | --- |
| Portfolios | Real portfolio list/detail and source-supported holdings and NAV; show both stock names and codes |
| Signals | Stock names/codes, signal date, and summary; filters and pagination follow source APIs |
| Semester | Semester selection and course schedule; semester boundaries and dates follow the calendar source |
| Drawer update time | Use a server update timestamp with known semantics; show unknown if absent; label local fetch times separately |
| Cloud status | Derive connecting, connected, disconnected, or error from real connection/request outcomes; gateway availability does not imply every dashboard source is available |

Confirm source fields before defining concise layouts and interactions missing from the prototype. Unavailable integration must not appear as empty records; offer retry on failure and timestamp cached data. Use synthetic student records in screenshots.

## Acceptance

Dashboard switching preserves the selected session; session switching retains separate drafts, and events never enter another session. Reconcile uncertain sends before retrying; repeated requests must not create duplicate runs. Display authoritative state after cancellation, backgrounding, and reconnecting. Preserve existing approval semantics and explicitly identify approvals the client cannot handle.

After developer-tool checks, use the formal AppID to validate device login, keyboard, scrolling, charts, streaming, and background recovery. Confirm existing PC and mobile-web login, sessions, and dashboards remain usable. Developer-tool execution does not establish device or production acceptance.
