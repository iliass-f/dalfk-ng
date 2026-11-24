import { create } from "zustand";
import {
  createJSONStorage,
  persist,
  type StateStorage,
} from "zustand/middleware";

/**
 * The account-free cart (Story 5.4, FR-17).
 *
 * The cart is the **only** persisted client state: a versioned Zustand store
 * whose tray survives a reload through localStorage. Counts and totals are
 * derived from the stored fixed unit price on every read, so a quantity change
 * can never leave a stale total. The client total is guidance; Story 5.5's
 * checkout re-computes it server-side from the catalog.
 *
 * Hydration is explicit (`skipHydration` + `rehydrate()` after first paint):
 * the prerendered page is complete without localStorage (NFR-16), and the
 * count badge appears only once the persisted tray is real.
 */

export const CART_STORAGE_KEY = "dalfk-cart";
export const CART_STORAGE_VERSION = 1;
export const MAX_LINE_ITEMS = 100;
export const MAX_QUANTITY = 99;

export interface CartItem {
  slug: string;
  title: string;
  coverUrl: string | null;
  /** Fixed retail price in integer centimes, as the catalog stated it. */
  unitPriceCentimes: number;
  quantity: number;
}

/** What a card or book page knows when the visitor taps «اطلبه الآن». */
export interface CartItemSeed {
  slug: string;
  title: string;
  coverUrl?: string | null;
  unitPriceCentimes: number;
}

export function boundedQuantity(value: unknown): number {
  const parsed = Number(value);
  if (!Number.isFinite(parsed)) {
    return 1;
  }
  return Math.min(MAX_QUANTITY, Math.max(1, Math.round(parsed)));
}

function boundedPrice(value: unknown): number {
  const parsed = Number(value);
  if (!Number.isFinite(parsed) || parsed < 0) {
    return 0;
  }
  return Math.round(parsed);
}

export function cartCount(items: readonly CartItem[]): number {
  return items.reduce((total, line) => total + boundedQuantity(line.quantity), 0);
}

export function cartTotalCentimes(items: readonly CartItem[]): number {
  return items.reduce(
    (total, line) =>
      total + boundedQuantity(line.quantity) * boundedPrice(line.unitPriceCentimes),
    0,
  );
}

/**
 * Coerce a persisted tray into today's schema.
 *
 * Unknown shapes are dropped rather than repaired into a wrong price; a
 * duplicate slug keeps the later line; quantities and prices are bounded; the
 * tray is capped exactly like the live store.
 */
export function sanitizeCartItems(value: unknown): CartItem[] {
  if (!Array.isArray(value)) {
    return [];
  }

  const bySlug = new Map<string, CartItem>();
  for (const raw of value) {
    if (!raw || typeof raw !== "object") {
      continue;
    }
    const record = raw as Record<string, unknown>;
    const slug = typeof record.slug === "string" ? record.slug.trim() : "";
    const title = typeof record.title === "string" ? record.title.trim() : "";
    const price = Number(record.unitPriceCentimes);
    if (!slug || !title || !Number.isFinite(price) || price < 0) {
      continue;
    }
    bySlug.set(slug, {
      slug,
      title,
      coverUrl:
        typeof record.coverUrl === "string" && record.coverUrl
          ? record.coverUrl
          : null,
      unitPriceCentimes: Math.round(price),
      quantity: boundedQuantity(record.quantity),
    });
    if (bySlug.size >= MAX_LINE_ITEMS) {
      break;
    }
  }
  return [...bySlug.values()];
}

/**
 * A version bump migrates instead of discarding a visitor's tray. Today there
 * is one schema; the seam exists so a future shape change is a migration, not
 * a lost order.
 */
export function migrateCartState(
  persisted: unknown,
  version: number,
): { items: CartItem[] } {
  if (version > CART_STORAGE_VERSION) {
    return { items: [] };
  }
  const items =
    persisted && typeof persisted === "object"
      ? (persisted as { items?: unknown }).items
      : null;
  return { items: sanitizeCartItems(items) };
}

interface CartState {
  items: CartItem[];
  addItem: (seed: CartItemSeed, quantity?: number) => void;
  removeItem: (slug: string) => void;
  setQuantity: (slug: string, quantity: number) => void;
  clear: () => void;
}

/** No localStorage during the build/prerender, and none in unit tests. */
const memoryStorage: StateStorage = {
  getItem: () => null,
  setItem: () => undefined,
  removeItem: () => undefined,
};

const storage = createJSONStorage<{ items: CartItem[] }>(() =>
  typeof window === "undefined" ? memoryStorage : window.localStorage,
);

export const useCartStore = create<CartState>()(
  persist(
    (set) => ({
      items: [],
      addItem: (seed, quantity = 1) =>
        set((state) => {
          const slug = seed.slug?.trim();
          const title = seed.title?.trim();
          if (!slug || !title) {
            return state;
          }
          const amount = boundedQuantity(quantity);
          const existing = state.items.find((line) => line.slug === slug);
          if (existing) {
            return {
              items: state.items.map((line) =>
                line.slug === slug
                  ? {
                      ...line,
                      quantity: boundedQuantity(line.quantity + amount),
                    }
                  : line,
              ),
            };
          }
          if (state.items.length >= MAX_LINE_ITEMS) {
            return state;
          }
          return {
            items: [
              ...state.items,
              {
                slug,
                title,
                coverUrl: seed.coverUrl ?? null,
                unitPriceCentimes: boundedPrice(seed.unitPriceCentimes),
                quantity: amount,
              },
            ],
          };
        }),
      removeItem: (slug) =>
        set((state) => ({
          items: state.items.filter((line) => line.slug !== slug),
        })),
      setQuantity: (slug, quantity) =>
        set((state) => ({
          items: state.items.map((line) =>
            line.slug === slug
              ? { ...line, quantity: boundedQuantity(quantity) }
              : line,
          ),
        })),
      clear: () => set({ items: [] }),
    }),
    {
      name: CART_STORAGE_KEY,
      version: CART_STORAGE_VERSION,
      storage,
      partialize: (state) => ({ items: state.items }),
      migrate: (persisted, version) => migrateCartState(persisted, version),
      // Explicitly hydrated after first paint (see CartIndicator).
      skipHydration: true,
    },
  ),
);
