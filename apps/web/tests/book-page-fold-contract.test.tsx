import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { BookPageView } from "../app/components/book-page-view";
import { JacketPairViewer } from "../app/components/jacket-pair-viewer";
import { SummaryReader } from "../app/components/summary-reader";
import type { BookDetailPayload } from "../app/lib/listing-types";
import { meta } from "../app/routes/book";

/**
 * The FR-2 fold contract, data + DOM half (Story 1.6).
 *
 * The pixel measurement runs in the Story 1.11 browser gate. Here we assert
 * the contract the builder actually ships: all nine fields exist in the
 * initial HTML (no JavaScript), in one reading order that mobile and desktop
 * share, and the Edition Passport never presents a superseded edition as
 * current.
 */

function book(overrides: Partial<BookDetailPayload> = {}): BookDetailPayload {
  return {
    slug: "code-civil-marocain-2024",
    url: "/books/code-civil-marocain-2024",
    canonicalPath: "/books/code-civil-marocain-2024",
    titleAr: "القانون المدني المغربي",
    titleFr: "Le Code civil marocain",
    descriptionHtml: "<p>شرح تحليلي لأحكام القانون المدني.</p>",
    descriptionExcerpt: "شرح تحليلي لأحكام القانون المدني.",
    authorLine: "عبد الله المرابط",
    authors: [
      { slug: "abdellah-mrabet", nameAr: "عبد الله المرابط", nameFr: null },
    ],
    category: { slug: "civil-law", nameAr: "القانون المدني" },
    coverUrl: "/media/books/1/cover-front.abcdef0123456789.w640.webp",
    coverBackUrl: null,
    ogImageUrl: "/media/books/1/cover-front.abcdef0123456789.jpg",
    jacketShots: [],
    summaryUrl: null,
    priceCentimes: 12000,
    stockState: "available",
    editionNumber: 3,
    printDate: "2024-06-15",
    printYear: 2024,
    pageCount: 610,
    isbn: "9789954120193",
    dimensions: { widthMm: 170, heightMm: 240 },
    attributionKind: "published_by",
    attributionName: null,
    isCurrent: true,
    passportState: "current",
    archiveYear: null,
    successor: null,
    ...overrides,
  };
}

const render = (payload: BookDetailPayload) =>
  renderToStaticMarkup(<BookPageView book={payload} />);

const FR2_FIELDS = [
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

function fieldIndex(html: string, field: string): number {
  return html.indexOf(`data-fr2-field="${field}"`);
}

/** The Passport section only, so page-level links cannot satisfy assertions. */
function passportMarkup(html: string): string {
  const start = html.indexOf("جواز الطبعة");
  const end = html.indexOf("</section>", start);
  return start >= 0 && end > start ? html.slice(start, end) : "";
}

describe("book page fold contract at 360×640", () => {
  it("renders all nine FR-2 fields in the initial HTML", () => {
    const html = render(book());

    for (const field of FR2_FIELDS) {
      expect(fieldIndex(html, field), field).toBeGreaterThanOrEqual(0);
    }

    expect(html).toContain("القانون المدني المغربي");
    expect(html).toContain("عبد الله المرابط");
    expect(html).toContain("الطبعة 3");
    expect(html).toContain("تاريخ الطباعة: 15 يونيو 2024");
    expect(html).toContain("متوفر");
    expect(html).toContain("120,00");
    expect(html).toContain("صدر عن");
  });

  it("keeps one reading order across mobile and desktop (same DOM)", () => {
    const html = render(book());
    const indexes = FR2_FIELDS.map((field) => fieldIndex(html, field));

    expect(indexes).toEqual([...indexes].sort((a, b) => a - b));
  });

  it("holds the cover's aspect ratio so a failed image never shifts the fold", () => {
    expect(render(book())).toContain("aspect-[2/3]");

    const placeholder = render(book({ coverUrl: null }));
    expect(placeholder).toContain("aspect-[2/3]");
    expect(placeholder).toContain('role="img"');
    expect(placeholder).toContain("غلاف غير متوفر");
  });

  it("presents the order path as a request — phone and WhatsApp, never payment", () => {
    const html = render(book());

    expect(html).toContain('href="tel:+212522833399"');
    expect(html).toContain("https://wa.me/212522833399");
    expect(html).toContain("نؤكد طلبك هاتفيًا أو عبر واتساب");
    expect(html).not.toMatch(/دفع إلكتروني|بطاقة بنكية|الدفع الآن/);
  });
});

describe("Edition Passport truth", () => {
  it("marks a current edition with the seal badge and no successor link", () => {
    const html = render(book());
    const passport = passportMarkup(html);

    expect(passport).toContain("الطبعة الحالية");
    expect(passport).not.toContain("غير محدّثة");
    expect(passport).not.toContain("تحلّ محلّ هذه");
  });

  it("marks a superseded edition non-current with a one-hop successor", () => {
    const html = render(
      book({
        slug: "code-civil-marocain-2018",
        canonicalPath: "/books/code-civil-marocain-2018",
        editionNumber: 1,
        printDate: "2018-03-15",
        printYear: 2018,
        isCurrent: false,
        passportState: "superseded",
        archiveYear: 2018,
        successor: {
          slug: "code-civil-marocain-2021",
          url: "/books/code-civil-marocain-2021",
          editionNumber: 2,
        },
      }),
    );
    const passport = passportMarkup(html);

    expect(passport).toContain("غير محدّثة");
    expect(passport).toContain('href="/books/code-civil-marocain-2021"');
    expect(passport).toContain("الطبعة 2 تحلّ محلّ هذه");
    expect(passport).toContain("القانون كما كان عليه في 2018");
    // The successor link's accessible name mentions «الطبعة الحالية» by
    // design; what must not appear is the current-edition seal badge.
    expect(passport).not.toContain("bg-brand-50");
  });

  it("renders the archive line without a broken anchor when the relation is missing", () => {
    const html = render(
      book({
        slug: "orphan-archive-2020",
        editionNumber: 1,
        printDate: "2020-03-15",
        printYear: 2020,
        isCurrent: false,
        passportState: "unlinked",
        archiveYear: 2020,
        successor: null,
      }),
    );
    const passport = passportMarkup(html);

    expect(passport).toContain("غير محدّثة");
    expect(passport).toContain("القانون كما كان عليه في 2020");
    expect(passport).not.toContain("<a ");
  });
});

describe("book page facts", () => {
  it("distinguishes published-by from distributed-for attribution", () => {
    expect(render(book())).toContain("صدر عن");

    const distributed = render(
      book({
        attributionKind: "distributed_for",
        attributionName: "المكتبة القانونية بالدار البيضاء",
      }),
    );
    expect(distributed).toContain("نُشر لـ");
    expect(distributed).toContain("المكتبة القانونية بالدار البيضاء");
  });

  it("points an out-of-print edition at its successor, never a dead chip", () => {
    const html = render(
      book({
        stockState: "out-of-print",
        passportState: "out-of-print",
        successor: {
          slug: "later-edition",
          url: "/books/later-edition",
          editionNumber: 4,
        },
      }),
    );

    expect(html).toContain("نفدت — الطبعة 4 متوفرة");
    expect(html).toContain('href="/books/later-edition"');
  });

  it("states an unknown stock value honestly instead of inventing a state", () => {
    const html = render(book({ stockState: "unknown" }));

    expect(html).toContain("حالة المخزون غير محدّثة");
    expect(html).toContain("اتصل بالمكتبة للتأكد");
  });

  it("carries a unique share head with canonical, OG image and structured data", () => {
    const tags = meta({
      data: { book: book(), origin: "https://dalfk.example" },
    } as never) as Array<Record<string, unknown>>;

    expect(tags).toContainEqual({
      tagName: "link",
      rel: "canonical",
      href: "https://dalfk.example/books/code-civil-marocain-2024",
    });
    expect(tags).toContainEqual({
      name: "description",
      content: "شرح تحليلي لأحكام القانون المدني.",
    });
    expect(tags).toContainEqual({
      property: "og:image",
      content:
        "https://dalfk.example/media/books/1/cover-front.abcdef0123456789.jpg",
    });
    expect(tags).toContainEqual({
      name: "twitter:card",
      content: "summary_large_image",
    });

    const schema = tags.find((tag) => "script:ld+json" in tag)?.[
      "script:ld+json"
    ] as Record<string, unknown>;
    expect(schema["@type"]).toBe("Book");
    expect(schema.bookEdition).toBe("3");
    expect(schema.datePublished).toBe("2024-06-15");
    expect(schema.isbn).toBe("9789954120193");
    expect((schema.offers as Record<string, unknown>).availability).toBe(
      "https://schema.org/InStock",
    );
  });

  it("falls back to the seal share image when a work has no cover", () => {
    const tags = meta({
      data: { book: book({ ogImageUrl: null }), origin: "https://dalfk.example" },
    } as never) as Array<Record<string, unknown>>;

    expect(tags).toContainEqual({
      property: "og:image",
      content: "https://dalfk.example/share-fallback.jpg",
    });
  });
});

describe("the inspectable book (Story 1.7)", () => {
  const shot = {
    kind: "front" as const,
    url: "/media/books/1/cover-front.abcdef0123456789.w1024.webp",
  };

  it("opens the jacket viewer from a real cover trigger, not a dead image", () => {
    const withShots = render(
      book({
        jacketShots: [
          shot,
          {
            kind: "back",
            url: "/media/books/1/cover-back.abcdef0123456789.w1024.webp",
          },
        ],
      }),
    );
    expect(withShots).toContain("<button");
    expect(withShots).toContain("افتح غلاف كتاب القانون المدني المغربي من الداخل");

    // No images to inspect → no button that would open an empty viewer.
    expect(render(book({ jacketShots: [] }))).not.toContain(
      "افتح غلاف كتاب",
    );
  });

  it("renders the sanitized description panel and its quiet look-inside link", () => {
    const html = render(
      book({
        descriptionHtml:
          "<p>وصف <strong>منسّق</strong></p><ul><li>بند أول</li></ul>",
        summaryUrl: "/media/books/1/summary.abcdef0123456789.pdf",
      }),
    );

    expect(html).toContain("book-description");
    expect(html).toContain("<strong>منسّق</strong>");
    expect(html).toContain("<ul><li>بند أول</li></ul>");
    expect(html).toContain("عن الكتاب");
    // The action is a real PDF href (works without JS) enhanced in place.
    expect(html).toContain(
      'href="/media/books/1/summary.abcdef0123456789.pdf"',
    );
    expect(html).toContain("انظر داخله");
  });

  it("omits the panel and the look-inside action when there is no description or summary", () => {
    const html = render(book({ descriptionHtml: null, summaryUrl: null }));

    expect(html).not.toContain("book-description");
    expect(html).not.toContain("انظر داخله");
  });

  it("renders both overlays with the WCAG dialog pattern", () => {
    const viewer = renderToStaticMarkup(
      <JacketPairViewer
        shots={[shot]}
        title="القانون المدني المغربي"
        onClose={() => {}}
      />,
    );
    expect(viewer).toContain('role="dialog"');
    expect(viewer).toContain('aria-modal="true"');
    expect(viewer).toContain('aria-labelledby="');
    expect(viewer).toContain("أغلق الغلاف");
    expect(viewer).toContain("aspect-[2/3]");
    // Arabic-Indic counter («١ / ١»).
    expect(viewer).toContain("١ / ١");

    const reader = renderToStaticMarkup(
      <SummaryReader
        summaryUrl="/media/books/1/summary.abcdef0123456789.pdf"
        title="القانون المدني المغربي"
        onClose={() => {}}
      />,
    );
    expect(reader).toContain('role="dialog"');
    expect(reader).toContain('aria-modal="true"');
    expect(reader).toContain('aria-labelledby="');
    expect(reader).toContain("ملخّص الكتاب");
    expect(reader).toContain("جارٍ تحميل الملخّص…");
  });
});
