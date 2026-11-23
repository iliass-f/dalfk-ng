import { describe, expect, it } from "vitest";

import type { AdminBookDetail } from "./admin-types";
import {
  buildUpdatePayload,
  SERVER_FIELD_TO_FORM,
  toFormValues,
} from "./editor-form";

const book: AdminBookDetail = {
  id: 7,
  titleAr: "القانون المدني المغربي",
  titleFr: "Le Code civil marocain",
  description: "<p>شرح تحليلي</p>",
  categoryId: 1,
  categoryName: "القانون المدني",
  authors: [{ id: 3, nameAr: "عبد الله المرابط", nameFr: null }],
  attributionKind: "published_by",
  attributionName: null,
  legalRole: "commentary",
  edition: {
    id: 11,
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

describe("editor form conversion", () => {
  it("shows centimes as dirhams in the form", () => {
    expect(toFormValues(book).priceMad).toBe(120);
  });

  it("sends integer centimes, never a float", () => {
    const values = { ...toFormValues(book), priceMad: 12.34 };
    const payload = buildUpdatePayload(values, book.edition);
    expect(payload.edition?.price_centimes).toBe(1234);
    expect(Number.isInteger(payload.edition?.price_centimes)).toBe(true);
  });

  it("omits the attribution name when we published the work", () => {
    const values = {
      ...toFormValues(book),
      attributionKind: "published_by" as const,
      attributionName: "اسم قديم",
    };
    expect(buildUpdatePayload(values, book.edition).attribution_name).toBeNull();
  });

  it("requires and sends the attribution name for distributed works", () => {
    const values = {
      ...toFormValues(book),
      attributionKind: "distributed_for" as const,
      attributionName: "  دار النشر الأخرى  ",
    };
    expect(buildUpdatePayload(values, book.edition).attribution_name).toBe(
      "دار النشر الأخرى",
    );
  });

  it("maps server field errors onto the camelCase form controls", () => {
    expect(SERVER_FIELD_TO_FORM.title_ar).toBe("titleAr");
    expect(SERVER_FIELD_TO_FORM.stock_state).toBe("stockState");
    expect(SERVER_FIELD_TO_FORM.price_centimes).toBe("priceMad");
  });
});
