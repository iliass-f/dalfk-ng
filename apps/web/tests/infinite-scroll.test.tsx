import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { ListingView } from "../app/components/listing-view";
import type { BookCardPayload, ListingPayload } from "../app/lib/listing-types";

/**
 * Story 1.15's non-negotiable half: outside a data router (and with JavaScript
 * off) the listing is still complete — cards, the honest count, and every
 * pagination link. The sentinel is an enhancement added by the hydrated body.
 */
const card = (slug: string): BookCardPayload => ({
  slug,
  url: `/books/${slug}`,
  titleAr: "كتاب",
  titleFr: null,
  authorLine: "مؤلف",
  authors: [],
  category: null,
  coverUrl: null,
  priceCentimes: 7000,
  stockState: "available",
  editionNumber: 1,
  successorUrl: null,
  editions: [],
});

const listing: ListingPayload = {
  generatedAt: "2026-11-23T00:00:00+00:00",
  page: 1,
  perPage: 2,
  totalItems: 3,
  totalPages: 2,
  stockFilter: null,
  stockCounts: { available: 3, "on-order": 0, "out-of-print": 0 },
  items: [card("one"), card("two")],
};

describe("listing view without JavaScript", () => {
  it("renders cards, the range, and complete pagination anchors", () => {
    const html = renderToStaticMarkup(
      <ListingView
        heading="كل الكتب"
        headingId="catalog-heading"
        listing={listing}
        hrefForPage={(page) => (page === 1 ? "/catalog" : `/catalog/page/${page}`)}
        hrefForFilter={(stock) =>
          stock ? `/catalog/stock/${stock}` : "/catalog"
        }
        browseHref="/catalog"
      />,
    );

    expect(html).toContain("عرض 1–2 من 3");
    expect(html).toContain('href="/books/one"');
    expect(html).toContain('href="/books/two"');
    expect(html).toContain('aria-label="تصفّح الصفحات"');
    expect(html).toContain('href="/catalog/page/2"');
    expect(html).toContain('aria-current="page"');
    // No router → no sentinel; pagination is the complete fallback.
    expect(html).not.toContain("data-infinite-sentinel");
  });
});
