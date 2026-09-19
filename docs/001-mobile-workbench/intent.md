# Mobile workbench intent

English | [中文](intent.zh.md)

Status: scope accepted; technical design proposed. Owner: 边浩男. Date: 2026-09-16. The user reports an implemented UI prototype; this documentation update records remaining work toward a usable version backed by real data.

## Problem and user

The owner uses server-hosted DSH for trading and teaching. A phone needs quick access to existing dashboards and the corresponding project conversations without navigating the desktop shell. The application is for the owner's personal use.

## Accepted scope

- A sidebar lists real DSH sessions grouped by project, with creation and switching.
- Bottom navigation selects trading, teaching calendar, and student growth portfolios.
- A persistent composer above navigation sends to the visibly selected session. Conversation expands into a sheet or full-screen view.
- Dashboard selection and session selection are independent; switching a dashboard never silently changes the message destination.
- Add a dedicated WeChat Mini Program frontend and an authenticated access service. Preserve the existing PC and mobile-browser entries, pages, and workflows. Prefer Taro with React and TypeScript for the new frontend; replacing existing web pages or delivering a new H5 application is outside the first release.

## Non-goals

Public multi-user service, terminal, file tree, plugin installation, model settings, voice input, and a complete desktop UI replica are excluded. Dashboard editing is excluded from the first version; chat tool permissions must be defined separately and cannot bypass existing approvals.

## Success criteria

- Users can switch between two project sessions and verify that messages and history remain isolated.
- All three dashboards show source-backed data, explicit empty/error states, and source timestamps where available.
- Switching dashboards preserves the selected session; reopening the app restores an authorized recent session.
- Users can send, receive streamed text, stop a run, and recover history after a connection interruption without duplicate submissions.
- The Mini Program builds and uses the same authoritative DSH sessions and dashboard data as the existing web applications. Existing PC and mobile-browser workflows pass regression checks. UI changes require explicit impact assessment for all three clients; independent page implementations do not synchronize automatically.

## Constraints and open decisions

The accepted visual direction is captured in the [prototype](prototype-v2.png); all values and session names in it are illustrative. The calendar's selected month control with a single-week display is illustrative, not accepted calendar behavior.

Before implementation, verify the deployed DSH session/project API and determine whether existing sessions can be safely used with a restricted mobile tool policy. AppID, deployment domain, identity binding, and production publication are external prerequisites to resolve before live rollout. The dashboard-to-session context rules and proposed interfaces are in the [specification](spec.md); delivery steps are in the [plan](plan.md).
