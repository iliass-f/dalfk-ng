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

/** The Edition Passport's four states (the component's vocabulary). */
export type PassportState =
  | "current"
  | "superseded"
  | "unlinked"
  | "out-of-print";

export interface EditionSuccessor {
  slug: string;
  url: string;
  editionNumber: number;
}

export interface JacketShot {
  kind: "front" | "back";
  url: string;
}

/**
 * One public edition page (Story 1.6): the nine FR-2 fields plus the
 * Edition Passport truth. Story 1.7 adds the sanitized description and the
 * watermarked inspection assets (jacket shots + summary PDF).
 */
export interface BookDetailPayload {
  slug: string;
  url: string;
  canonicalPath: string;
  titleAr: string;
  titleFr: string | null;
  /** Already sanitized server-side against the story's allow-list. */
  descriptionHtml: string | null;
  authorLine: string;
  authors: AuthorRef[];
  category: { slug: string; nameAr: string } | null;
  coverUrl: string | null;
  coverBackUrl: string | null;
  jacketShots: JacketShot[];
  summaryUrl: string | null;
  priceCentimes: number;
  /** `unknown` only appears if a published edition slipped past the draft gate. */
  stockState: StockFilter | "unknown";
  editionNumber: number;
  printDate: string | null;
  printYear: number | null;
  pageCount: number | null;
  isbn: string | null;
  dimensions: { widthMm: number | null; heightMm: number | null };
  attributionKind: "published_by" | "distributed_for" | "co_published";
  attributionName: string | null;
  isCurrent: boolean;
  passportState: PassportState;
  archiveYear: number | null;
  successor: EditionSuccessor | null;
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
