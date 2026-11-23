/** Shared shapes for the admin API (Stories 2.2–2.3). */

export type StockStateKey =
  | "available"
  | "on_order"
  | "out_of_print"
  | "unknown";

export type AttributionKindKey =
  | "published_by"
  | "distributed_for"
  | "co_published";

export type LegalRoleKey = "code" | "commentary" | "doctrine";

export interface AuthorOption {
  id: number;
  nameAr: string;
  nameFr: string | null;
}

export interface CategoryOption {
  id: number;
  nameAr: string;
  nameFr: string | null;
}

export interface AdminOptions {
  authors: AuthorOption[];
  categories: CategoryOption[];
}

export interface AdminEditionSummary {
  id: number;
  slug: string;
  editionNumber: number;
  stockState: StockStateKey;
  isPublished: boolean;
  priceCentimes: number;
  printYear: number | null;
}

export interface AdminEditionDetail {
  id: number;
  slug: string;
  editionNumber: number;
  printDate: string | null;
  priceCentimes: number;
  stockState: StockStateKey;
  isbn: string | null;
  pageCount: number | null;
  widthMm: number | null;
  heightMm: number | null;
  isPublished: boolean;
  isCurrent: boolean;
}

export interface AdminBookRow {
  id: number;
  titleAr: string;
  titleFr: string | null;
  authorLine: string;
  categoryName: string | null;
  editionCount: number;
  edition: AdminEditionSummary | null;
  updatedAt: string | null;
}

export interface AdminBooksPage {
  items: AdminBookRow[];
  page: number;
  perPage: number;
  totalItems: number;
  totalPages: number;
  query: string;
}

export interface AdminBookDetail {
  id: number;
  titleAr: string;
  titleFr: string | null;
  description: string;
  categoryId: number | null;
  categoryName: string | null;
  authors: AuthorOption[];
  attributionKind: AttributionKindKey;
  attributionName: string | null;
  legalRole: LegalRoleKey;
  edition: AdminEditionDetail | null;
  editionCount: number;
}

/** The atomic save payload: the work and its latest edition in one call. */
export interface AdminBookUpdate {
  title_ar: string;
  title_fr: string | null;
  description: string | null;
  category_id: number | null;
  author_ids: number[];
  attribution_kind: AttributionKindKey;
  attribution_name: string | null;
  legal_role: LegalRoleKey;
  edition: {
    edition_number: number;
    price_centimes: number;
    print_date: string | null;
    stock_state: StockStateKey;
    isbn: string | null;
    page_count: number | null;
    width_mm: number | null;
    height_mm: number | null;
  } | null;
}
