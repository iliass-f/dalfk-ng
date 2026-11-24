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

export type MediaKindKey = "cover_front" | "cover_back" | "summary";

export type IngestStatusKey = "pending" | "processing" | "done" | "failed";

export interface IngestJobError {
  code: string;
  message_ar: string;
  cause_ar: string;
  next_step_ar: string;
}

export interface IngestJobResult {
  hash?: string | null;
  primary_url?: string | null;
  byte_size?: number | null;
  width?: number | null;
  height?: number | null;
  page_count?: number | null;
  watermark_verified?: boolean;
}

export interface IngestJob {
  id: number;
  edition_id: number | null;
  media_kind: MediaKindKey;
  status: IngestStatusKey;
  attempts: number;
  max_attempts: number;
  can_retry: boolean;
  watermark_verified: boolean;
  error: IngestJobError | null;
  result: IngestJobResult | null;
  created_at: string | null;
  finished_at: string | null;
}

export interface EditionMediaPayload {
  editionId: number;
  media: {
    coverFront: string | null;
    coverBack: string | null;
    summary: string | null;
  };
  jobs: IngestJob[];
}


export interface StaffAccountSummary {
  id: number;
  accountName: string;
  isActive: boolean;
  canManageUsers: boolean;
  hasTotp: boolean;
  lastLoginAt: string | null;
}

export interface AccountsPayload {
  items: StaffAccountSummary[];
}

export interface AccountQrPayload {
  account: StaffAccountSummary;
  qr: string;
}

/** Story 4.2 — one event kind's count and latest occurrence. */
export interface StatsEventRow {
  event: string;
  count: number;
  lastAt: string | null;
}

export interface AdminStatsPayload {
  generatedAt: string;
  analytics: {
    total: number;
    events: StatsEventRow[];
  };
  catalog: {
    total: number;
    events: StatsEventRow[];
  };
}

/** Story 4.3 — the owner's backup status screen. */
export interface BackupRecordCounts {
  [table: string]: number;
}

export interface BackupLastRun {
  at: string;
  ok: boolean;
  artifact: string | null;
  sizeBytes: number;
  counts: BackupRecordCounts;
  mediaFileCount?: number;
}

export interface BackupFailure {
  at: string;
  code: string;
  messageAr: string;
}

export interface BackupRestoreTest {
  at: string;
  ok: boolean;
  counts: BackupRecordCounts;
  sampleSize: number;
  readable: number;
  artifact?: string | null;
  messageAr: string | null;
}

export interface BackupOffsiteSync {
  at: string;
  ok: boolean;
  messageAr: string | null;
}

export interface BackupStatusPayload {
  generatedAt: string;
  nextScheduledAt: string;
  backupCount: number;
  totalBytes: number;
  retention: { localDays: number; offsiteDays: number };
  lastBackup: BackupLastRun | null;
  lastFailure: BackupFailure | null;
  lastRestoreTest: BackupRestoreTest | null;
  lastOffsiteSync: BackupOffsiteSync | null;
}

/** Story 5.1 — the Order Ledger's one row and quick-add shapes. */
export type OrderSourceKey = "web" | "whatsapp" | "phone";
export type OrderStateKey =
  | "new"
  | "contacted"
  | "prepared"
  | "done"
  | "cancelled";

export interface OrderLineItem {
  title: string;
  bookId: number | null;
  quantity: number;
  unitPriceCentimes: number;
  lineTotalCentimes: number;
}

export interface LedgerCustomerOrder {
  id: number;
  title: string;
  source: OrderSourceKey;
  state: OrderStateKey;
  totalCentimes: number;
  createdAt: string | null;
}

export interface LedgerOrder {
  id: number;
  title: string;
  name: string | null;
  /** Null after a deletion request: the order survives, the identity does not. */
  phone: string | null;
  city: string | null;
  note: string | null;
  source: OrderSourceKey;
  state: OrderStateKey;
  totalCentimes: number;
  lineItems: OrderLineItem[];
  createdAt: string | null;
  updatedAt: string | null;
  contactedAt: string | null;
  preparedAt: string | null;
  doneAt: string | null;
  cancelledAt: string | null;
  cancelReason: string | null;
  isStale: boolean;
  /** Story 5.9 — stamped when the personal identifiers were removed. */
  anonymizedAt?: string | null;
  /**
   * Story 5.6 — the number's other orders (newest first) and its lifetime
   * count. Optional because the quick-add/transition responses are single
   * orders; the ledger list always carries them.
   */
  customerHistory?: LedgerCustomerOrder[];
  customerOrderCount?: number;
}

export interface LedgerPayload {
  items: LedgerOrder[];
  empty: boolean;
}

export interface OrderBookOption {
  id: number;
  titleAr: string;
  titleFr: string | null;
  priceCentimes: number | null;
}

export interface OrderBookOptionsPayload {
  items: OrderBookOption[];
}

/** The quick-add form's user-facing (dirham) values before centime conversion. */
export interface OrderQuickAddValues {
  title: string;
  quantity: number;
  priceMad: number;
  phone: string;
  city: string;
  note: string;
  source: "phone" | "whatsapp";
  bookId: number | null;
}

export interface OrderQuickAddBody {
  title: string;
  quantity: number;
  unit_price_centimes: number;
  phone: string;
  city: string | null;
  note: string | null;
  source: "phone" | "whatsapp";
  book_id: number | null;
  confirm_duplicate: boolean;
}
