/**
 * The JSON contract of `/api/internal/*` (Story 1.5).
 *
 * These types mirror the Python payloads exactly; the builder renders every
 * public page from them, so a field rename here is a build-time failure, not
 * a runtime surprise. Values use the URL vocabulary of the public site:
 * stock states are hyphenated (`on-order`) even though the database stores
 * snake_case, because these strings are also link segments.
 */

export type StockFilter = "available" | "on-order" | "out-of-print";

export interface BookCardPayload {
  slug: string;
  url: string;
  titleAr: string;
  titleFr: string | null;
  authorLine: string;
  authors: AuthorRef[];
  category: { slug: string; nameAr: string } | null;
  coverUrl: string | null;
  priceCentimes: number;
  stockState: StockFilter;
  editionNumber: number;
  successorUrl: string | null;
}

export interface AuthorRef {
  slug: string;
  nameAr: string;
  nameFr: string | null;
}

export interface ListingPayload {
  generatedAt: string;
  page: number;
  perPage: number;
  totalItems: number;
  totalPages: number;
  stockFilter: StockFilter | null;
  stockCounts: Record<StockFilter, number>;
  items: BookCardPayload[];
}

export interface CategoryPayload {
  slug: string;
  nameAr: string;
  nameFr: string | null;
  bookCount: number;
}

export interface AuthorPayload {
  slug: string;
  nameAr: string;
  nameFr: string | null;
  bio: string | null;
  photoUrl: string | null;
  bookCount: number;
}

export interface SitemapPayload {
  generatedAt: string;
  paths: string[];
}

export interface RebuildStatePayload {
  revision: string;
  latestChangeAt: string | null;
  ingestActive: boolean;
}
