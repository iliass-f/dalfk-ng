import type { Page } from "@playwright/test";

/**
 * Seed the persisted cart for the R2 gate specs (Story 5.10).
 *
 * The cart store hydrates from `dalfk-cart` after first paint, so writing the
 * versioned payload before the app boots puts the checkout page into its real
 * form state without any private test hooks.
 */
export const CART_SEED = [
  {
    slug: "code-civil-marocain-2024",
    title: "القانون المدني المغربي",
    coverUrl: null,
    unitPriceCentimes: 12000,
    quantity: 2,
  },
] as const;

export async function seedCart(
  page: Page,
  items: ReadonlyArray<(typeof CART_SEED)[number]> = CART_SEED,
): Promise<void> {
  await page.addInitScript((seed) => {
    window.localStorage.setItem(
      "dalfk-cart",
      JSON.stringify({ state: { items: seed }, version: 1 }),
    );
  }, items);
}
