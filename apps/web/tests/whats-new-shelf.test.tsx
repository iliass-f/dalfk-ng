import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import type {
  BookCardPayload,
  WhatsNewPayload,
} from "../app/lib/listing-types";
import { WhatsNewShelf } from "../app/components/whats-new-shelf";

const card: BookCardPayload = {
  slug: "code-travail-2023",
  url: "/books/code-travail-2023",
  titleAr: "قانون الشغل",
  titleFr: null,
  authorLine: "سعاد الحمداوي",
  authors: [{ slug: "souad-hamdawi", nameAr: "سعاد الحمداوي", nameFr: null }],
  category: { slug: "labour", nameAr: "قانون الشغل" },
  coverUrl: null,
  priceCentimes: 9000,
  stockState: "available",
  editionNumber: 2,
  successorUrl: null,
  editions: [],
};

function payload(entries: WhatsNewPayload["entries"]): WhatsNewPayload {
  return { generatedAt: "2026-11-22T00:00:00+00:00", windowDays: 30, entries };
}

describe("what's-new shelf", () => {
  it("renders dated entries, newest first, with honest stock and one-tap links", () => {
    const html = renderToStaticMarkup(
      <WhatsNewShelf
        payload={payload([
          {
            date: "2026-11-20T10:00:00+00:00",
            kind: "new-edition",
            book: card,
          },
          {
            date: "2026-11-18T09:00:00+00:00",
            kind: "restock",
            book: { ...card, slug: "code-famille-2022", url: "/books/code-famille-2022" },
          },
        ])}
      />,
    );

    expect(html).toContain('id="whats-new"');
    expect(html).toContain("إصدارات جديدة");
    expect(html).toContain('<time dateTime="2026-11-20T10:00:00+00:00">');
    expect(html).toContain("طبعة جديدة");
    expect(html).toContain("عاد إلى المخزون");
    expect(html).toContain('href="/books/code-travail-2023"');
    expect(html).toContain('href="/books/code-famille-2022"');
    expect(html).toContain("متوفر");
    // The grid follows the catalog discipline on desktop.
    expect(html).toContain("sm:grid-cols-3");
    expect(html).toContain("lg:grid-cols-4");
    // Date order is preserved: the newer entry precedes the older one.
    expect(html.indexOf("2026-11-20")).toBeLessThan(html.indexOf("2026-11-18"));
  });

  it("shows the honest empty state and browse CTA", () => {
    const html = renderToStaticMarkup(<WhatsNewShelf payload={payload([])} />);

    expect(html).toContain('role="status"');
    expect(html).toContain("لا إصدارات جديدة في الثلاثين يومًا الأخيرة");
    expect(html).toContain('href="/catalog"');
    expect(html).toContain("تصفّح كل الكتب");
  });
});
