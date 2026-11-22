#!/usr/bin/env node
/**
 * Story 1.4 gate: the above-fold font payload must stay within 45 KB
 * compressed. WOFF2 is already compressed, so the byte size on disk is the
 * transfer size.
 *
 * Runs as part of `pnpm --filter web lint` (and therefore CI).
 */
import { readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const appRoot = fileURLToPath(new URL("..", import.meta.url));
const fontDirectory = join(appRoot, "public", "fonts");
const BUDGET_BYTES = 45 * 1024;
const PRELOAD_SET = [
  "noto-naskh-arabic-700.woff2",
  "noto-sans-arabic-600.woff2",
];
const SWAP_SET = [
  "noto-naskh-arabic-400.woff2",
  "noto-sans-arabic-400.woff2",
];

let total = 0;
for (const file of [...PRELOAD_SET, ...SWAP_SET]) {
  const path = join(fontDirectory, file);
  let bytes;
  try {
    bytes = statSync(path).size;
  } catch {
    console.error(`Missing font asset: public/fonts/${file}`);
    process.exit(1);
  }
  const signature = readFileSync(path).subarray(0, 4).toString("latin1");
  if (signature !== "wOF2") {
    console.error(`public/fonts/${file} is not a WOFF2 file (got ${signature})`);
    process.exit(1);
  }
  if (PRELOAD_SET.includes(file)) total += bytes;
}

if (total > BUDGET_BYTES) {
  console.error(
    `Above-fold font payload is ${total.toLocaleString()} B (${(total / 1024).toFixed(1)} KB), over the 45 KB budget.`,
  );
  console.error(
    "Trim the preload set or re-baseline the sub-budget in the story record — never quietly exceed it.",
  );
  process.exit(1);
}

console.log(
  `Font preload payload: ${total.toLocaleString()} B (${(total / 1024).toFixed(1)} KB) of 45 KB — OK`,
);
