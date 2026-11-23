#!/usr/bin/env node
/**
 * Story 1.12 — the real-stack hydration probe.
 *
 * The Story-1.11 Playwright gates serve the prerendered volume directly, so
 * they never see Caddy's security headers. This probe talks to the dev/
 * production-shaped stack *through Caddy*, proving the amended CSP lets React
 * Router's inline hydration scripts run:
 *
 *   1. `/search/?q=القانون` hydrates and renders book-result links (> 0).
 *   2. The header menu (search disclosure) toggles and lands focus in the field.
 *   3. A book page's jacket overlay opens and shows the back cover.
 *   4. `/admin/login` loads under the same policy (sign-in is exercised when
 *      credentials are provided).
 *   5. The console + `securitypolicyviolation` events record zero CSP errors.
 *
 * Usage:
 *   DALFK_PROBE_BASE_URL=https://localhost:8443 node scripts/hydration-probe.mjs
 *   node scripts/hydration-probe.mjs --base-url https://localhost:8443 --json out.json
 *   node scripts/hydration-probe.mjs --book /books/code-civil-marocain-2024
 *
 * Exit code is non-zero on the first failed assertion; the full console log is
 * printed then so a proxy regression is diagnosable from CI output.
 */
import assert from "node:assert/strict";
import { writeFile } from "node:fs/promises";
import process from "node:process";

import { chromium } from "@playwright/test";

const CSP_VIOLATION_PATTERN =
  /content security policy|violates the following content security policy|refused to (load|execute|apply|connect)/i;

function parseArgs(argv) {
  const parsed = {};
  for (let index = 0; index < argv.length; index += 1) {
    const argument = argv[index];
    if (!argument.startsWith("--")) continue;
    const [name, inline] = argument.slice(2).split("=");
    parsed[name] = inline ?? argv[index + 1] ?? "true";
    if (inline === undefined) index += 1;
  }
  return parsed;
}

function endpoint(baseUrl, path) {
  return `${baseUrl}${path}`;
}

async function openBookWithJacket(page, baseUrl, candidates) {
  for (const candidate of candidates) {
    await page.goto(endpoint(baseUrl, candidate), { waitUntil: "load" });
    const trigger = page.locator('[data-fr2-field="cover"] button').first();
    if ((await trigger.count()) > 0) {
      return { book: candidate, trigger };
    }
  }
  return null;
}

async function probe(context, baseUrl, steps, cspViolations, consoleLog, options) {
  const page = await context.newPage();
  page.on("console", (message) => {
    const entry = {
      type: message.type(),
      text: message.text(),
      location: message.location(),
    };
    consoleLog.push(entry);
    if (CSP_VIOLATION_PATTERN.test(entry.text)) cspViolations.push(entry);
  });
  page.on("pageerror", (error) => {
    consoleLog.push({ type: "pageerror", text: error.message });
  });

  // Listen before navigation: CSP violations may be reported before the app's
  // own console handlers exist. sessionStorage carries the list across the
  // probe's navigations (a fresh document resets window globals).
  await page.addInitScript(() => {
    try {
      window.__cspViolations = JSON.parse(
        sessionStorage.getItem("__cspViolations") ?? "[]",
      );
    } catch {
      window.__cspViolations = [];
    }
    document.addEventListener("securitypolicyviolation", (event) => {
      window.__cspViolations.push({
        directive: event.violatedDirective,
        blockedURI: event.blockedURI,
        source: event.sourceFile,
        line: event.lineNumber,
      });
      try {
        sessionStorage.setItem(
          "__cspViolations",
          JSON.stringify(window.__cspViolations),
        );
      } catch {
        // A storage failure must not hide the violation from the console log.
      }
    });
  });

  const query = "القانون";
  await page.goto(endpoint(baseUrl, `/search/?q=${encodeURIComponent(query)}`), {
    waitUntil: "load",
  });
  await page.waitForFunction(
    () => document.querySelectorAll('main a[href^="/books/"]').length > 0,
    undefined,
    { timeout: 20_000 },
  );
  const resultLinks = await page.locator('main a[href^="/books/"]').count();
  assert.ok(
    resultLinks > 0,
    `search for «${query}» rendered no book links — hydration or the search client loader did not run`,
  );
  steps.push({ name: "search-results", bookLinks: resultLinks });

  // The header disclosure is the only menu surface the UX spec allows
  // (seal, search, cart, phone). It must toggle after hydration and land the
  // caret in the field.
  const menu = page.locator("header details").first();
  const summary = menu.locator("summary").first();
  if (await menu.evaluate((element) => element.open)) {
    await summary.click();
  }
  await summary.click();
  assert.equal(
    await menu.evaluate((element) => element.open),
    true,
    "the header menu did not open",
  );
  const searchInput = menu.locator('input[name="q"]');
  await searchInput.waitFor({ state: "visible" });
  assert.equal(
    await searchInput.evaluate((element) => document.activeElement === element),
    true,
    "opening the header menu did not focus the search field",
  );
  steps.push({ name: "header-menu", open: true, focused: true });
  await summary.click();

  const resultHrefs = await page
    .locator('main a[href^="/books/"]')
    .evaluateAll((links) => [...new Set(links.map((link) => link.getAttribute("href")))]);
  const candidates = [
    ...(options.book ? [options.book] : []),
    ...resultHrefs.slice(0, 8),
    "/books/code-civil-marocain-2024",
  ];
  const opened = await openBookWithJacket(page, baseUrl, candidates);
  if (!opened) {
    throw new Error(
      "no book with a jacket fixture was found. Run " +
        "`uv run --directory server python -m app.seed_demo_media` (or use the " +
        "legacy migrated catalog) before the probe, or pass --book <path>.",
    );
  }
  const selectedBook = opened.book;
  await opened.trigger.click();
  const dialog = page.locator('dialog[role="dialog"]');
  await dialog.waitFor({ state: "visible", timeout: 10_000 });

  const nextShot = dialog.getByRole("button", { name: "الصورة التالية" });
  await nextShot.click();
  const backCover = dialog.locator('img[alt*="الغلاف الخلفي"]');
  await backCover.waitFor({ state: "visible", timeout: 10_000 });
  const backLoaded = await backCover.evaluate(
    (image) => image.complete && image.naturalWidth > 0,
  );
  assert.ok(backLoaded, "the back-cover image did not load in the viewer");
  steps.push({
    name: "jacket-viewer",
    book: selectedBook,
    backCoverLoaded: true,
  });

  await page.keyboard.press("Escape");
  await dialog.waitFor({ state: "hidden", timeout: 10_000 });

  // The admin SPA is a second script surface behind the same policy. A full
  // sign-in needs real credentials; when supplied, navigate the roster too.
  await page.goto(endpoint(baseUrl, "/admin/login"), { waitUntil: "load" });
  await page.locator('main form').first().waitFor({ state: "visible" });
  const adminName = process.env.DALFK_PROBE_ADMIN_NAME;
  const adminCode = process.env.DALFK_PROBE_ADMIN_CODE;
  let adminSignedIn = false;
  if (adminName && adminCode) {
    await page.locator('input[name="account_name"]').fill(adminName);
    await page.locator('input[name="code"]').fill(adminCode);
    await page.locator('main form button[type="submit"]').first().click();
    await page.waitForURL(/\/admin\/books/, { timeout: 20_000 });
    await page.locator("main").waitFor({ state: "visible" });
    adminSignedIn = true;
  }
  steps.push({ name: "admin", loaded: true, signedIn: adminSignedIn });

  const cspEvents = await page.evaluate(() => {
    try {
      return JSON.parse(sessionStorage.getItem("__cspViolations") ?? "[]");
    } catch {
      return window.__cspViolations ?? [];
    }
  });
  await page.close();
  return cspEvents;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const baseUrl = (
    args["base-url"] ??
    process.env.DALFK_PROBE_BASE_URL ??
    "https://localhost:8443"
  ).replace(/\/+$/, "");
  const evidencePath = args.json ?? process.env.DALFK_PROBE_EVIDENCE;

  const consoleLog = [];
  const cspViolations = [];
  const steps = [];
  const browser = await chromium.launch({
    headless: true,
    executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE || undefined,
  });
  const context = await browser.newContext({
    baseURL: baseUrl,
    ignoreHTTPSErrors: true,
    viewport: { width: 390, height: 844 },
    locale: "ar-MA",
  });

  let failure = null;
  try {
    const events = await probe(context, baseUrl, steps, cspViolations, consoleLog, {
      book: args.book ?? process.env.DALFK_PROBE_BOOK,
    });
    cspViolations.push(...events);
    assert.equal(
      cspViolations.length,
      0,
      `CSP violations: ${JSON.stringify(cspViolations, null, 2)}`,
    );
  } catch (error) {
    failure = error;
  } finally {
    await context.close();
    await browser.close();
  }

  const report = {
    baseUrl,
    passed: failure === null,
    steps,
    cspViolations,
    consoleErrors: consoleLog.filter((entry) => entry.type === "error"),
    console: consoleLog,
  };
  if (evidencePath) {
    await writeFile(evidencePath, `${JSON.stringify(report, null, 2)}\n`, "utf8");
  }

  if (failure) {
    console.error(`hydration probe failed against ${baseUrl}`);
    console.error(failure instanceof Error ? failure.message : failure);
    console.error("console log:");
    console.error(JSON.stringify(consoleLog, null, 2));
    process.exitCode = 1;
    return;
  }

  console.log(`hydration probe passed against ${baseUrl}`);
  console.log(JSON.stringify({ steps, cspViolations: 0 }, null, 2));
}

await main();
