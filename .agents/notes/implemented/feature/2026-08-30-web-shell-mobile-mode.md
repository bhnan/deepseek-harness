# Agent Note: Web shell mobile mode

Status: implemented

English | [中文](2026-08-30-web-shell-mobile-mode.zh.md)

## Problem

The web shell is desktop-only geometry. The three-column AppFrame's narrow-viewport behavior (below `SIDEBAR_AUTO_COLLAPSE`, 1024px) auto-collapses the sidebar but still renders the concession chain's final fallback — a squeezed center: on phone-sized viewports (375–430px) the conversation column drops to roughly 320–370px beside the permanent 56px rail, drag handles remain pointer-only, and an open details column squeezes the conversation further. The shell is the one surface every client plugin inherits, so its phone behavior bounds the whole web GUI's mobile usability.

## Decision

`ui-layout` renders a mobile mode below `MOBILE_MAX_VIEWPORT` — a derived constant in `columns.ts` equal to `SIDEBAR_COLLAPSED + CENTER_MIN` (696px), the exact width where the collapsed rail plus the center floor stop fitting, so the concession chain's squeezed-center fallback never renders on purpose.

In mobile mode the grid keeps only the collapsed-rail track (`56px 1fr 0px`; `0px 1fr 0px` while the drawer is open). An open sidebar lifts to a fixed overlay drawer clamped to the viewport minus a 24px gutter, over a fixed backdrop whose tap closes it through the existing narrow toggle (`toggleSidebar` flips `narrowExpanded`, stores.ts). Open details lifts to a fixed full-screen overlay. The drag handles do not render. The details open/closed decision reads the layout PREFERENCE rather than the solved width — the solver auto-closes details in the squeeze, so its solved width must not gate the mobile overlay. The sidebar slot's owner params report the drawer's clamped width while it is open, so the sidebar component renders against its real rendered geometry.

Layering stays intact: drawer and overlays z-stack under the shell overlay layer (z 20) so dialogs keep priority; the drawer scrim reuses the Modal mask tokens (`--dsw-alias-bg-mask-1`, `--dsw-mask-blur`) and carries `--dsw-shadow-lv2`. The frame carries `data-mobile` as the machine-readable mode marker for overlay-based plugins. The store, `ctx.layout` face, and slot contracts are unchanged — the drawer rides the existing narrow-viewport toggle semantics, and wide viewports (≥ 696px) render exactly as before.

## Verification

`packages/client/ui-layout/tests/columns.client.spec.ts` pins the derived breakpoint against its two constituent constants. `app-frame.client.spec.tsx` gains a mobile-mode describe: rail-only mount below the breakpoint, wide layout at the breakpoint width, drawer open/close through the backdrop tap, drawer width clamped to the viewport minus the gutter (with the slot width param following), full-screen details overlay open/close, and mode switching through a live viewport resize. `pnpm run test:gui` is green; the per-file 100% coverage gate covers the new branches (the repo `test:coverage` run is the recorded gate).

## Alternatives considered

- **Hide the collapsed rail on phones and hang the trigger off the conversation header** — rejected for this change: the rail is the only open affordance the shell owns today, and moving it would couple `ui-layout` to conversation-header slots. Keeping the rail preserves every existing entry point, including sidebar-footer registrations such as the trading dashboard's button.
- **Treat the concession chain's squeezed-center fallback as the mobile layout** — rejected: a ~320px conversation column with tables and code blocks beside a permanent rail is the problem being fixed, not a layout.
- **A separate mobile client composition** — rejected: the shell adaptation rides the existing composition; per-module content (tables, charts, dashboards) remains each module's own responsibility, and overlay-based plugins keep their own mounts.

## Consequences

- Phone-sized viewports get a usable shell: full-width conversation, drawer navigation, full-screen details, no dead drag strips.
- Overlay-based client plugins that manipulate the frame's grid layout (the trading dashboard's layout surgery) keep working, but must not assume the wide template; `data-mobile` is the marker to branch on.
- Desktop behavior is unchanged at ≥ 696px; all pre-existing geometry contracts (concession chain, drag clamps, auto-collapse at 1024px) hold inside the wide mode.
- Shell-external mobile work stays open: per-module touch targets and hover fallbacks, virtual-keyboard handling in the composer, and a possible rail-free phone layout with a header trigger are deferred and tracked in the package README's limitations.
