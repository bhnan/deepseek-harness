import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import { fileURLToPath } from "node:url";

const sourcePath = fileURLToPath(new URL("../lib/index.js", import.meta.url));
const source = await readFile(sourcePath, "utf8");

test("registers the controlled manual composition creation tool", () => {
  assert.match(
    source,
    /cmd:\s*"portfolio-create",\s*tool:\s*"trading_create_composition"[\s\S]*?request:\s*P\("--request",\s*true/,
  );
  assert.match(source, /明确持仓/);
  assert.doesNotMatch(source, /cmd:\s*"portfolio-create"[\s\S]*?price:\s*P\(/);
});

test("registers strategy simulation creation with archived-signal-only inputs", () => {
  assert.match(
    source,
    /cmd:\s*"portfolio-create-from-strategy",\s*tool:\s*"trading_create_composition_from_strategy"[\s\S]*?strategy_id:\s*P\("--strategy-id",\s*true[\s\S]*?signal_date:\s*P\("--signal-date",\s*true/,
  );
  assert.match(source, /归档策略信号/);
  const strategyDefinition = source.match(
    /cmd:\s*"portfolio-create-from-strategy"[\s\S]*?(?=\n\s*},\n\s*{)/,
  )?.[0];
  assert.ok(strategyDefinition);
  assert.doesNotMatch(strategyDefinition, /symbols:\s*P\(/);
  assert.doesNotMatch(strategyDefinition, /weights:\s*P\(/);
});

test("keeps the command list explicit about controlled writes", () => {
  assert.match(source, /受控写入/);
});
