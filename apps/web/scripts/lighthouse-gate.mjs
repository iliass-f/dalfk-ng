#!/usr/bin/env node
/**
 * Story 1.11 blocking performance budget (NFR-1/2/3).
 *
 * Audits the prerendered home, catalog, About page and ten book pages with
 * Lighthouse's mobile profile (simulated throttling, 360×640):
 *   - performance score ≥ 90
 *   - LCP ≤ 2.5 s
 *   - compressed first-view transfer ≤ 1 MB
 *
 * CI installs Chromium and points CHROME_PATH at it; locally any Chromium-family
 * browser works (e.g. Brave via CHROME_PATH). Not a production server — the
 * static gate server in serve-build.mjs serves the same build volume Caddy does.
 */
import { launch } from "chrome-launcher";
import lighthouse from "lighthouse";

import { bookPaths } from "./audit-urls.mjs";
import { startStaticServer } from "./serve-build.mjs";

const PORT = 4174;
const SCORE_FLOOR = 90;
const LCP_BUDGET_MS = 2500;
const BYTE_BUDGET = 1_000_000;

const limit = Number(process.env.LIGHTHOUSE_TARGET_LIMIT ?? 0);
const targets = [
  "/",
  "/catalog",
  "/about",
  "/pages/gulf",
  ...(await bookPaths(limit > 0 ? limit : 10)),
];

const { server } = await startStaticServer({ port: PORT });
const chrome = await launch({
  chromeFlags: ["--headless", "--no-sandbox", "--disable-gpu"],
});

const failures = [];
try {
  for (const path of targets) {
    const result = await lighthouse(`http://127.0.0.1:${PORT}${path}`, {
      port: chrome.port,
      output: "json",
      logLevel: "error",
      formFactor: "mobile",
      screenEmulation: {
        mobile: true,
        width: 360,
        height: 640,
        deviceScaleFactor: 2,
        disabled: false,
      },
      throttling: {
        rttMs: 150,
        throughputKbps: 1638.4,
        cpuSlowdownMultiplier: 4,
      },
    });

    if (!result) {
      failures.push(`${path}: lighthouse returned no result`);
      continue;
    }

    const score = Math.round(
      (result.lhr.categories.performance?.score ?? 0) * 100,
    );
    const lcp =
      result.lhr.audits["largest-contentful-paint"]?.numericValue ?? Infinity;
    const bytes = result.lhr.audits["total-byte-weight"]?.numericValue ?? Infinity;
    const line = `${path} — score ${score}, LCP ${Math.round(lcp)} ms, ${(bytes / 1000).toFixed(0)} kB`;
    console.log(line);

    if (score < SCORE_FLOOR) failures.push(`${path}: performance ${score} < ${SCORE_FLOOR}`);
    if (lcp > LCP_BUDGET_MS) failures.push(`${path}: LCP ${Math.round(lcp)} ms > ${LCP_BUDGET_MS}`);
    if (bytes > BYTE_BUDGET) failures.push(`${path}: ${(bytes / 1000).toFixed(0)} kB > 1000 kB`);
  }
} finally {
  await chrome.kill();
  await new Promise((resolve) => server.close(resolve));
}

if (failures.length > 0) {
  console.error("\nPerformance gate failed:");
  for (const failure of failures) console.error(`  • ${failure}`);
  process.exit(1);
}
console.log(`\nPerformance gate passed for ${targets.length} pages.`);
