import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { SearchField } from "../app/components/search-field";
import type { BookCardPayload, SearchPayload } from "../app/lib/listing-types";
import { meta, SearchView } from "../app/routes/search";

const card: BookCardPayload = {
  slug: "code-civil-marocain-2024",
  url: "/books/code-civil-marocain-2024",
  titleAr: "القانون المدني المغربي",
  titleFr: null,
  authorLine: "عبد الله المرابط",
  authors: [{ slug: "abdellah-mrabet", nameAr: "عبد الله المرابط", nameFr: null }],
  category: { slug: "civil-law", nameAr: "القانون المدني" },
  coverUrl: null,
  priceCentimes: 12000,
  stockState: "available",
  editionNumber: 3,
  successorUrl: null,
  editions: [],
};

function results(overrides: Partial<SearchPayload> = {}): SearchPayload {
  return {
    query: "القانون المدني",
    totalItems: 2,
    groups: [
      { role: "code", count: 1, items: [card] },
      { role: "commentary", count: 1, items: [card] },
    ],
    suggestedCategories: [
      { slug: "civil-law", nameAr: "القانون المدني" },
      { slug: "obligations", nameAr: "الالتزامات والعقود" },
      { slug: "commercial", nameAr: "القانون التجاري" },
    ],
    ...overrides,
  };
}

const render = (props: {
  q: string;
  results: SearchPayload | null;
  error: "rate-limited" | "error" | null;
}) => renderToStaticMarkup(<SearchView {...props} />);

describe("legal-structure search page", () => {
  it("renders labeled groups with counts and cards", () => {
    const html = render({ q: "القانون المدني", results: results(), error: null });

    expect(html).toContain("نتائج البحث عن «القانون المدني»");
    expect(html).toContain("النصوص القانونية");
    expect(html).toContain("الشروح والتعليقات");
    expect(html).toContain("نتيجة واحدة");
    expect(html).toContain('href="/books/code-civil-marocain-2024"');
    expect(html.match(/role="status"/g) ?? []).toHaveLength(0);
  });

  it("echoes the query in the empty state with three categories and a browse CTA", () => {
    const html = render({
      q: "لايوجدكتاب",
      results: results({ query: "لايوجدكتاب", totalItems: 0, groups: [] }),
      error: null,
    });

    expect(html).toContain('role="status"');
    expect(html).toContain("لا نتائج لـ «لايوجدكتاب»");
    expect(html).toContain('href="/categories/civil-law"');
    expect(html).toContain('href="/categories/obligations"');
    expect(html).toContain('href="/categories/commercial"');
    expect(html).toContain("تصفّح كل الكتب");
  });

  it("starts with an honest prompt when no query was entered", () => {
    const html = render({ q: "", results: null, error: null });
    expect(html).toContain("اكتب اسم قانون أو موضوعًا للبحث.");
    expect(html).toContain('action="/search"');
  });

  it("throttles with a plain Arabic message and a retry path", () => {
    const html = render({
      q: "قانون",
      results: null,
      error: "rate-limited",
    });
    expect(html).toContain('role="alert"');
    expect(html).toContain("طلبات بحث كثيرة");
    expect(html).toContain("أعد المحاولة");
  });

  it("exposes the query in the URL and canonical head", () => {
    const tags = meta({
      data: {
        q: "القانون المدني",
        results: null,
        error: null,
        origin: "https://dalfk.example",
      },
    } as never) as Array<Record<string, unknown>>;

    expect(tags).toContainEqual({
      tagName: "link",
      rel: "canonical",
      href: "https://dalfk.example/search?q=%D8%A7%D9%84%D9%82%D8%A7%D9%86%D9%88%D9%86%20%D8%A7%D9%84%D9%85%D8%AF%D9%86%D9%8A",
    });
    expect(
      tags.some(
        (tag) =>
          String(tag.title ?? "").includes("القانون المدني"),
      ),
    ).toBe(true);
  });

  it("puts the query in the header form as a plain shareable GET", () => {
    const html = renderToStaticMarkup(<SearchField />);
    expect(html).toContain('action="/search"');
    expect(html).toContain('method="get"');
    expect(html).toContain('name="q"');
    expect(html).toContain("ابحث في فهرس الكتب");
  });
});
