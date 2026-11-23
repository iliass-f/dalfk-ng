import { expect, test } from "@playwright/test";

import type { SuggestPayload } from "../../app/lib/listing-types";

/**
 * Story 1.16 — the RTL WCAG combobox and the request discipline behind it.
 *
 * `/api/suggest` does not exist in the static gate server, so every test mocks
 * it. Navigation targets are real seeded pages, proving Enter/tap lands on a
 * canonical book or author page.
 */
const book = (slug: string, titleAr: string) => ({
  slug,
  url: `/books/${slug}`,
  titleAr,
  authorLine: "عبد الله المرابط",
  coverUrl: null,
});

const suggest = (
  query: string,
  books = [book("code-civil-marocain-2024", "القانون المدني المغربي")],
  authors = [
    {
      slug: "abdellah-mrabet",
      url: "/authors/abdellah-mrabet",
      nameAr: "عبد الله المرابط",
      nameFr: "Abdellah Mrabet",
    },
  ],
): SuggestPayload => ({ query, books, authors });

async function mockSuggest(
  page: import("@playwright/test").Page,
  handler: (query: string) => SuggestPayload | Promise<SuggestPayload>,
) {
  const requests: string[] = [];
  await page.route(/\/api\/suggest/, async (route) => {
    const url = new URL(route.request().url());
    const query = url.searchParams.get("q") ?? "";
    requests.push(query);
    const payload = await handler(query);
    try {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(payload),
      });
    } catch {
      // The client aborted a superseded request — exactly the point.
    }
  });
  return requests;
}

test("shows suggestions and activates a book with the keyboard", async ({
  page,
}) => {
  await mockSuggest(page, (query) =>
    suggest(query, [
      book("code-civil-marocain-2024", "القانون المدني المغربي"),
      book("droit-commercial-2024", "القانون التجاري"),
    ]),
  );
  await page.goto("/search", { waitUntil: "load" });
  const input = page.locator("#search-page-q");

  await input.fill("القانون");
  const listbox = page.getByRole("listbox", { name: "اقتراحات البحث" });
  await expect(listbox).toBeVisible();
  await expect(listbox.getByRole("option")).toHaveCount(3); // 2 books + 1 author
  await expect(input).toHaveAttribute("aria-expanded", "true");

  await page.keyboard.press("ArrowDown");
  const firstOption = listbox.getByRole("option").first();
  const firstId = await firstOption.getAttribute("id");
  expect(firstId).toBeTruthy();
  await expect(input).toHaveAttribute("aria-activedescendant", firstId ?? "");
  await expect(firstOption).toHaveAttribute("aria-selected", "true");

  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/books\/code-civil-marocain-2024$/);
});

test("taps an author suggestion, and Escape closes without losing focus", async ({
  page,
}) => {
  await mockSuggest(page, (query) =>
    suggest(query, [], [
      {
        slug: "abdellah-mrabet",
        url: "/authors/abdellah-mrabet",
        nameAr: "عبد الله المرابط",
        nameFr: "Abdellah Mrabet",
      },
    ]),
  );
  await page.goto("/search", { waitUntil: "load" });
  const input = page.locator("#search-page-q");
  const listbox = page.getByRole("listbox", { name: "اقتراحات البحث" });

  await input.fill("المرابط");
  await expect(listbox).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(listbox).toHaveCount(0);
  await expect(input).toBeFocused();

  await input.fill("");
  await input.fill("المرابط");
  await expect(listbox).toBeVisible();
  await listbox.getByRole("option").first().click();
  await expect(page).toHaveURL(/\/authors\/abdellah-mrabet$/);
});

test("aborts a superseded request so a stale result cannot overwrite the list", async ({
  page,
}) => {
  await mockSuggest(page, async (query) => {
    if (query === "ق") {
      await new Promise((resolve) => setTimeout(resolve, 700));
      return suggest("ق", [book("code-civil-marocain-2018", "نتيجة قديمة")]);
    }
    return suggest(query, [book("code-civil-marocain-2024", "نتيجة جديدة")]);
  });
  await page.goto("/search", { waitUntil: "load" });
  const input = page.locator("#search-page-q");
  const listbox = page.getByRole("listbox", { name: "اقتراحات البحث" });

  await input.fill("ق");
  await page.waitForTimeout(350); // let the first request start
  await input.fill("قانون");

  await expect(listbox).toBeVisible();
  await expect(listbox).toContainText("نتيجة جديدة");
  await page.waitForTimeout(900);
  await expect(listbox).not.toContainText("نتيجة قديمة");
});

test("debounces rapid typing into one request", async ({ page }) => {
  const requests = await mockSuggest(page, (query) => suggest(query));
  await page.goto("/search", { waitUntil: "load" });
  const input = page.locator("#search-page-q");

  for (const value of ["ا", "ال", "الق", "القا", "القان", "القانو", "القانون"]) {
    await input.fill(value);
    await page.waitForTimeout(50);
  }
  await expect(
    page.getByRole("listbox", { name: "اقتراحات البحث" }),
  ).toBeVisible();
  expect(requests).toEqual(["القانون"]);
});

test("the header search field exposes the same RTL combobox", async ({
  page,
}) => {
  await mockSuggest(page, (query) => suggest(query));
  await page.goto("/catalog", { waitUntil: "load" });
  await page.locator("header summary").first().click();
  const input = page.locator('header form input[role="combobox"]');

  await input.fill("القانون");
  await expect(
    page.getByRole("listbox", { name: "اقتراحات البحث" }),
  ).toBeVisible();
  await expect(input).toHaveAttribute("aria-expanded", "true");
});
