# Agent Note: Terminal UI front door

Status: proposed

English | [中文](2026-08-29-terminal-ui-front-door.zh.md)

## Problem

DeepSeek Harness ships no terminal-adapted interactive UI. The runnable surfaces are Web (a browser application over a served host), headless (one-shot, non-interactive), ACP (automation-only), and the SDK JSON-RPC transport (whose wire has no interactive approval channel). A user working in a terminal — the primary setting of a coding harness — must leave the terminal to watch a run, answer an approval, or answer a model question.

The repository has prior art. `@deepseek-ai/dsh-tui` was a pi-tui-based full-screen front door shipped as the implicit `dsh` default; the [explicit-config entrypoint decision](../../archived/simplification/2026-08-03-explicit-config-dsh-entrypoint.md) removed the implicit entry and the [package removal decision](../../implemented/simplification/2026-08-04-remove-tui-package.md) deleted the package. Neither decision judged the renderer: the package died for lack of a shipped composition and an unowned maintenance surface. Both notes state the conditions a terminal frontend must meet to return: a named product or deployment, an explicit package boundary, a concrete interaction provider, and assembled lifecycle and transcript acceptance. This proposal supplies the missing first condition — a concrete product need for a terminal-adapted UI — and designs the remaining three.

## Proposal

Reintroduce the terminal front door as a **named profile**, not an implicit default, satisfying the archived reintroduction conditions directly:

- **Named entry.** Add `tui` to `PROFILE_TEMPLATES` in `packages/boot/app-boot` as a third auto-initialized profile template beside `web` and `headless`, with the launcher alias `dsh tui` beside `dsh web`. App-owned flags (`--resume <session>`, `--session <id>`) are declared by the bundle through `dsh-cmdline`, per the [app-owned command line decision](../../implemented/architecture/2026-08-06-app-owned-command-line.md).
- **Package boundary.** A new group `packages/tui/` holds the front-door plugin `@deepseek-ai/dsh-tui`: terminal input and presentation only. Agent lifecycle, session persistence, tool execution, and the model-facing question tool stay separate composition entries, as the [archived front-door note](../../archived/feature/2026-07-17-dedicated-full-screen-tui-front-door.md) required. A bundle `@deepseek-ai/dsh-tui-app` in `packages/bundle/tui/` rides over `dsh-base` and mounts the front door plus the interaction adapters; it mounts no Host, HTTP server, Web runtime, or browser plugin.
- **Concrete interaction provider.** The bundle registers the adapters the [interaction group](../../../../packages/interaction/README.md) defines: approval dialogs through `ctx.approval`, the keyboard question panel through `ctx.userQuestions`, slash commands through `ctx.commands`, and permission presets through `ctx.permissionPresets`.
- **Assembled acceptance.** A PTY-driven, keyless terminal-state snapshot suite pins the transcript, approval, question, and resume journeys; a recorded long-session fixture pins the latency budget (below).

One configured session owns the transcript and the editor, carried from the archived front-door note.

## Composition

The `tui` profile composes `dsh-base` plus `dsh-tui-app`. The bundle's patch supplies the coding persona and tool mode rows the headless bundle parallels, mounts the front-door plugin, and inserts the interaction adapters. The plugin waits for the pre-created root agent (the host supplies the generated or resumed `SessionId`), enters full-screen mode only after that agent exists, and reports `agent-loop/config-start-failed` before screen takeover. Exit (`/exit`, `/quit`, Ctrl-C on idle) cancels an active turn, waits for idle, and restores the terminal through the launcher-provided `ctx.appExit` hook.

## Rendering and terminal ownership

The transcript rebuilds from append-origin session events, so resumed history equals live history and a compacted range stays readable behind one marker. Assistant markdown, reasoning, and fenced code render with hidden markup; the latest `todo/write` plan and token totals render in the status surfaces. Tool cards render exclusively through the [presentation vocabulary](../../../../packages/core/tools/src/presentation.ts) — each tool definition's `presentCall`/`presentResult` (`generic`/`terminal`/`diff`/`search`/`read`/`web`, plus `locations`) — with no per-tool branches; long card bodies take a configurable head/tail preview, and one control expands or collapses every card. Streaming `assistant/chunk` events coalesce before render.

Terminal ownership rules carry from the archived note: both stdin and stdout must be TTYs or the plugin fails loud; all display text (model output, session data, diagnostics) is sanitized of C0/C1 controls other than line feeds before reaching the renderer; only the front door emits ANSI; the palette is standard 16-color foregrounds with reverse video for selection so host terminals own light/dark theming; `color: false` removes styling; the terminal restores on startup failure and disposal.

## Framework choice

`@earendil-works/pi-tui` at its current version, unpatched first; any needed fix is upstreamed or re-patched narrowly under the patch policy. This repo's own measurements decide it: on a 196k-event session (2.2k steps, 1.8k tool cards) the archived TUI reached a 17 ms median keystroke echo and a resume dominated by one-time layout after the [long-session render-cost fixes](../../archived/bug-fix/2026-08-03-tui-long-session-render-costs.md) — per-component width-keyed line caches plus a shared step-timing tracker. pi-tui's per-component cache convention is built for exactly this workload. Ink's React reconciler re-renders on every keystroke across a large transcript tree and would re-create the same caching problem at the memoization layer with a larger surface. A hand-rolled renderer deletes nothing owned and re-implements differential drawing and overlays.

## Recovery from the archived implementation

The prior implementation is recoverable from git history (`10bb9cbf4a^:packages/ui/tui`, 23 source and 54 test files, PTY harness included) and serves as the porting reference — not as a wholesale inherit. The removal note requires the frontend to start from its actual host and interaction requirements: the SDK scaffolding, the patched pi-tui artifact, and the onboarding welcome assets do not return, and every ported module re-lands against today's seams (session projection, interaction services, and agent services have all moved since the removal). The card caches and the step-timing tracker port as named contracts with their tests.

## Alternatives considered

- **Out-of-process TUI over the SDK JSON-RPC transport.** Rejected for now: the wire's server→client request channel is dead capability with approval flows explicitly reserved for the future, so prompts and approvals cannot reach a remote client today, and the client would rebuild the transcript projection the log already serves in-process. This remains the natural remote-attach surface once the protocol gains approval requests.
- **Ride ACP.** Rejected: ACP is positioned automation-only in this repository; an interactive human surface is outside its contract.
- **Stay Web-only.** Rejected: it does not answer the terminal requirement, and browser-less sessions (SSH, remote dev containers) have no interactive surface at all.
- **Revive the out-of-tree turtle-ui app.** Rejected: the repository is no longer resolvable, and an out-of-tree app cannot carry the assembled snapshot and lifecycle acceptance the removal conditions demand; composition acceptance would live outside review.
- **Inherit the archived implementation wholesale.** Rejected by the removal note itself: the entrypoints and SDK toolchain it depended on are gone, and unexamined inheritance would reship unused surface (SDK option, onboarding assets, patched dependency).
- **Hand-rolled ANSI renderer.** Rejected under the maintained-dependencies preference: it re-implements differential drawing, overlays, and cursor state that the framework owns and the archived performance work already tuned.

## Acceptance criteria

- `dsh --profile tui` (and `dsh tui`) auto-initializes the `tui` profile and boots an interactive session over `dsh-base` on macOS and Linux; when either stream is not a TTY it fails loud with usage guidance before any model call.
- `--resume <session>` rebuilds the transcript from the session log; a keyless terminal-state snapshot asserts the rendered transcript matches the live view for the same event sequence, including the compaction marker.
- Tool cards render exclusively from the presentation vocabulary; an invariant test proves a synthetic tool presenting a `diff` card renders as a diff with no renderer change and no per-tool branch.
- An approval raised during tool execution surfaces as a keyboard dialog and routes through `ctx.approval`; a queued question renders the question panel and the answer lands in the session log through the existing services; slash commands dispatch through `ctx.commands` without a model turn.
- The PTY-driven keyless snapshot suite replays in CI for the transcript, approval, question, and resume journeys; fixtures run on macOS and Linux.
- The long-session budget holds on a recorded fixture: keystroke echo in the low tens of milliseconds, resume dominated by one-time layout (archived baseline: 196k events → 17 ms echo, prompt-ready within one-time layout plus load).
- Windows either passes `pnpm run check:windows-wine` or the package README documents the limitation; the [historical Windows note](../../archived/feature/2026-07-20-windows-tui-support.md) is consulted, not inherited.
- All standard gates pass with the new group and bundle: typecheck, lint, hygiene, per-file 100% coverage on `src`, doc-sync, and the regenerated module graph.

## Risks

- **The maintenance surface returns.** The removal trigger was a product-sized frontend without a deployment; the named profile is itself the deployment that justifies it, and the same explicit boundary keeps a future removal cheap if usage does not materialize.
- **pi-tui upstream churn.** Pin the version, re-verify at upgrade, and keep any patch narrow and logged per the patch policy; the archived note shows unpatched upgrades are the goal.
- **Keystroke-latency regressions.** Width-keyed card caches and the shared step-timing tracker are contracts with tests; new mutators must invalidate caches, pinned by ported cache tests.
- **Coverage gate on UI code.** Decisions live in pure modules (projection, caches, trackers); renderer components stay thin; the PTY snapshot harness carries the assembled surface the per-file gate cannot express.
- **Scope creep into onboarding polish.** Banner, welcome art, and first-run flows stay out of the first milestone; the archived notes preserve those ideas if a later iteration wants them.
