/**
 * Build-time client for the read-only internal API (`/api/internal/*`).
 *
 * Loaders and the prerender path list run in Node during `react-router build`
 * — never in a browser. Caddy answers the prefix with 404 publicly, so these
 * functions are only ever reached from the compose network or local dev.
 */

import type {
  AuthorDetailPayload,
  AuthorPayload,
  BookDetailPayload,
  CategoryPayload,
  ListingPayload,
  RebuildStatePayload,
  SiteAssetPayload,
  SitemapPayload,
  StockFilter,
  WhatsNewPayload,
} from "./listing-types";

const DEFAULT_BASE_URL = "http://127.0.0.1:8000";

export function internalApiBaseUrl(): string {
  return process.env.DALFK_INTERNAL_API_URL || DEFAULT_BASE_URL;
}

function internalToken(): string | undefined {
  const token = process.env.DALFK_INTERNAL_API_TOKEN;
  return token && token.length > 0 ? token : undefined;
}

export async function internalGet<T>(path: string): Promise<T> {
  const url = new URL(path, internalApiBaseUrl());
  const headers: Record<string, string> = { Accept: "application/json" };
  const token = internalToken();
  if (token) {
    headers["X-Internal-Token"] = token;
  }

  const response = await fetch(url, { headers });
  if (!response.ok) {
    throw new InternalApiError(response.status, path);
  }
  return (await response.json()) as T;
}

export class InternalApiError extends Error {
  constructor(
    readonly status: number,
    readonly path: string,
  ) {
    super(`internal API ${path} answered ${status}`);
    this.name = "InternalApiError";
  }
}

export interface ListingQuery {
  page?: number;
  stock?: StockFilter | null;
  category?: string;
  author?: string;
}

export function fetchListing(query: ListingQuery = {}): Promise<ListingPayload> {
  const params = new URLSearchParams();
  if (query.page && query.page > 1) params.set("page", String(query.page));
  if (query.stock) params.set("stock", query.stock);
  if (query.category) params.set("category", query.category);
  if (query.author) params.set("author", query.author);
  const suffix = params.toString();
  return internalGet<ListingPayload>(
    `/api/internal/catalog${suffix ? `?${suffix}` : ""}`,
  );
}

export async function fetchCategories(): Promise<CategoryPayload[]> {
  const payload = await internalGet<{ items: CategoryPayload[] }>(
    "/api/internal/categories",
  );
  return payload.items;
}

export function fetchCategory(slug: string): Promise<CategoryPayload> {
  return internalGet<CategoryPayload>(
    `/api/internal/categories/${encodeURIComponent(slug)}`,
  );
}

export async function fetchAuthors(): Promise<AuthorPayload[]> {
  const payload = await internalGet<{ items: AuthorPayload[] }>(
    "/api/internal/authors",
  );
  return payload.items;
}

export function fetchAuthor(slug: string): Promise<AuthorDetailPayload> {
  return internalGet<AuthorDetailPayload>(
    `/api/internal/authors/${encodeURIComponent(slug)}`,
  );
}

export function fetchBook(slug: string): Promise<BookDetailPayload> {
  return internalGet<BookDetailPayload>(
    `/api/internal/books/${encodeURIComponent(slug)}`,
  );
}

export function fetchSitemap(): Promise<SitemapPayload> {
  return internalGet<SitemapPayload>("/api/internal/sitemap");
}

export function fetchRebuildState(): Promise<RebuildStatePayload> {
  return internalGet<RebuildStatePayload>("/api/internal/rebuild-state");
}

export function fetchWhatsNew(): Promise<WhatsNewPayload> {
  return internalGet<WhatsNewPayload>("/api/internal/whats-new");
}

/** One site-owned pipeline asset (Story 1.17); 404 until it is migrated. */
export function fetchSiteAsset(key: string): Promise<SiteAssetPayload> {
  return internalGet<SiteAssetPayload>(
    `/api/internal/site-assets/${encodeURIComponent(key)}`,
  );
}

/** Absolute origin used for canonical links, OG tags and the sitemap. */
export function publicOrigin(): string {
  return (process.env.DALFK_PUBLIC_ORIGIN || "http://localhost:8443").replace(
    /\/+$/,
    "",
  );
}
