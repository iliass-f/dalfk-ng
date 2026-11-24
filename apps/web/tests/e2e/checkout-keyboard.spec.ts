import { expect, test } from "@playwright/test";

import { seedCart } from "./cart-seed";

/**
 * Story 5.10 — the R2 keyboard pass, automated where a browser can prove it.
 *
 * The tab order follows the RTL reading order (summary link → name → phone →
 * city → note → submit), focus is visibly ringed, and a failed submit scrolls
 * to and focuses the first error. The real-device/VoiceOver halves are recorded
 * in docs/accessibility-release-checklist.md.
 */

const focusedName = (page: import("@playwright/test").Page) =>
  page.evaluate(
    () => (document.activeElement as HTMLElement | null)?.getAttribute("name"),
  );

test("the checkout form follows the RTL order with a visible focus ring", async ({
  page,
}) => {
  await seedCart(page);
  await page.goto("/checkout", { waitUntil: "load" });

  const first = page.getByRole("link", { name: "أرسل الطلب على واتساب" });
  await expect(first).toBeVisible();
  await first.focus();

  await page.keyboard.press("Tab");
  expect(await focusedName(page)).toBe("name");

  const ring = await page.evaluate(() => {
    const element = document.activeElement as HTMLElement | null;
    if (!element) return { width: "0px", style: "none" };
    const style = window.getComputedStyle(element);
    return { width: style.outlineWidth, style: style.outlineStyle };
  });
  expect(ring.style).not.toBe("none");
  expect(ring.width).not.toBe("0px");

  for (const field of ["phone", "city", "note"]) {
    await page.keyboard.press("Tab");
    expect(await focusedName(page)).toBe(field);
  }

  await page.keyboard.press("Tab");
  const submitText = await page.evaluate(
    () => (document.activeElement as HTMLElement | null)?.textContent,
  );
  expect(submitText).toContain("إرسال الطلب");
});

test("a failed submit moves focus to the first invalid field", async ({
  page,
}) => {
  await seedCart(page);
  await page.goto("/checkout", { waitUntil: "load" });

  await page.getByRole("button", { name: "إرسال الطلب" }).click();

  await expect(page.getByText("أدخل الاسم الكامل.")).toBeVisible();
  expect(await focusedName(page)).toBe("name");

  await page.getByLabel("الاسم الكامل").fill("الحاج العربي");
  await page.getByLabel("المدينة").fill("الدار البيضاء");
  const phoneField = page.getByLabel("رقم الهاتف");
  await phoneField.fill("12345");
  // Blurring first renders the error (validate on blur); the submit click then
  // lands on the button without a layout shift during mousedown.
  await phoneField.blur();
  await expect(page.getByText(/أدخل رقمًا مغربيًا/)).toBeVisible();
  await page.getByRole("button", { name: "إرسال الطلب" }).click();

  expect(await focusedName(page)).toBe("phone");
});
