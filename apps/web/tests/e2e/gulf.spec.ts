import { expect, test } from "@playwright/test";

/**
 * Story 5.8 — the Gulf welcome mat end to end.
 *
 * The page is prerendered and complete; the contact links work as real links,
 * and tapping one sends the single fire-and-forget `contact_tap` event that
 * SC-12 measures (no third-party tracker).
 */
test("the Gulf page explains ordering and counts a WhatsApp contact tap", async ({
  page,
}) => {
  const taps: unknown[] = [];
  await page.route("**/api/analytics/contact-tap", async (route) => {
    taps.push(route.request().postDataJSON());
    await route.fulfill({ status: 204, body: "" });
  });
  // Keep the tap's default navigation local instead of leaving to WhatsApp.
  await page.route("https://wa.me/**", async (route) => {
    await route.fulfill({ status: 200, contentType: "text/html", body: "<p>wa</p>" });
  });

  await page.goto("/pages/gulf", { waitUntil: "load" });

  await expect(page.locator("h1")).toContainText("الطلب من دول الخليج");
  await expect(page.getByText(/عرض سعر/)).toBeVisible();
  await expect(page.getByText(/تحويل بنكي/)).toBeVisible();
  const mail = page.getByRole("link", { name: /أرسل رسالة بريد/ });
  await expect(mail).toHaveAttribute("href", /^mailto:contact@daralafak\.com/);

  await page.getByRole("link", { name: /واتساب/ }).first().click();

  await expect.poll(() => taps.length).toBe(1);
  expect(taps[0]).toEqual({ channel: "whatsapp", page: "gulf" });
});

test("the Gulf page is linked from the public footer", async ({ page }) => {
  await page.goto("/catalog", { waitUntil: "load" });

  const link = page.locator('footer a[href="/pages/gulf"]');
  await expect(link).toBeVisible();
  await expect(link).toContainText("الطلب من دول الخليج");
});
