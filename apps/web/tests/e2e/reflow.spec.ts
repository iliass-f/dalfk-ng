import { expect, test } from "@playwright/test";

import { bookPaths, firstAuthorPath } from "./urls";

const book = bookPaths(1)[0];
const author = firstAuthorPath();

const pages = ["/", "/catalog", "/pages/gulf", book, author];

for (const path of pages) {
  test(`reflow at 320px: ${path}`, async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 640 });
    await page.goto(path, { waitUntil: "load" });

    const noHorizontalScroll = await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    );
    expect(noHorizontalScroll).toBe(true);
  });
}

test("meaning survives forced colors on a book page", async ({ page }) => {
  await page.emulateMedia({ forcedColors: "active" });
  await page.goto(book, { waitUntil: "load" });

  // Stock is never colour-only: its text remains in the forced palette.
  const stock = page.locator('[data-fr2-field="stock"]');
  await expect(stock).not.toBeEmpty();
  await expect(stock).toContainText(/متوفر|نفدت/);

  // The edition and price facts remain labelled text.
  await expect(page.locator('[data-fr2-field="edition"]')).not.toBeEmpty();
  await expect(page.locator('[data-fr2-field="price"]')).not.toBeEmpty();
});
