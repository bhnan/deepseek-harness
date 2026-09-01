# Composition Book Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use `superpowers:executing-plans` to implement this plan task-by-task.

**Goal:** Make every manual holding and strategy simulation use one auditable composition book, expose controlled creation through DSH, and document exactly when agents should use each trading tool.

**Architecture:** `pipeline/portfolio_book.py` owns portfolio state, pricing, transactions, and net-value history. The pipeline and CLI are adapters around that module; the DSH plugin delegates to CLI commands, while the dashboard reads only composition-book files. Each strategy signal queues a T+1 order, and settlement fills it from the execution day's opening price.

**Tech Stack:** Python 3.12, pandas, jsonschema, Python unittest, Node built-in test runner, DSH `defineTool`, CommonJS dashboard host, Markdown Skill documentation.

---

### Task 1: Define and test the composition-book lifecycle

**Files:**
- Create: `pipeline/portfolio_book.py`
- Create: `tests/test_portfolio_book.py`
- Modify: `pipeline/io.py` only if a reusable atomic JSON writer is needed

**Step 1: Write the failing lifecycle tests**

Use a temporary data root and a fake market adapter. Cover manual initialization:

```python
book = PortfolioBook(data_root=tmp_path, market=FakeMarket(...))
book.create_manual(
    composition_id="holdings",
    name="持仓股",
    positions=[
        {"symbol": "sh601398", "quantity": 300},
        {"symbol": "sz002074", "quantity": 100},
        {"symbol": "sz002261", "quantity": 100},
    ],
    cost_date="2026-08-28",
)
state = book.read("holdings")
self.assertEqual(state["positions"][0]["quantity"], 300)
self.assertEqual(state["positions"][1]["cost_price"], 27.24)
```

Add tests for a strategy order on 2026-08-27 becoming `pending` with execution date 2026-08-28; T+1 `今开` as cost; 1,000,000 equal allocations rounded down to 100-share lots; residual cash; atomic failure on missing opening price or a one-lot overflow; idempotent duplicate calls; and one NAV row per market day.

**Step 2: Run the test to verify it fails**

Run:

```sh
/root/bhn/trading/.venv/bin/python -m unittest tests.test_portfolio_book
```

Expected: FAIL because `pipeline.portfolio_book` does not exist.

**Step 3: Implement the minimal book**

Implement this public surface:

```python
class PortfolioBook:
    def create_manual(self, *, composition_id, name, positions, cost_date) -> dict: ...
    def queue_strategy(self, *, strategy_id, signal_date, candidates, capital=1_000_000) -> dict: ...
    def settle(self, trading_date: str) -> list[dict]: ...
    def mark_to_market(self, trading_date: str) -> list[dict]: ...
    def read(self, composition_id: str) -> dict: ...
```

Persist one file per composition at `data/portfolio/compositions/<id>.json`. Each file has `definition`, `pending_order`, `positions`, `cash`, `transactions`, and `nav_history`. Validate serializability before an atomic `os.replace`.

Use `floor(target_notional / open_price / 100) * 100`; do not use `max(lot_size, ...)`. On a failed batch, leave the previous file unchanged.

**Step 4: Run the lifecycle test to verify it passes**

Run:

```sh
/root/bhn/trading/.venv/bin/python -m unittest tests.test_portfolio_book
```

Expected: PASS.

**Step 5: Commit**

```sh
git add pipeline/portfolio_book.py pipeline/io.py tests/test_portfolio_book.py
git commit -m "feat(portfolio): add canonical composition book"
```

### Task 2: Add controlled CLI creation adapters

**Files:**
- Create: `tools/portfolio.py`
- Modify: `tools/cli.py`
- Modify: `tools/README.md`
- Create: `tests/test_tools_portfolio.py`

**Step 1: Write the failing CLI tests**

Exercise the two new command paths:

```python
manual = dispatch(parser.parse_args([
    "portfolio-create", "--request",
    '{"id":"holdings","name":"持仓股","cost_date":"2026-08-28",'
    '"positions":[{"symbol":"sh601398","quantity":300}]}',
]))
self.assertEqual(manual["status"], "active")

strategy = dispatch(parser.parse_args([
    "portfolio-create-from-strategy",
    "--strategy-id", "factor-pe-ttm-value",
    "--signal-date", "2026-08-27",
]))
self.assertEqual(strategy["status"], "pending")
```

Assert the strategy command rejects a caller-supplied stock list and reads the archived signal snapshot itself.

**Step 2: Run the test to verify it fails**

Run:

```sh
/root/bhn/trading/.venv/bin/python -m unittest tests.test_tools_portfolio
```

Expected: FAIL because the subcommands are absent.

**Step 3: Implement the adapters**

Add:

```text
portfolio-create --request <JSON>
portfolio-create-from-strategy --strategy-id <id> --signal-date <YYYY-MM-DD>
```

`tools/portfolio.py` must normalize manual symbols with `tools.normalize.normalize`, load the signal snapshot for strategy creation, and delegate all pricing and calculations to `PortfolioBook`.

A strategy response must be structurally equivalent to:

```json
{
  "composition_id": "strategy:factor-pe-ttm-value",
  "status": "pending",
  "signal_date": "2026-08-27",
  "execution_date": "2026-08-28",
  "position_count": 10,
  "cash": 0
}
```

**Step 4: Run focused checks**

Run:

```sh
/root/bhn/trading/.venv/bin/python -m unittest tests.test_tools_portfolio tests.test_tools_dates
```

Expected: PASS.

**Step 5: Commit**

```sh
git add tools/portfolio.py tools/cli.py tools/README.md tests/test_tools_portfolio.py
git commit -m "feat(tools): create compositions through controlled commands"
```

### Task 3: Route daily signals through the composition book

**Files:**
- Modify: `pipeline/collect_signals.py:574-662`
- Modify: `scripts/run_daily_pipeline.py:29-62`
- Retire or delegate: `pipeline/track_portfolio.py`
- Create: `tests/test_strategy_composition_flow.py`

**Step 1: Write the failing flow tests**

Prove this lifecycle:

```text
2026-08-27 market -> collect signal -> one pending order
2026-08-28 market -> settle at open -> mark close -> one active portfolio
2026-08-31 market -> mark close -> exactly one additional NAV point
```

Assert repeated signal collection on one date creates neither a duplicate pending order nor duplicate transactions.

**Step 2: Run the test to verify it fails**

Run:

```sh
/root/bhn/trading/.venv/bin/python -m unittest tests.test_strategy_composition_flow
```

Expected: FAIL while `collect_signals` directly calls `track_portfolio.update`.

**Step 3: Implement the pipeline adapter**

Call `PortfolioBook.settle(day)` and `PortfolioBook.mark_to_market(day)` immediately after `run_market(day)`, because the market snapshot is the source for `今开` and close values.

Replace the direct `update_strategy_folio(...)` call with `PortfolioBook.queue_strategy(...)`. Signal output remains a candidate report and must not claim a pending order is held. Remove duplicate NAV math from `track_portfolio.py` or reduce it to adapters only.

**Step 4: Run flow checks**

Run:

```sh
/root/bhn/trading/.venv/bin/python -m unittest tests.test_strategy_composition_flow tests.test_portfolio_book
```

Expected: PASS.

**Step 5: Commit**

```sh
git add pipeline/collect_signals.py pipeline/track_portfolio.py scripts/run_daily_pipeline.py tests/test_strategy_composition_flow.py
git commit -m "feat(portfolio): settle strategy signals through composition book"
```

### Task 4: Read the composition book in the dashboard

**Files:**
- Modify: `/root/.dsh/plugins/trading-dashboard/src/route.js:227-270`
- Modify: `/root/.dsh/plugins/trading-dashboard/src/client/portfolio-detail-model.js`
- Modify: `/root/.dsh/plugins/trading-dashboard/src/client/app.jsx:501-535` only if field names need wiring
- Modify: `/root/.dsh/plugins/trading-dashboard/test/portfolio-catalog.test.cjs`
- Modify: `/root/.dsh/plugins/trading-dashboard/test/portfolio-detail-model.test.mjs`

**Step 1: Write the failing dashboard tests**

Create a temporary data root containing a manual and a strategy composition file:

```js
assert.deepEqual(catalog.compositions.map(({ id, type }) => [id, type]), [
  ["holdings", "holdings"],
  ["strategy:factor-pe-ttm-value", "simulation"],
])
assert.equal(rows[0].quantity, 300)
assert.equal(rows[0].costPrice, 7.86)
assert.equal(rows[0].currentPrice, 8.07)
```

Assert dated aggregate files and `watchlist.json` do not supply positions in the new catalog.

**Step 2: Run the tests to verify they fail**

Run:

```sh
cd /root/.dsh/plugins/trading-dashboard
node --test test/portfolio-catalog.test.cjs test/portfolio-detail-model.test.mjs
```

Expected: FAIL because the route still reads `watchlist.json` and strategy snapshots.

**Step 3: Implement the read projection**

Read only `data/portfolio/compositions/*.json`, normalize `definition.kind`, `positions`, and `nav_history`, and emit one catalog record per composition. Preserve the fixed ledger columns and only use quote lookup to fill a missing current price.

**Step 4: Run dashboard checks**

Run:

```sh
cd /root/.dsh/plugins/trading-dashboard
node --test test/portfolio-catalog.test.cjs test/portfolio-detail-model.test.mjs test/folio-composition-wiring.test.mjs
node build.mjs
node --check client.js
```

Expected: PASS.

**Step 5: Commit**

```sh
git add src/route.js src/client/portfolio-detail-model.js src/client/app.jsx test/portfolio-catalog.test.cjs test/portfolio-detail-model.test.mjs
git commit -m "feat(portfolio): render canonical composition book"
```

### Task 5: Version and register the DSH creation tools

**Files:**
- Create: `plugins/trading-tools/package.json`
- Create: `plugins/trading-tools/lib/index.js`
- Create: `plugins/trading-tools/test/commands.test.mjs`
- Modify deployed artifact: `/root/.dsh/plugins/trading-tools/lib/index.js`
- Modify: `/root/.dsh/plugins/trading-tools/package.json` for version and description consistency

**Step 1: Write the failing registration test**

Assert the command table registers `trading_create_composition` and `trading_create_composition_from_strategy`. Assert the second tool exposes only `strategy_id` and `signal_date`, then maps to a fixed CLI argv without shell interpolation.

**Step 2: Run the test to verify it fails**

Run:

```sh
node --test plugins/trading-tools/test/commands.test.mjs
```

Expected: FAIL because tracked plugin source and creation entries do not exist.

**Step 3: Implement the facade**

Track the plugin source in the trading repository. Add the two `COMMANDS` records to the existing `execFileSync` facade, preserve JSON output and timeouts, then copy the verified source into the installed DSH plugin.

Do not expose generic file-writing tools and do not accept arbitrary symbols in the strategy conversion tool.

**Step 4: Run source and deployed checks**

Run:

```sh
node --test plugins/trading-tools/test/commands.test.mjs
node --check plugins/trading-tools/lib/index.js
node --check /root/.dsh/plugins/trading-tools/lib/index.js
```

Expected: PASS.

**Step 5: Commit**

```sh
git add plugins/trading-tools
git commit -m "feat(trading-tools): add controlled composition creation"
```

### Task 6: Document tool choice in the Skill

**Files:**
- Modify: `.dsh/skills/trading-data-access/SKILL.md`
- Modify: `.dsh/skills/trading-data-access/COMMANDS.md`
- Modify: `.dsh/skills/trading-data-access/NOTES.md`
- Create: `.dsh/skills/trading-data-access/PORTFOLIOS.md`
- Create: `tests/test_trading_skill_guidance.py`

**Step 1: Write the failing documentation test**

Require every portfolio tool to have headings `适用场景`, `前置条件`, `输出`, and `不要使用于`.

**Step 2: Run the test to verify it fails**

Run:

```sh
/root/bhn/trading/.venv/bin/python -m unittest tests.test_trading_skill_guidance
```

Expected: FAIL because the current Skill calls the CLI read-only and does not cover creation tools.

**Step 3: Write the guide**

Add the decision table and complete flow:

```text
trading_signals(date)
  -> trading_create_composition_from_strategy(strategy_id, signal_date)
  -> pending: wait for T+1 market run
  -> active: use the trading dashboard to verify the ledger
```

Document manual initialization, strategy conversion, postconditions, and the rule that agents must not write composition JSON directly.

**Step 4: Run the documentation test**

Run:

```sh
/root/bhn/trading/.venv/bin/python -m unittest tests.test_trading_skill_guidance
```

Expected: PASS.

**Step 5: Commit**

```sh
git add .dsh/skills/trading-data-access tests/test_trading_skill_guidance.py
git commit -m "docs(skill): guide composition tools by scenario"
```

### Task 7: Initialize, deploy, and verify the live service

**Files:**
- Generated state: `data/portfolio/compositions/holdings.json`
- Generated state: `data/portfolio/compositions/strategy:*.json`
- Deployed plugin: `/root/.dsh/plugins/trading-tools`
- Deployed dashboard profile: `/root/.dsh/profiles/web/node_modules/@bhn/trading-dashboard`

**Step 1: Validate live inputs**

Use dry validation against 2026-08-28 prices and existing signal snapshots. Confirm manual quantities 300, 100, and 100, and 1,000,000 capital for each simulation.

**Step 2: Initialize the book**

Create the manual holding composition with the explicit cost date. Convert existing strategy signals through the strategy tool so execution dates and transaction prices are derived rather than hand-entered.

**Step 3: Deploy checked artifacts**

Copy the tracked `trading-tools` source into the installed plugin directory. Build the dashboard, copy its checked client artifact and dependencies into the active web profile, and do not change credentials or unrelated profile entries.

**Step 4: Restart and verify**

Run:

```sh
systemctl restart dsh-web.service
systemctl is-active dsh-web.service
curl -fsS http://127.0.0.1:3080/api/trading/portfolio/list.json
```

Require the API to return the manual composition plus one record per strategy and require no plugin-load errors.

**Step 5: Final verification**

Run:

```sh
git diff --check
/root/bhn/trading/.venv/bin/python -m unittest tests.test_portfolio_book tests.test_tools_portfolio tests.test_strategy_composition_flow tests.test_trading_skill_guidance
cd /root/.dsh/plugins/trading-dashboard && node --test test/portfolio-catalog.test.cjs test/portfolio-detail-model.test.mjs test/folio-composition-wiring.test.mjs
```

Expected: all selected checks PASS. Commit source files in their owning repositories; generated state remains outside source commits.
