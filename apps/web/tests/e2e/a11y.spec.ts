import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

import { publicHtmlPaths } from "./urls";

/**
 * NFR-14's automated gate: every public route gets an axe-core pass on the
 * WCAG 2.1 AA tag set. Critical violations fail the build; the full violation
 * list is attached to the report for triage.
 */
const paths = publicHtmlPaths();

for (const path of paths) {
  test(`axe: ${path}`, async ({ page }) => {
    await page.goto(path, { waitUntil: "load" });
    await expect(page.locator("main")).toBeVisible();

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
  });
}
