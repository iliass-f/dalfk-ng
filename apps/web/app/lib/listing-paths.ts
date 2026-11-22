/**
 * Public URL grammar for the prerendered catalog (Story 1.5).
 *
 * Pagination and stock filters live in the path rather than a query string:
 * the site is served by Caddy's `file_server`, so every crawlable view must
 * correspond to a file the builder can emit. A filter is a *view* of a
 * listing, so it canonicalises to the unfiltered path (see `canonicalPath`).
 */

import type { StockFilter } from "./listing-types";

export const STOCK_FILTERS: readonly StockFilter[] = [
  "available",
  "on-order",
  "out-of-print",
];

export interface ListingAddress {
  page: number;
  stock: StockFilter | null;
}

/** Parse `/catalog`'s or a category's splat: `page/2`, `stock/available/page/2`. */
export function parseListingSplat(splat: string | undefined): ListingAddress | null {
  const segments = (splat ?? "").split("/").filter(Boolean);
  let page = 1;
  let stock: StockFilter | null = null;

  let index = 0;
  if (segments[index] === "stock") {
    const candidate = segments[index + 1];
    if (!candidate || !STOCK_FILTERS.includes(candidate as StockFilter)) {
      return null;
    }
    stock = candidate as StockFilter;
    index += 2;
  }

  if (index < segments.length) {
    if (segments[index] !== "page") {
      return null;
    }
    const rawPage = segments[index + 1];
    if (!rawPage || !/^\d+$/.test(rawPage) || index + 1 !== segments.length - 1) {
      return null;
    }
    page = Number(rawPage);
    if (!Number.isSafeInteger(page) || page < 1) {
      return null;
    }
  }

  return { page, stock };
}

export function pageSuffix(page: number): string {
  return page <= 1 ? "" : `/page/${page}`;
}

export function stockSuffix(stock: StockFilter | null): string {
  return stock ? `/stock/${stock}` : "";
}

export interface TaxonomyAddress extends ListingAddress {
  slug: string;
}

/** Parse `/categories/<slug>/stock/x/page/2` into slug + listing address. */
export function parseTaxonomySplat(
  splat: string | undefined,
): TaxonomyAddress | null {
  const segments = (splat ?? "").split("/").filter(Boolean);
  const [slug, ...rest] = segments;
  if (!slug || !/^[a-z0-9-]+$/.test(slug)) {
    return null;
  }
  const address = parseListingSplat(rest.join("/"));
  if (!address) {
    return null;
  }
  return { slug, ...address };
}

export function catalogPath(page = 1, stock: StockFilter | null = null): string {
  return `/catalog${stockSuffix(stock)}${pageSuffix(page)}`;
}

export function categoryPath(
  slug: string,
  page = 1,
  stock: StockFilter | null = null,
): string {
  return `/categories/${slug}${stockSuffix(stock)}${pageSuffix(page)}`;
}

export function authorPath(slug: string, page = 1): string {
  return `/authors/${slug}${pageSuffix(page)}`;
}

/**
 * The one canonical URL for a listing view: the unfiltered page. Stock-filter
 * links carry `rel="nofollow, noindex"`-free markup but a canonical pointing
 * here, so Google sees one URL per set of books.
 */
export function canonicalCatalogPath(page: number): string {
  return catalogPath(page);
}

export function canonicalCategoryPath(slug: string, page: number): string {
  return categoryPath(slug, page);
}

export function canonicalAuthorPath(slug: string, page: number): string {
  return authorPath(slug, page);
}
