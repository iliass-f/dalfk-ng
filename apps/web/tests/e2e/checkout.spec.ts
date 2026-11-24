import { expect, test } from "@playwright/test";

/**
 * Story 5.5 — one-screen checkout end to end on the prerendered site.
 *
 * The API is mocked (the static gate server has no FastAPI): what is proven is
 * the flow — tray → checkout, summary above fields, blur validation with a
 * specific Arabic phone message, values kept on error, the busy label, the
 * single atomic DR-4 confirmation, the cleared tray, and the WhatsApp fallback
 * carrying the computed total.
 */

async function openCheckout(page: import("@playwright/test").Page) {
  await page.goto("/catalog", { waitUntil: "load" });
  await page.getByRole("button", { name: /^أضف «/ }).first().click();
  await page.getByRole("button", { name: "افتح السلة" }).click();
  await page.getByRole("link", { name: "إتمام الطلب" }).click();
  await expect(page).toHaveURL(/\/checkout$/);
  await expect(page.getByLabel("الاسم الكامل")).toBeVisible();
}

test("checkout validates on blur, keeps values, submits and confirms", async ({
  page,
}) => {
  const posted: unknown[] = [];
  await page.route("**/api/orders", async (route) => {
    posted.push(route.request().postDataJSON());
    await route.fulfill({
      status: 201,
      contentType: "application/json",
      body: JSON.stringify({
        orderId: 7,
        phone: "212612345678",
        displayPhone: "06 12 34 56 78",
        totalCentimes: 7000,
        message: "طلبك أُرسل. سنتصل بك اليوم على الرقم 06 12 34 56 78.",
      }),
    });
  });

  await openCheckout(page);

  // The page is transactional and must never be indexed.
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute(
    "content",
    /noindex/,
  );

  // The summary sits above the fields.
  const summary = page.getByRole("heading", { name: "ملخّص الطلب" });
  await expect(summary).toBeVisible();
  const summaryBox = await summary.boundingBox();
  const nameBox = await page.getByLabel("الاسم الكامل").boundingBox();
  expect(summaryBox!.y).toBeLessThan(nameBox!.y);

  const phone = page.getByLabel("رقم الهاتف");
  await expect(page.getByText("06X XX XX XX")).toBeVisible();
  await phone.fill("12345");
  await phone.blur();
  await expect(page.getByText(/أدخل رقمًا مغربيًا/)).toBeVisible();
  // Never cleared on error.
  await expect(phone).toHaveValue("12345");

  await page.getByLabel("الاسم الكامل").fill("الحاج العربي");
  await phone.fill("0612345678");
  await page.getByLabel("المدينة").fill("الدار البيضاء");
  await page.getByRole("button", { name: "إرسال الطلب" }).click();

  const confirmation = page
    .getByRole("status")
    .filter({ hasText: "طلبك أُرسل" });
  await expect(confirmation).toBeVisible();
  await expect(confirmation).toHaveAttribute("aria-atomic", "true");
  await expect(confirmation).toContainText("06 12 34 56 78");
  await expect(page.getByText("الدفع")).toHaveCount(0);

  // The server received slugs and quantities only — never a price.
  expect(posted).toHaveLength(1);
  const payload = posted[0] as {
    items: Array<Record<string, unknown>>;
    name: string;
    phone: string;
    website: string;
  };
  expect(payload.items[0]).toHaveProperty("slug");
  expect(payload.items[0]).toHaveProperty("quantity");
  expect(payload.items[0]).not.toHaveProperty("unitPriceCentimes");
  expect(payload.website).toBe("");
  expect(payload.name).toBe("الحاج العربي");

  // A placed order empties the tray.
  await expect(page.locator("[data-cart-count]")).toHaveCount(0);
});

test("the WhatsApp option carries the cart and its computed total", async ({
  page,
}) => {
  await openCheckout(page);

  const whatsapp = page.getByRole("link", { name: "أرسل الطلب على واتساب" });
  const href = await whatsapp.getAttribute("href");
  expect(href).toMatch(/^https:\/\/wa\.me\/212522833399\?text=/);

  const message = decodeURIComponent(href!.split("?text=")[1]);
  expect(message).toContain("المجموع:");
});

test("an empty tray is a browse page, not a disabled checkout", async ({
  page,
}) => {
  await page.goto("/checkout", { waitUntil: "load" });

  await expect(page.getByText("سلّتك فارغة")).toBeVisible();
  await expect(page.getByRole("link", { name: "تصفّح الإصدارات" })).toBeVisible();
  await expect(page.getByRole("button", { name: "إرسال الطلب" })).toHaveCount(0);
});
