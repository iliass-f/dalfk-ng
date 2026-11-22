#!/usr/bin/env node
/**
 * Story 1.4 design-system contracts, enforced as a blocking CI check.
 *
 *  1. No hard-coded colours in component or app source — tokens only.
 *  2. No inline Arabic literals in component TSX — copy lives in strings.ts
 *     (NFR-18).
 *  3. No physical-direction Tailwind utilities — logical properties only.
 *  4. Every Phase 1 component directory carries a co-located strings.ts.
 *
 * Run with `pnpm --filter @dalfk/ui lint` (also runs from the repo root lint).
 */
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";

const packageRoot = fileURLToPath(new URL("..", import.meta.url));
const repoRoot = join(packageRoot, "..", "..");

const componentRoot = join(packageRoot, "src", "components");
const sourceRoots = [
  join(packageRoot, "src"),
  join(repoRoot, "apps", "web", "app"),
  join(repoRoot, "apps", "admin", "src"),
];

const PHASE_ONE_COMPONENTS = [
  "RecordBlock",
  "StockChip",
  "AttributionLine",
  "PriceTag",
  "Seal",
  "EditionPassport",
  "BookCard",
  "ThumbBar",
];

const ARABIC = /[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]/;
const HEX_COLOUR = /#[0-9a-fA-F]{3,8}\b/;
/** `ml-4`, `pr-2`, `left-0`, `border-r-2`, `rounded-l-md` … */
const PHYSICAL_VALUE_UTILITY =
  /(?<![\w-])(?:ml|mr|pl|pr|left|right|border-l|border-r|rounded-l|rounded-r|rounded-tl|rounded-tr|rounded-bl|rounded-br)-/;
/** Word-shaped utilities with no value suffix. */
const PHYSICAL_BARE_UTILITY =
  /(?<![\w-])(?:text-left|text-right|float-left|float-right)(?![\w-])/;

const SKIP_DIRS = new Set([
  "node_modules",
  "dist",
  "build",
  ".react-router",
  "coverage",
  ".vite",
  "public",
]);

const failures = [];

function walk(directory, visit) {
  let entries;
  try {
    entries = readdirSync(directory, { withFileTypes: true });
  } catch {
    return;
  }
  for (const entry of entries) {
    if (entry.isDirectory()) {
      if (SKIP_DIRS.has(entry.name)) continue;
      walk(join(directory, entry.name), visit);
    } else if (entry.isFile()) {
      visit(join(directory, entry.name));
    }
  }
}

function isTestFile(file) {
  return /\.(test|spec)\.[cm]?[jt]sx?$/.test(file) || file.includes("tests");
}

function isSource(file) {
  return /\.(ts|tsx)$/.test(file) && !isTestFile(file);
}

function report(file, rule, detail) {
  const display = relative(repoRoot, file);
  failures.push(`${display}: ${rule} — ${detail}`);
}

// ── Rule 1: tokens only, no hex literals ────────────────────────────────────
for (const root of [componentRoot, join(repoRoot, "apps", "web", "app"), join(repoRoot, "apps", "admin", "src")]) {
  walk(root, (file) => {
    if (!isSource(file)) return;
    const source = readFileSync(file, "utf8");
    const match = source.match(HEX_COLOUR);
    if (match) {
      report(
        file,
        "design-tokens",
        `hard-coded colour ${match[0]}; read a token from packages/ui/src/tokens/theme.css`,
      );
    }
  });
}

// ── Rule 2: Arabic component copy lives in strings.ts ──────────────────────
walk(componentRoot, (file) => {
  if (!file.endsWith(".tsx") || isTestFile(file)) return;
  const source = readFileSync(file, "utf8");
  const lines = source.split("\n");
  let inBlockComment = false;
  lines.forEach((line, index) => {
    const trimmed = line.trim();
    // Documentation may cite the Arabic copy it describes; only literals fail.
    if (inBlockComment) {
      if (trimmed.includes("*/")) inBlockComment = false;
      return;
    }
    if (trimmed.startsWith("/*")) {
      if (!trimmed.includes("*/")) inBlockComment = true;
      return;
    }
    if (trimmed.startsWith("//") || trimmed.startsWith("{/*")) return;

    if (ARABIC.test(line)) {
      report(
        file,
        "nfr-18-strings",
        `inline Arabic literal on line ${index + 1}; move it to the co-located strings.ts`,
      );
    }
  });
});

// ── Rule 3: logical properties only ────────────────────────────────────────
for (const root of sourceRoots) {
  walk(root, (file) => {
    if (!isSource(file)) return;
    const source = readFileSync(file, "utf8");
    const lines = source.split("\n");
    lines.forEach((line, index) => {
      if (
        PHYSICAL_VALUE_UTILITY.test(line) ||
        PHYSICAL_BARE_UTILITY.test(line)
      ) {
        report(
          file,
          "rtl-logical-properties",
          `physical-direction utility on line ${index + 1}; use ms-/me-/ps-/pe-/start-/end-`,
        );
      }
    });
  });
}

// ── Rule 4: the Phase 1 kit is complete and every part has strings ─────────
for (const component of PHASE_ONE_COMPONENTS) {
  const directory = join(componentRoot, component);
  if (!existsSync(directory)) {
    failures.push(
      `packages/ui/src/components/${component}: missing component directory`,
    );
    continue;
  }
  const strings = join(directory, "strings.ts");
  if (!existsSync(strings)) {
    failures.push(
      `packages/ui/src/components/${component}/strings.ts: missing Arabic string table`,
    );
    continue;
  }
  const table = readFileSync(strings, "utf8");
  if (!/export\s+const\s+\w+Strings/.test(table)) {
    failures.push(
      `packages/ui/src/components/${component}/strings.ts: must export a named *Strings table`,
    );
  }
}

if (failures.length > 0) {
  console.error("UI contract check failed:\n");
  for (const failure of failures) console.error(`  • ${failure}`);
  console.error(
    `\n${failures.length} violation(s). See packages/ui/scripts/check-ui-contracts.mjs.`,
  );
  process.exit(1);
}

console.log("UI contracts: tokens-only, strings tables, logical properties — OK");
