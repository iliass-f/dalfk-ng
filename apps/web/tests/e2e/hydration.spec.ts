import { expect, test } from "@playwright/test";

/**
 * NFR-15's hydration smoke check. The prerendered shell must come alive after
 * first paint; the search page's clientLoader is the clearest observable (its
 * runtime fetch replaces the static prompt with an error/result state here,
 * because the static gate server intentionally has no /api proxy).
 */
test("the prerendered shell hydrates and runs its client loader", async ({
  page,
}) => {
  await page.goto("/search?q=%D9%82%D8%A7%D9%86%D9%88%D9%86", {
    waitUntil: "load",
  });

  await expect(page.locator('[role="alert"]')).toBeVisible({ timeout: 10_000 });

  const routeModules = await page.evaluate(() => {
    const modules = (window as unknown as {
      __reactRouterRouteModules?: Record<string, unknown>;
    }).__reactRouterRouteModules;
    return modules ? Object.keys(modules) : [];
  });
  expect(routeModules.length).toBeGreaterThan(0);
  expect(routeModules).toContain("routes/search");
});
