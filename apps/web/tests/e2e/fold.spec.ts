import { expect, test } from "@playwright/test";

import { bookPaths } from "./urls";

const FIELD_ORDER = [
  "cover",
  "title",
  "authors",
  "edition",
  "print-date",
  "stock",
  "price",
  "attribution",
  "order",
] as const;

const VIEWPORTS = [
  { width: 360, height: 640, name: "360x640" },
  { width: 400, height: 640, name: "400x640" },
  { width: 640, height: 800, name: "640x800" },
  { width: 1024, height: 768, name: "1024x768" },
  { width: 1280, height: 800, name: "1280x800" },
];

const books = bookPaths(100);

for (const path of books) {
  test(`fold contract: ${path}`, async ({ page }) => {
    for (const viewport of VIEWPORTS) {
      await page.setViewportSize({ width: viewport.width, height: viewport.height });
      await page.goto(path, { waitUntil: "load" });

      const result = await page.evaluate(() => {
        const fields = [...document.querySelectorAll("[data-fr2-field]")].map(
          (field) => ({
            key: field.getAttribute("data-fr2-field") ?? "",
            rect: field.getBoundingClientRect(),
          }),
        );
        const barElement = document.querySelector('nav[aria-label="إجراءات الطلب"]');
        const bar = barElement?.getBoundingClientRect();
        const position = barElement ? getComputedStyle(barElement).position : "static";
        const fixed = position === "fixed";

        const covered = fields
          .filter(({ key }) => key !== "order")
          .filter(({ rect }) => {
            if (!bar) return false;
            if (fixed) return rect.bottom > bar.top;
            return (
              rect.left < bar.right &&
              rect.right > bar.left &&
              rect.bottom > bar.top &&
              rect.top < bar.bottom
            );
          })
          .map(({ key }) => key);

        return {
          domOrder: fields.map(({ key }) => key),
          covered,
          horizontalScroll:
            document.documentElement.scrollWidth > window.innerWidth,
        };
      });

      expect(result.horizontalScroll, viewport.name).toBe(false);
      expect(result.domOrder, viewport.name).toEqual([...FIELD_ORDER]);
      expect(result.covered, viewport.name).toEqual([]);

      if (viewport.width >= 1024) {
        await expect(
          page.locator('nav[aria-label="إجراءات الطلب"]'),
        ).toHaveCSS("position", "sticky");
      }
    }
  });
}
