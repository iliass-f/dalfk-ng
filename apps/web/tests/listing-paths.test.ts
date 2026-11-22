import { describe, expect, it } from "vitest";

import {
  authorPath,
  canonicalCatalogPath,
  catalogPath,
  categoryPath,
  parseListingSplat,
  parseTaxonomySplat,
} from "../app/lib/listing-paths";

describe("catalog URL grammar", () => {
  it("builds path-based pagination and stock views", () => {
    expect(catalogPath()).toBe("/catalog");
    expect(catalogPath(2)).toBe("/catalog/page/2");
    expect(catalogPath(1, "available")).toBe("/catalog/stock/available");
    expect(catalogPath(3, "out-of-print")).toBe(
      "/catalog/stock/out-of-print/page/3",
    );
    expect(categoryPath("tax")).toBe("/categories/tax");
    expect(categoryPath("tax", 2, "on-order")).toBe(
      "/categories/tax/stock/on-order/page/2",
    );
    expect(authorPath("omar-tazi", 2)).toBe("/authors/omar-tazi/page/2");
  });

  it("parses the splat back into a listing address", () => {
    expect(parseListingSplat(undefined)).toEqual({ page: 1, stock: null });
    expect(parseListingSplat("page/4")).toEqual({ page: 4, stock: null });
    expect(parseListingSplat("stock/on-order")).toEqual({
      page: 1,
      stock: "on-order",
    });
    expect(parseListingSplat("stock/on-order/page/2")).toEqual({
      page: 2,
      stock: "on-order",
    });

    expect(parseListingSplat("stock/imaginary")).toBeNull();
    expect(parseListingSplat("page/zero")).toBeNull();
    expect(parseListingSplat("page/0")).toBeNull();
    expect(parseListingSplat("stock/available/extra")).toBeNull();
  });

  it("parses a taxonomy slug plus its listing address", () => {
    expect(parseTaxonomySplat("tax")).toEqual({
      slug: "tax",
      page: 1,
      stock: null,
    });
    expect(parseTaxonomySplat("tax/page/2")).toEqual({
      slug: "tax",
      page: 2,
      stock: null,
    });
    expect(parseTaxonomySplat("tax/stock/available")).toEqual({
      slug: "tax",
      page: 1,
      stock: "available",
    });

    expect(parseTaxonomySplat(undefined)).toBeNull();
    expect(parseTaxonomySplat("Tax")).toBeNull();
    expect(parseTaxonomySplat("tax/nonsense")).toBeNull();
  });

  it("canonicalises a filtered view to the unfiltered page", () => {
    expect(canonicalCatalogPath(1)).toBe("/catalog");
    expect(canonicalCatalogPath(2)).toBe("/catalog/page/2");
  });
});
