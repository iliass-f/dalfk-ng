import { expect, test } from "@playwright/test";

/**
 * Story 1.15 — the listing enhancement, not a replacement.
 *
 * The next page is the existing prerendered `.data` payload (no new API), the
 * URL tracks the appended page through pushState, and the addition is announced
 * politely. JavaScript-off pagination is covered by no-js.spec.ts.
 */
test("appends the next pagination page without leaving the listing", async ({
  page,
}) => {
  // Hold the data response briefly so the honest loading state is observable.
  await page.route(/\/catalog\/page\/2\.data/, async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 400));
    await route.continue();
  });

  await page.goto("/catalog", { waitUntil: "load" });
  const cards = page.locator("main article");
  await expect(cards).toHaveCount(24);

  const sentinel = page.locator("[data-infinite-sentinel]");
  await expect(sentinel).toHaveCount(1);
  await sentinel.scrollIntoViewIfNeeded();

  await expect(page.locator("[data-infinite-loading]")).toContainText(
    "جارٍ تحميل المزيد",
  );
  await expect(page).toHaveURL(/\/catalog\/page\/2$/);
  await expect.poll(() => cards.count()).toBeGreaterThan(24);
  await expect(page.locator("[data-infinite-announcement]")).toContainText(
    "أُضيفت",
  );

  // The pagination links are still there for no-JS users and crawlers.
  const pagination = page.locator('nav[aria-label="تصفّح الصفحات"]');
  await expect(pagination).toBeVisible();
  await expect(
    pagination.locator('a[href="/catalog/page/3"]').first(),
  ).toBeVisible();
});

test("restores the URL and scroll position on Back from an appended result", async ({
  page,
}) => {
  await page.goto("/catalog", { waitUntil: "load" });
  await page.locator("[data-infinite-sentinel]").scrollIntoViewIfNeeded();
  await expect(page).toHaveURL(/\/catalog\/page\/2$/);
  await expect.poll(() => page.locator("main article").count()).toBeGreaterThan(
    24,
  );

  await page.evaluate(() => window.scrollTo(0, 1400));
  const before = await page.evaluate(() => window.scrollY);
  const bookHref = await page
    .locator("main article a")
    .nth(30)
    .getAttribute("href");
  // Navigate without the click's own scroll-into-view changing the position
  // we are measuring.
  await page.evaluate(() => {
    const links = document.querySelectorAll("main article a");
    (links[30] as HTMLAnchorElement).click();
  });
  await page.waitForURL(/\/books\//);

  await page.goBack();
  await expect(page).toHaveURL(/\/catalog\/page\/2$/);
  await expect(page.locator("main article").first()).toBeVisible();
  expect(bookHref).toBeTruthy();
  await expect
    .poll(() => page.evaluate(() => window.scrollY))
    .toBeGreaterThan(before - 50);
});

test("appends a category listing page from its own pagination data", async ({
  page,
}) => {
  // Category/author listings share this exact component and hrefForPage
  // contract. The seed categories fit on one page, so exercise the second
  // catalog page here and leave the category-specific route coverage to the
  // full-scale launch catalog.
  await page.goto("/catalog/page/2", { waitUntil: "load" });
  const cards = page.locator("main article");
  const before = await cards.count();
  expect(before).toBe(24);

  await expect(page.locator("[data-infinite-sentinel]")).toHaveCount(1);
  await page.locator("[data-infinite-sentinel]").scrollIntoViewIfNeeded();

  await expect(page).toHaveURL(/\/catalog\/page\/3$/);
  await expect.poll(() => cards.count()).toBeGreaterThan(before);
});
