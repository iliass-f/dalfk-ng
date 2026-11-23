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

export interface EditionReference {
  slug: string;
  url: string;
  editionNumber: number;
  isCurrent: boolean;
  printYear: number | null;
}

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
  /** Every published edition of the work, newest first (Story 1.8). */
  editions: EditionReference[];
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
  /** Plain-text, word-bounded excerpt for meta/OG descriptions. */
  descriptionExcerpt: string | null;
  authorLine: string;
  authors: AuthorRef[];
  category: { slug: string; nameAr: string } | null;
  coverUrl: string | null;
  coverBackUrl: string | null;
  /** 1200px JPEG sibling for WhatsApp/OG unfurls. */
  ogImageUrl: string | null;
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

/** One author page's share surface (Story 1.8). */
export interface AuthorDetailPayload extends AuthorPayload {
  /** Sanitized description HTML for `.book-description` (Story 1.14). */
  bioHtml: string | null;
  bioExcerpt: string | null;
  /** First published work's 1200px cover JPEG, for the share card. */
  ogImageUrl: string | null;
}

/** Story 1.16's type-ahead payload (books + authors, same normalization). */
export interface SuggestBookPayload {
  slug: string;
  url: string;
  titleAr: string;
  authorLine: string;
  coverUrl: string | null;
}

export interface SuggestAuthorPayload {
  slug: string;
  url: string;
  nameAr: string;
  nameFr: string | null;
}

export interface SuggestPayload {
  query: string;
  books: SuggestBookPayload[];
  authors: SuggestAuthorPayload[];
}

export interface SitemapPayload {
  generatedAt: string;
  /** Canonical URLs only — what sitemap.xml lists. */
  paths: string[];
  /** Every servable page the builder must emit (canonical + stock views). */
  prerender?: string[];
}

export type WhatsNewKind = "new-edition" | "restock";

export interface WhatsNewEntry {
  date: string;
  kind: WhatsNewKind;
  book: BookCardPayload;
}

/** The home page's dated 30-day shelf (Story 1.10). */
export interface WhatsNewPayload {
  generatedAt: string;
  windowDays: number;
  entries: WhatsNewEntry[];
}

export type LegalRole = "code" | "commentary" | "doctrine";

export interface SearchGroupPayload {
  role: LegalRole;
  count: number;
  items: BookCardPayload[];
}

export interface SuggestedCategory {
  slug: string;
  nameAr: string;
}

/** `GET /api/search` — grouped by the law's structure, with counts. */
export interface SearchPayload {
  query: string;
  totalItems: number;
  groups: SearchGroupPayload[];
  suggestedCategories: SuggestedCategory[];
}

export interface RebuildStatePayload {
  revision: string;
  latestChangeAt: string | null;
  ingestActive: boolean;
}

/**
 * A site-owned image that went through the media pipeline (Story 1.17).
 * `url` is the hash-versioned stored path; `width`/`height` are its intrinsic
 * size, so the About page reserves the right box before the image loads.
 */
export interface SiteAssetPayload {
  key: string;
  url: string;
  /** The pipeline's JPEG sibling — the WhatsApp-safe share image. */
  ogUrl?: string | null;
  width: number | null;
  height: number | null;
  verified: boolean;
}
