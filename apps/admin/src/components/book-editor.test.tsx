import { renderToStaticMarkup } from "react-dom/server";
import { createRoutesStub } from "react-router";
import { describe, expect, it } from "vitest";

import { BookEditor } from "./book-editor";
import type { AdminBookDetail, AdminOptions } from "../lib/admin-types";

const book: AdminBookDetail = {
  id: 1,
  titleAr: "القانون المدني المغربي",
  titleFr: "Le Code civil marocain",
  description: "<p>شرح</p>",
  categoryId: 1,
  categoryName: "القانون المدني",
  authors: [{ id: 1, nameAr: "عبد الله المرابط", nameFr: null }],
  attributionKind: "published_by",
  attributionName: null,
  legalRole: "commentary",
  edition: {
    id: 10,
    slug: "code-civil-2024",
    editionNumber: 3,
    printDate: "2024-06-15",
    priceCentimes: 12000,
    stockState: "available",
    isbn: "9789954120193",
    pageCount: 610,
    widthMm: 170,
    heightMm: 240,
    isPublished: true,
    isCurrent: true,
  },
  editionCount: 3,
};

const options: AdminOptions = {
  authors: [{ id: 1, nameAr: "عبد الله المرابط", nameFr: null }],
  categories: [{ id: 1, nameAr: "القانون المدني", nameFr: "Droit civil" }],
};

describe("editor smoke", () => {
  it("renders the Arabic form without runtime errors", () => {
    const Stub = createRoutesStub([
      { path: "/", Component: () => <BookEditor book={book} options={options} /> },
    ]);
    const html = renderToStaticMarkup(<Stub />);
    expect(html).toContain("بيانات الكتاب");
    expect(html).toContain("بيانات الطبعة");
    expect(html).toContain("احفظ التعديلات");
    // A published edition offers the Story 2.4 clone action.
    expect(html).toContain("نسخة جديدة");
    // The Scanner Bridge section is present on an edition (Story 2.5).
    expect(html).toContain("أصول الطبعة والماسح الضوئي");
    // Arabic fields are RTL; French/ISBN controls carry their own LTR.
    expect(html).toContain('dir="rtl"');
    expect(html).toContain('dir="ltr"');
    // The admin target floor is applied to the editor controls.
    expect(html).toContain("min-h-14");
  });
});
