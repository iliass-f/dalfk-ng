import { formatPrice } from "@dalfk/ui";
import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it } from "vitest";

import { AddToCartButton } from "../app/components/cart/add-to-cart-button";
import { CartSheet, CartSheetContent } from "../app/components/cart/cart-sheet";
import { CartTrigger } from "../app/components/cart/cart-trigger";
import type { CartItem } from "../app/components/cart/cart-store";
import { useCartStore } from "../app/components/cart/cart-store";
import { BookGrid } from "../app/components/book-grid";
import type { BookCardPayload } from "../app/lib/listing-types";

/**
 * Story 5.4 — the cart tray's surfaces.
 *
 * The prerendered page must be complete and identical before hydration: the
 * trigger renders its live region with no count, and the tray only shows
 * persisted state after the explicit rehydrate (NFR-16). The sheet carries
 * the WCAG dialog pattern and the UX anatomy exactly — empty state, line
 * items, steppers, remove, running total, primary checkout, secondary close.
 */

const line = (overrides: Partial<CartItem> = {}): CartItem => ({
  slug: "code-civil-marocain-2024",
  title: "القانون المدني المغربي",
  coverUrl: "/media/covers/civil.webp",
  unitPriceCentimes: 7000,
  quantity: 2,
  ...overrides,
});

const card = (overrides: Partial<BookCardPayload> = {}): BookCardPayload => ({
  slug: "code-civil-marocain-2024",
  url: "/books/code-civil-marocain-2024",
  titleAr: "القانون المدني المغربي",
  titleFr: null,
  authorLine: "عبد الله المرابط",
  authors: [],
  category: null,
  coverUrl: null,
  priceCentimes: 7000,
  stockState: "available",
  editionNumber: 1,
  successorUrl: null,
  editions: [],
  ...overrides,
});

beforeEach(() => {
  useCartStore.setState({ items: [] });
});

describe("cart trigger", () => {
  it("carries a polite live region before hydration without inventing a count", () => {
    const html = renderToStaticMarkup(
      <CartTrigger count={0} hydrated={false} onOpen={() => {}} />,
    );

    expect(html).toContain('aria-label="افتح السلة"');
    expect(html).toContain('aria-live="polite"');
    expect(html).toContain('aria-atomic="true"');
    expect(html).not.toContain("١");
  });

  it("shows and announces the persisted count after hydration", () => {
    const html = renderToStaticMarkup(
      <CartTrigger count={3} hydrated onOpen={() => {}} />,
    );

    expect(html).toContain(">٣<");
    expect(html).toContain("السلة: ٣ كتب");
  });
});

describe("cart sheet", () => {
  it("renders the dialog pattern as a bottom drawer and a desktop side sheet", () => {
    const html = renderToStaticMarkup(<CartSheet onClose={() => {}} />);

    expect(html).toContain('aria-modal="true"');
    expect(html).toContain("aria-labelledby");
    // Mobile: an ~85% bottom drawer. Desktop: the inline-end side sheet.
    expect(html).toContain("85dvh");
    expect(html).toContain("md:inset-y-0");
    expect(html).toContain("md:end-0");
  });

  it("is honest when empty: a browse CTA, never a disabled checkout", () => {
    const html = renderToStaticMarkup(
      <CartSheetContent
        items={[]}
        onClose={() => {}}
        onDecrease={() => {}}
        onIncrease={() => {}}
        onRemove={() => {}}
      />,
    );

    expect(html).toContain("سلّتك فارغة");
    expect(html).toContain('href="/catalog"');
    expect(html).toContain("تصفّح الإصدارات");
    expect(html).not.toContain("إتمام الطلب");
    expect(html).not.toContain("disabled");
  });

  it("lists line items with steppers, remove, line totals and the running total", () => {
    const html = renderToStaticMarkup(
      <CartSheetContent
        items={[line(), line({ slug: "penal-2024", title: "القانون الجنائي", unitPriceCentimes: 9500, quantity: 1 })]}
        onClose={() => {}}
        onDecrease={() => {}}
        onIncrease={() => {}}
        onRemove={() => {}}
      />,
    );

    expect(html).toContain("القانون المدني المغربي");
    expect(html).toContain("القانون الجنائي");
    expect(html).toContain('alt="غلاف «القانون المدني المغربي»"');
    expect(html).toContain("زد كمية «القانون المدني المغربي»");
    expect(html).toContain("أنقص كمية «القانون المدني المغربي»");
    expect(html).toContain("احذف «القانون الجنائي»");
    // 2 × 70,00 = 140,00 and the running total 140,00 + 95,00 = 235,00.
    expect(html).toContain(formatPrice(14000));
    expect(html).toContain(formatPrice(23500));
    expect(html).toContain('aria-live="polite"');
    expect(html).toContain('href="/checkout"');
    expect(html).toContain("إتمام الطلب");
    expect(html).toContain("متابعة التصفّح");
    expect(html).toContain("أغلق السلة");
  });

  it("labels the steppers and counters in Arabic, not machine values", () => {
    const html = renderToStaticMarkup(
      <CartSheetContent
        items={[line({ quantity: 4 })]}
        onClose={() => {}}
        onDecrease={() => {}}
        onIncrease={() => {}}
        onRemove={() => {}}
      />,
    );

    expect(html).toContain("٤");
    expect(html).not.toContain("quantity");
  });
});

describe("add-to-cart surface", () => {
  it("offers the order label with an outcome-named accessible label", () => {
    const html = renderToStaticMarkup(
      <AddToCartButton
        item={{
          slug: "code-civil-marocain-2024",
          title: "القانون المدني المغربي",
          coverUrl: null,
          priceCentimes: 7000,
        }}
      />,
    );

    expect(html).toContain("اطلبه الآن");
    expect(html).toContain("أضف «القانون المدني المغربي» إلى السلة");
    expect(html).toContain('type="button"');
  });

  it("puts the add action on orderable cards only", () => {
    const html = renderToStaticMarkup(
      <BookGrid
        items={[
          card({ slug: "available", titleAr: "متوفر" }),
          card({ slug: "on-order", titleAr: "بالطلب", stockState: "on-order" }),
          card({ slug: "gone", titleAr: "نفدت", stockState: "out-of-print" }),
        ]}
      />,
    );

    expect(html).toContain("أضف «متوفر» إلى السلة");
    expect(html).toContain("أضف «بالطلب» إلى السلة");
    expect(html).not.toContain("أضف «نفدت» إلى السلة");
  });
});
