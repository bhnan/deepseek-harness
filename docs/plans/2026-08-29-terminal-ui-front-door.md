# Terminal UI Front Door Implementation Plan

English | [中文](2026-08-29-terminal-ui-front-door.zh.md)

**Goal:** Ship the named `tui` profile: a full-screen, terminal-adapted interactive UI for DeepSeek Harness, per the proposal in [.agents/notes/proposed/feature/2026-08-29-terminal-ui-front-door.md](../../.agents/notes/proposed/feature/2026-08-29-terminal-ui-front-door.md).

**Architecture:** A `@deepseek-ai/dsh-tui` front-door plugin (terminal input + presentation only) in a new `packages/tui/` group, composed by a `@deepseek-ai/dsh-tui-app` bundle over `dsh-base`, auto-initialized as the third `PROFILE_TEMPLATES` entry. The transcript renders from append-origin session events; tool cards render exclusively from the `presentCall`/`presentResult` presentation vocabulary; approval, questions, and commands flow through the existing `interaction/` services. The renderer is `@earendil-works/pi-tui` (unpatched first). The archived implementation (git `10bb9cbf4a^:packages/ui/tui`) is the porting reference.

**Reference recovery (before Task 1):** export the archived tree read-only for porting: `git archive 10bb9cbf4a^ packages/ui/tui | tar -x -C /tmp/dsh-tui-reference`.

---

### Task 1: Package, bundle, and profile skeleton

**Files:**
- Create: `packages/tui/tui/package.json`, `tsconfig.json`, `tsdown.config.ts`, `src/index.ts`
- Create: `packages/tui/README.md` (+ `.zh.md`, `.i18n.yaml`), group row in `packages/README.md`
- Create: `packages/bundle/tui/package.json`, `cordis.patch.yml`, `tsconfig.json`, `src/invariant.ts`
- Create: `packages/bundle/tui/README.md` (+ `.zh.md`, `.i18n.yaml`)
- Modify: `packages/boot/app-boot/src` — add `tui` to `PROFILE_TEMPLATES`
- Modify: launcher alias table in `apps/cli/src` — `dsh tui` → `--profile tui`

**Steps:**
1. Scaffold both packages mirroring `packages/bundle/headless` anatomy (manifest `dsh.bundle.patch` declaration, ESM, workspace deps). The bundle patch inserts the front-door plugin row (config `{}`) over `dsh-base` and declares app-owned flags (`--resume`, `--session`) through `dsh-cmdline`.
2. Add `tui` to `PROFILE_TEMPLATES` and the launcher alias; non-TTY stdin/stdout fails loud at plugin activation with usage guidance.
3. Wire workspace globs already covered by `packages/*/*`; run `pnpm install`; regenerate service catalogs and module graph if the gates demand.

**Verify:** `pnpm run build && pnpm dsh --profile tui` fails loud on a non-TTY pipe with the usage diagnostic; `pnpm run typecheck && pnpm run hygiene` pass.

### Task 2: Transcript projection (pure module)

**Files:**
- Create: `packages/tui/tui/src/projection/*.ts` (append-origin rebuild, markdown/code blocks, plan, token totals, compaction marker)
- Create: `packages/tui/tui/tests/projection/*.spec.ts`

**Steps:**
1. Port the archived projection against today's `SessionEventMap`; feed it the append-only log (`seq = log length` contract); streaming `assistant/chunk` events coalesce into the open message.
2. Tool cards derive exclusively from `presentCall`/`presentResult` views; add the synthetic-tool invariant test (a `diff` card renders as a diff with no renderer change).
3. Assert replay equality: same event sequence → identical view model, live and resumed.

**Verify:** `pnpm vitest run packages/tui` passes including the synthetic-tool invariant and replay-equality tests.

### Task 3: Renderer port — transcript, cards, caches, timing

**Files:**
- Create: `packages/tui/tui/src/components/*.ts` (transcript, tool cards, dialogs, theme, text)
- Create: `packages/tui/tui/src/chat/timing.ts` (shared step-timing tracker)
- Create: `packages/tui/tui/tests/transcript-card-cache.spec.ts`, `timing-tracker.spec.ts`

**Steps:**
1. Port card components with width-keyed line caches; every state mutator drops the cache (ported cache tests pin the contract).
2. Port `StepTimingTracker` (O(events) shared pass); footers never replay the log.
3. Port C0/C1 display sanitization and the 16-color palette with `color: false`.

**Verify:** focused specs pass; a keystroke-echo micro-benchmark on a synthetic 1.8k-card fixture stays in the low tens of milliseconds.

### Task 4: Interaction adapters — approval, questions, commands

**Files:**
- Create: `packages/tui/tui/src/chat/questions.ts`, approval dialog adapter, command surface
- Create: `packages/bundle/tui/src/index.ts` — register the adapters on `ctx.approval`, `ctx.userQuestions`, `ctx.commands`, `ctx.permissionPresets`
- Create: PTY harness (`tests/pty-harness.ts`) + scripted-LLM fixtures (`tests/fixtures/`)

**Steps:**
1. Approval requests surface as a keyboard dialog; the decision routes through `ctx.approval` and lands in the session log.
2. Queued questions render the bottom-left question panel (numbered options, batch progress); answers go through the existing services.
3. Slash commands dispatch through `ctx.commands` without a model turn; `/exit` cancels an active turn, waits for idle, restores the terminal via `ctx.appExit`.

**Verify:** PTY-driven specs assert the dialog → decision → logged outcome path and the command paths, keyless.

### Task 5: Session identity — resume, model selector, status

**Files:**
- Create: `packages/tui/tui/src/chat/resume.ts`, `model-command.ts`, `tokens.ts`
- Modify: `packages/bundle/tui/cordis.patch.yml` — wire the resume startup provider

**Steps:**
1. `--resume <session>` / `--session <id>` seed the pre-created agent; the transcript rebuilds from the log before the editor unlocks.
2. `/model` renders the advisory `ctx.llm` catalog as a filterable selector; agent-scoped waterfalls snapshot the provider/model/reasoning-effort target per step.
3. `/status` folds lifecycle counts, usage buckets, KV-cache rate, and `tokenMeter` context occupancy from the log.

**Verify:** keyless resume snapshot asserts rendered-transcript == live-view; `/status` output pinned by a snapshot.

### Task 6: Snapshot suite and performance budget

**Files:**
- Create: `packages/tui/tui/tests/tui.snapshot.ts` + `tests/snapshots/**` expected outputs
- Create: recorded long-session fixture manifest

**Steps:**
1. Record terminal-state snapshots (scripted LLM, macOS/Linux-safe fixtures); refresh is the sole golden writer; missing replay golden fails with the regeneration command.
2. Record the long-session fixture (target scale: ≥100k events); pin the latency budget as an assertion, not a benchmark footnote.

**Verify:** `pnpm run test:snapshot -t tui` replays keyless in CI; the latency assertion passes locally.

### Task 7: Docs, gates, and platform matrix

**Files:**
- Modify: `packages/tui/tui/README.md` (+zh) — configuration, commands, model-visible effects, limitations
- Modify: `docs/architecture.md` extension table row for the terminal front door (if the composition adds one)
- Modify: `packages/bundle/tui/README.md` (+zh) — composition description

**Steps:**
1. Fill bilingual READMEs; add both packages to the Model Experience / limitations gates' expectations.
2. Run the full pre-push check set: `pnpm run typecheck && pnpm run lint && pnpm run test && pnpm run test:snapshot && pnpm run build && pnpm run hygiene && pnpm run doc-sync`.
3. Windows: run `pnpm run check:windows-wine` or document the limitation in the package README.

**Verify:** all gates green; the proposal note moves `proposed/` → `implemented/` with the format-prescribed rewrite in the same PR.
