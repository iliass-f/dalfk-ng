import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import type {
  AuthorDetailPayload,
  BookCardPayload,
  ListingPayload,
} from "../app/lib/listing-types";
import { AuthorPageView, meta as authorMeta } from "../app/routes/author";

/**
 * Story 1.8: an author's page is complete in the initial HTML (photo, bio,
 * every work with its published editions) and its head is a share surface.
 */

const author: AuthorDetailPayload = {
  slug: "abdellah-mrabet",
  nameAr: "عبد الله المرابط",
  nameFr: "Abdellah Mrabet",
  bio: "أستاذ القانون المدني بجامعة محمد الخامس، الرباط.",
  bioHtml: "<p>أستاذ القانون المدني بجامعة محمد الخامس، الرباط.</p>",
  bioExcerpt: "أستاذ القانون المدني بجامعة محمد الخامس، الرباط.",
  photoUrl: null,
  ogImageUrl: "/media/books/1/cover-front.abcdef0123456789.jpg",
  bookCount: 1,
};

const card: BookCardPayload = {
  slug: "code-civil-marocain-2024",
  url: "/books/code-civil-marocain-2024",
  titleAr: "القانون المدني المغربي",
  titleFr: "Le Code civil marocain",
  authorLine: "عبد الله المرابط",
  authors: [{ slug: "abdellah-mrabet", nameAr: "عبد الله المرابط", nameFr: null }],
  category: { slug: "civil-law", nameAr: "القانون المدني" },
  coverUrl: null,
  priceCentimes: 12000,
  stockState: "available",
  editionNumber: 3,
  successorUrl: null,
  editions: [
    {
      slug: "code-civil-marocain-2024",
      url: "/books/code-civil-marocain-2024",
      editionNumber: 3,
      isCurrent: true,
      printYear: 2024,
    },
    {
      slug: "code-civil-marocain-2021",
      url: "/books/code-civil-marocain-2021",
      editionNumber: 2,
      isCurrent: false,
      printYear: 2021,
    },
    {
      slug: "code-civil-marocain-2018",
      url: "/books/code-civil-marocain-2018",
      editionNumber: 1,
      isCurrent: false,
      printYear: 2018,
    },
  ],
};

const listing: ListingPayload = {
  generatedAt: "2026-11-22T00:00:00+00:00",
  page: 1,
  perPage: 24,
  totalItems: 1,
  totalPages: 1,
  stockFilter: null,
  stockCounts: { available: 1, "on-order": 0, "out-of-print": 0 },
  items: [card],
};

const page = () =>
  renderToStaticMarkup(<AuthorPageView author={author} listing={listing} />);

describe("author page", () => {
  it("renders photo/bio and every work with its editions without JS", () => {
    const html = page();

    expect(html).toContain("عبد الله المرابط");
    expect(html).toContain("أستاذ القانون المدني");
    expect(html).toContain("القانون المدني المغربي");

    // One h1 leads the page; the works section is an h2.
    expect(html.match(/<h1/g)).toHaveLength(1);
    expect(html).toContain('<h2 id="author-works-heading"');

    // All published editions are linked, current one marked.
    for (const slug of [
      "code-civil-marocain-2024",
      "code-civil-marocain-2021",
      "code-civil-marocain-2018",
    ]) {
      expect(html).toContain(`href="/books/${slug}"`);
    }
    expect(html).toContain('aria-current="page"');
    expect(html).toContain("الطبعة 2");
    expect(html).toContain("الطبعة 1");
  });

  it("renders a lazy portrait at a fixed aspect and the bio in description typography", () => {
    const html = renderToStaticMarkup(
      <AuthorPageView
        author={{
          ...author,
          photoUrl: "/media/authors/10/photo.abcdef0123456789.w360.webp",
          bioHtml: "<p>سيرة <strong>موثقة</strong></p>",
        }}
        listing={listing}
      />,
    );

    expect(html).toContain(
      'src="/media/authors/10/photo.abcdef0123456789.w360.webp"',
    );
    expect(html).toContain('loading="lazy"');
    expect(html).toContain('decoding="async"');
    expect(html).toContain("book-description");
    expect(html).toContain("<strong>موثقة</strong>");
    expect(html).not.toContain("&lt;strong&gt;");
  });

  it("keeps the seal placeholder when the author has no portrait or bio", () => {
    const html = renderToStaticMarkup(
      <AuthorPageView
        author={{ ...author, bio: null, bioHtml: null, bioExcerpt: null, photoUrl: null }}
        listing={listing}
      />,
    );

    expect(html).not.toContain("<img");
    expect(html).toContain("لا توجد سيرة مختصرة بعد.");
  });

  it("carries a canonical share head with OG image and Person schema", () => {
    const tags = authorMeta({
      data: {
        author,
        listing,
        canonicalPath: "/authors/abdellah-mrabet",
        origin: "https://dalfk.example",
      },
    } as never) as Array<Record<string, unknown>>;

    expect(tags).toContainEqual({
      tagName: "link",
      rel: "canonical",
      href: "https://dalfk.example/authors/abdellah-mrabet",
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
    expect(schema["@type"]).toBe("Person");
    expect(schema.name).toBe("عبد الله المرابط");
    expect(schema.alternateName).toBe("Abdellah Mrabet");
  });

  it("falls back to the seal share image for an author without a cover", () => {
    const tags = authorMeta({
      data: {
        author: { ...author, ogImageUrl: null },
        listing,
        canonicalPath: "/authors/abdellah-mrabet",
        origin: "https://dalfk.example",
      },
    } as never) as Array<Record<string, unknown>>;

    expect(tags).toContainEqual({
      property: "og:image",
      content: "https://dalfk.example/share-fallback.jpg",
    });
  });
});
