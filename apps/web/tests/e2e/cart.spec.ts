import { expect, test } from "@playwright/test";

/**
 * Story 5.4 — the account-free cart end to end on the prerendered site.
 *
 * The badge counts via a polite live region, the tray docks as the UX drawer,
 * a reload proves localStorage persistence, and the empty state is honest
 * rather than a disabled checkout. No sign-in step exists anywhere in the flow.
 */
test("a book joins the tray, survives a reload, adjusts and removes", async ({
  page,
}) => {
  await page.goto("/catalog", { waitUntil: "load" });

  const add = page.getByRole("button", { name: /^أضف «/ }).first();
  await expect(add).toBeVisible();
  await add.click();

  const trigger = page.getByRole("button", { name: "افتح السلة" });
  await expect(trigger).toContainText("١");
  // The count change is announced, not just painted.
  await expect(page.locator('[role="status"]').first()).toContainText("السلة");

  await trigger.click();
  const sheet = page.getByRole("dialog");
  await expect(sheet).toBeVisible();
  await expect(sheet).toContainText("المجموع");
  await expect(sheet).toContainText("إتمام الطلب");
  await expect(sheet).toContainText("متابعة التصفّح");
  await expect(sheet).not.toContainText("تسجيل");

  // One line item, quantity ١; the stepper raises it without a reload.
  const increase = sheet.getByRole("button", { name: /^زد كمية/ }).first();
  await increase.click();
  await expect(sheet).toContainText("٢");

  await page.keyboard.press("Escape");
  await expect(sheet).toBeHidden();
  // Story 5.10: the tray restores focus to the trigger that opened it.
  await expect(page.getByRole("button", { name: "افتح السلة" })).toBeFocused();

  await page.reload({ waitUntil: "load" });
  await expect(page.getByRole("button", { name: "افتح السلة" })).toContainText(
    "٢",
  );

  await page.getByRole("button", { name: "افتح السلة" }).click();
  const reopened = page.getByRole("dialog");
  await expect(reopened).toContainText("٢");
  await reopened.getByRole("button", { name: /^احذف «/ }).first().click();
  await expect(reopened).toContainText("سلّتك فارغة");
  await expect(reopened.getByRole("link", { name: "تصفّح الإصدارات" })).toBeVisible();
});

test("desktop docks the tray as an inline-end side sheet", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/catalog", { waitUntil: "load" });

  const add = page.getByRole("button", { name: /^أضف «/ }).first();
  await add.click();
  await page.getByRole("button", { name: "افتح السلة" }).click();

  const sheet = page.getByRole("dialog");
  await expect(sheet).toBeVisible();

  const box = await sheet.boundingBox();
  expect(box).not.toBeNull();
  // A side sheet, not a full-width drawer.
  expect(box!.width).toBeLessThan(500);
  expect(box!.height).toBeGreaterThan(700);
});

test("the book page's primary action adds to the tray", async ({ page }) => {
  await page.goto("/books/code-civil-marocain-2024", { waitUntil: "load" });

  await page.getByRole("link", { name: "اطلب هذا الكتاب" }).click();

  const trigger = page.getByRole("button", { name: "افتح السلة" });
  await expect(trigger).toContainText("١");
  // The page did not navigate away: the order action joined a tray.
  await expect(page).toHaveURL(/\/books\/code-civil-marocain-2024$/);
});
