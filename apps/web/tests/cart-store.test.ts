import { beforeEach, describe, expect, it } from "vitest";

import {
  CART_STORAGE_KEY,
  CART_STORAGE_VERSION,
  MAX_LINE_ITEMS,
  MAX_QUANTITY,
  cartCount,
  cartTotalCentimes,
  migrateCartState,
  useCartStore,
} from "../app/components/cart/cart-store";

/**
 * Story 5.4 — the account-free cart's data contract.
 *
 * The store is the only persisted client state and it owns the arithmetic:
 * counts and totals are derived from the fixed per-book price every read, so
 * a quantity change can never leave a stale total. The persisted schema is
 * versioned and capped, and a future shape change migrates instead of
 * throwing away a visitor's tray.
 */

const item = (slug: string, price = 7000) => ({
  slug,
  title: `كتاب ${slug}`,
  coverUrl: null,
  unitPriceCentimes: price,
});

beforeEach(() => {
  useCartStore.setState({ items: [] });
});

describe("cart store", () => {
  it("adds one book with quantity one and derives the count and total", () => {
    useCartStore.getState().addItem(item("civil", 7000));

    const state = useCartStore.getState();
    expect(state.items).toEqual([
      {
        slug: "civil",
        title: "كتاب civil",
        coverUrl: null,
        unitPriceCentimes: 7000,
        quantity: 1,
      },
    ]);
    expect(cartCount(state.items)).toBe(1);
    expect(cartTotalCentimes(state.items)).toBe(7000);
  });

  it("adds the same book as a quantity bump, never a second line", () => {
    const cart = useCartStore.getState();
    cart.addItem(item("civil", 7000));
    cart.addItem(item("civil", 7000), 3);

    const { items } = useCartStore.getState();
    expect(items).toHaveLength(1);
    expect(items[0].quantity).toBe(4);
    expect(cartCount(items)).toBe(4);
    expect(cartTotalCentimes(items)).toBe(4 * 7000);
  });

  it("keeps several titles at their own fixed prices", () => {
    const cart = useCartStore.getState();
    cart.addItem(item("civil", 7000));
    cart.addItem(item("penal", 9500), 2);

    const { items } = useCartStore.getState();
    expect(items.map((line) => line.slug)).toEqual(["civil", "penal"]);
    expect(cartCount(items)).toBe(3);
    expect(cartTotalCentimes(items)).toBe(7000 + 2 * 9500);
  });

  it("caps a line's quantity at the store's maximum", () => {
    useCartStore.getState().addItem(item("civil"), 500);

    expect(useCartStore.getState().items[0].quantity).toBe(MAX_QUANTITY);
  });

  it(`caps the tray at ${MAX_LINE_ITEMS} line items`, () => {
    const cart = useCartStore.getState();
    for (let index = 0; index < MAX_LINE_ITEMS + 5; index += 1) {
      cart.addItem(item(`book-${index}`));
    }

    const { items } = useCartStore.getState();
    expect(items).toHaveLength(MAX_LINE_ITEMS);
    expect(items.at(-1)?.slug).toBe(`book-${MAX_LINE_ITEMS - 1}`);
  });

  it("clamps quantity changes and ignores unknown lines", () => {
    const cart = useCartStore.getState();
    cart.addItem(item("civil"), 2);

    cart.setQuantity("civil", 0);
    expect(useCartStore.getState().items[0].quantity).toBe(1);

    cart.setQuantity("civil", -4);
    expect(useCartStore.getState().items[0].quantity).toBe(1);

    cart.setQuantity("civil", 1000);
    expect(useCartStore.getState().items[0].quantity).toBe(MAX_QUANTITY);

    cart.setQuantity("civil", 3);
    expect(cartTotalCentimes(useCartStore.getState().items)).toBe(3 * 7000);

    cart.setQuantity("missing", 5);
    expect(useCartStore.getState().items).toHaveLength(1);
  });

  it("removes a line and recomputes the total from what remains", () => {
    const cart = useCartStore.getState();
    cart.addItem(item("civil", 7000));
    cart.addItem(item("penal", 9500), 2);

    cart.removeItem("penal");

    const { items } = useCartStore.getState();
    expect(items.map((line) => line.slug)).toEqual(["civil"]);
    expect(cartCount(items)).toBe(1);
    expect(cartTotalCentimes(items)).toBe(7000);

    cart.removeItem("missing");
    expect(useCartStore.getState().items).toHaveLength(1);
  });

  it("clears the tray", () => {
    const cart = useCartStore.getState();
    cart.addItem(item("civil"));
    cart.clear();

    expect(useCartStore.getState().items).toEqual([]);
    expect(cartCount(useCartStore.getState().items)).toBe(0);
    expect(cartTotalCentimes(useCartStore.getState().items)).toBe(0);
  });

  it("persists only the items, under a versioned key, after first paint", () => {
    const options = useCartStore.persist.getOptions();

    expect(options.name).toBe(CART_STORAGE_KEY);
    expect(CART_STORAGE_KEY).toBe("dalfk-cart");
    expect(options.version).toBe(CART_STORAGE_VERSION);
    expect(CART_STORAGE_VERSION).toBe(1);
    // Hydration is explicit (after first paint) so the prerendered page never
    // depends on localStorage (NFR-16).
    expect(options.skipHydration).toBe(true);

    const partialized = options.partialize?.(useCartStore.getState() as never);
    expect(partialized).toEqual({ items: [] });
  });

  it("migrates an older persisted shape: drop, dedupe, clamp and cap", () => {
    const migrated = migrateCartState(
      {
        items: [
          { ...item("civil"), quantity: 0 },
          { slug: "", title: "بلا مفتاح", coverUrl: null, unitPriceCentimes: 1, quantity: 1 },
          { ...item("civil"), quantity: 4 },
          { ...item("penal", 9000), quantity: 1000 },
          { slug: "price", title: "سعر سالب", coverUrl: null, unitPriceCentimes: -5, quantity: 1 },
        ],
      },
      0,
    );

    expect(migrated.items).toHaveLength(2);
    expect(migrated.items[0]).toEqual({ ...item("civil"), quantity: 4 });
    expect(migrated.items[1]).toEqual({ ...item("penal", 9000), quantity: MAX_QUANTITY });
  });

  it("migrates a missing or foreign persisted value to an empty tray", () => {
    expect(migrateCartState(null, 0)).toEqual({ items: [] });
    expect(migrateCartState("nonsense", 0)).toEqual({ items: [] });
    expect(migrateCartState({ items: "nonsense" }, 0)).toEqual({ items: [] });
  });

  it("caps a migrated tray at the same ceiling", () => {
    const items = Array.from({ length: MAX_LINE_ITEMS + 5 }, (_, index) => ({
      ...item(`book-${index}`),
      quantity: 1,
    }));

    expect(migrateCartState({ items }, 0).items).toHaveLength(MAX_LINE_ITEMS);
  });
});
