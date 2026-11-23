import { expect, test } from "@playwright/test";

import { bookPaths } from "./urls";

/**
 * NFR-16's launch evidence: the 100 most-visited seeded URLs must deliver the
 * complete book answer in the initial HTML. The catalog has fewer than 100
 * book pages today; all 62 are crawled.
 */
const books = bookPaths(100);

test.describe("no-JavaScript crawl", () => {
  test("the crawl set is non-empty and bounded at 100", () => {
    expect(books.length).toBeGreaterThan(0);
    expect(books.length).toBeLessThanOrEqual(100);
  });

  test("the search form submits without JavaScript", async ({ page }) => {
    await page.goto("/search", { waitUntil: "domcontentloaded" });
    const input = page.locator("#search-page-q");
    await expect(input).toHaveAttribute("name", "q");
    await input.fill("القانون");
    await input.press("Enter");
    await expect(page).toHaveURL(/\/search\?q=/);
  });

  test("the catalog keeps complete pagination without JavaScript", async ({
    page,
  }) => {
    await page.goto("/catalog", { waitUntil: "domcontentloaded" });

    const pagination = page.locator('nav[aria-label="تصفّح الصفحات"]');
    await expect(pagination).toBeVisible();
    await expect(pagination.locator('a[rel="next"]')).toHaveAttribute(
      "href",
      "/catalog/page/2",
    );
    await expect(pagination.locator('a[href="/catalog/page/3"]')).toHaveCount(1);
    await expect(page.locator("main article")).toHaveCount(24);
  });

  test("the About page is complete without JavaScript", async ({ page }) => {
    await page.goto("/about", { waitUntil: "domcontentloaded" });

    const heading = page.locator("main h1");
    await expect(heading).toHaveText("عن دار الآفاق المغربية");
    for (const section of ["رؤيتنا", "رسالتنا", "خدماتنا", "قيمنا"]) {
      await expect(
        page.getByRole("heading", { level: 2, name: section }),
      ).toBeVisible();
    }
    await expect(page.locator("main")).toContainText("تأسست عام 1990");
    await expect(
      page.locator('main img[alt="كتب دار الآفاق المغربية"]'),
    ).toHaveAttribute("src", /^\/media\/brand\/about-books\.[0-9a-f]{16}\.webp$/);

    // The nav and footer keep the page one tap from the rest of the site.
    await expect(
      page.locator('header nav a[href="/about"]'),
    ).toHaveAttribute("href", "/about");
    await expect(
      page.locator('footer nav a[href="/about"]'),
    ).toHaveAttribute("href", "/about");
  });

  for (const path of books) {
    test(`complete HTML: ${path}`, async ({ page }) => {
      await page.goto(path, { waitUntil: "domcontentloaded" });

      const title = page.locator('h1[data-fr2-field="title"]');
      await expect(title).toBeVisible();
      await expect(title).not.toBeEmpty();

      const cover = page.locator('[data-fr2-field="cover"]');
      await expect(cover).toBeVisible();
      const hasImage = (await cover.locator("img").count()) === 1;
      const hasPlaceholder = (await cover.locator('[role="img"]').count()) === 1;
      expect(hasImage || hasPlaceholder).toBe(true);

      await expect(page.locator('[data-fr2-field="stock"]')).not.toBeEmpty();
      await expect(page.locator('[data-fr2-field="edition"]')).not.toBeEmpty();
      await expect(page.locator('[data-fr2-field="print-date"]')).not.toBeEmpty();
      await expect(page.locator('[data-fr2-field="price"]')).not.toBeEmpty();
      await expect(page.locator('[data-fr2-field="authors"]')).not.toBeEmpty();

      // The order path is real anchors/buttons in the HTML, not a JS-only
      // affordance.
      const order = page.locator('[data-fr2-field="order"]');
      await expect(order.locator('a[href^="tel:"]').first()).toHaveCount(1);
    });
  }
});
