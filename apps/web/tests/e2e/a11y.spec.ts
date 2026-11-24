import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

import { seedCart } from "./cart-seed";
import { publicHtmlPaths } from "./urls";

/**
 * NFR-14's automated gate: every public route gets an axe-core pass on the
 * WCAG 2.1 AA tag set. Critical violations fail the build; the full violation
 * list is attached to the report for triage.
 *
 * Story 5.10 extends the sweep to the R2 routes. The Gulf page arrives through
 * the sitemap; `/checkout` is deliberately not in the sitemap (noindex), so it
 * is listed explicitly in both of its honest states.
 */
const paths = publicHtmlPaths();

async function expectNoCriticalViolations(page: import("@playwright/test").Page) {
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();

  const critical = results.violations.filter(
    (violation) => violation.impact === "critical",
  );
  if (critical.length > 0) {
    console.error(
      JSON.stringify(
        critical.map((violation) => ({
          id: violation.id,
          help: violation.help,
          nodes: violation.nodes.map((node) => node.target),
        })),
        null,
        2,
      ),
    );
  }
  expect(critical).toEqual([]);
}

for (const path of paths) {
  test(`axe: ${path}`, async ({ page }) => {
    await page.goto(path, { waitUntil: "load" });
    await expect(page.locator("main")).toBeVisible();
    await expectNoCriticalViolations(page);
  });
}

test("axe: /checkout (empty tray)", async ({ page }) => {
  await page.goto("/checkout", { waitUntil: "load" });

  await expect(page.getByText("سلّتك فارغة")).toBeVisible();

  await expectNoCriticalViolations(page);
});

test("axe: /checkout (filled tray, the real form)", async ({ page }) => {
  await seedCart(page);
  await page.goto("/checkout", { waitUntil: "load" });

  await expect(page.getByLabel("الاسم الكامل")).toBeVisible();
  await expect(page.getByRole("button", { name: "إرسال الطلب" })).toBeVisible();

  await expectNoCriticalViolations(page);
});
