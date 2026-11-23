import {
  Form,
  Link,
  redirect,
  useLoaderData,
  useNavigation,
} from "react-router";

import { cx } from "@dalfk/ui";

import { ApiError, apiFetch } from "../lib/api";
import { ErrorPanel } from "./root";
import { adminStrings } from "../strings";

export type StockStateKey =
  | "available"
  | "on_order"
  | "out_of_print"
  | "unknown";

export interface AdminEditionSummary {
  id: number;
  slug: string;
  editionNumber: number;
  stockState: StockStateKey;
  isPublished: boolean;
  priceCentimes: number;
  printYear: number | null;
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

/**
 * The one row geometry. The skeleton and the real row share it verbatim, so a
 * load can never shift the list: same min height, same grid, same gaps.
 */
export const BOOK_ROW_CLASS =
  "grid min-h-[88px] grid-cols-1 content-center gap-1 border-b border-frame px-3 py-3 md:grid-cols-[minmax(0,1fr)_9rem_10rem_9rem] md:items-center md:gap-4";

const STOCK_LABELS: Record<StockStateKey, string> = {
  available: adminStrings.stockAvailable,
  on_order: adminStrings.stockOnOrder,
  out_of_print: adminStrings.stockOutOfPrint,
  unknown: adminStrings.stockUnknown,
};

const STOCK_TONES: Record<StockStateKey, string> = {
  available: "border-stock-available text-stock-available",
  on_order: "border-stock-on-order text-stock-on-order",
  out_of_print: "border-stock-out text-stock-out",
  unknown: "border-ink-faint text-ink-muted",
};

function queryString(page: number, query: string): string {
  const params = new URLSearchParams();
  const trimmed = query.trim().slice(0, 120);
  if (trimmed) params.set("q", trimmed);
  if (page > 1) params.set("page", String(page));
  const value = params.toString();
  return value ? `?${value}` : "";
}

/** Build the app-relative list URL, keeping the query and page shareable. */
export function booksPath(page: number, query: string): string {
  return `/books${queryString(page, query)}`;
}

export async function booksLoader({ request }: { request: Request }) {
  const url = new URL(request.url);
  const query = (url.searchParams.get("q") ?? "").trim();
  const rawPage = Number(url.searchParams.get("page") ?? "1");
  const page = Number.isFinite(rawPage) && rawPage >= 1 ? Math.floor(rawPage) : 1;

  try {
    return await apiFetch<AdminBooksPage>(
      `/api/admin/books${queryString(page, query)}`,
    );
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      throw redirect("/login");
    }
    throw error;
  }
}

export function BooksRouteBoundary() {
  return (
    <section>
      <ErrorPanel />
    </section>
  );
}

function StockBadge({ state }: { state: StockStateKey }) {
  return (
    <span
      className={cx(
        "inline-flex min-h-8 items-center border px-2 font-sans-ar text-label font-semibold",
        STOCK_TONES[state],
      )}
    >
      {STOCK_LABELS[state]}
    </span>
  );
}

function PublicationBadge({ published }: { published: boolean }) {
  return (
    <span
      className={cx(
        "inline-flex min-h-8 items-center border px-2 font-sans-ar text-label font-semibold",
        published
          ? "border-brand-700 bg-brand-50 text-brand-900"
          : "border-ink-faint text-ink-muted",
      )}
    >
      {published ? adminStrings.published : adminStrings.draft}
    </span>
  );
}

function BookRowView({ book }: { book: AdminBookRow }) {
  return (
    <li className={BOOK_ROW_CLASS}>
      <div className="min-w-0">
        <p className="font-naskh text-h3 font-bold text-ink">{book.titleAr}</p>
        {book.titleFr && (
          <p
            lang="fr"
            dir="ltr"
            className="mt-1 font-sans-latin text-meta text-ink-muted"
          >
            {book.titleFr}
          </p>
        )}
        <p className="mt-1 font-sans-ar text-meta text-ink-muted">
          {book.authorLine || adminStrings.noAuthor}
        </p>
      </div>

      <p className="font-sans-ar text-meta text-ink-muted">
        <span className="font-semibold text-ink">{adminStrings.category}: </span>
        {book.categoryName ?? adminStrings.noCategory}
      </p>

      <p className="font-sans-ar text-meta text-ink">
        {book.edition
          ? `${adminStrings.edition} ${book.edition.editionNumber}${
              book.edition.printYear ? ` · ${book.edition.printYear}` : ""
            }`
          : adminStrings.noEdition}
      </p>

      <div className="flex flex-wrap items-center gap-2">
        {book.edition && <StockBadge state={book.edition.stockState} />}
        <PublicationBadge published={book.edition?.isPublished ?? false} />
      </div>
    </li>
  );
}

/**
 * First-paint skeletons. Each block occupies the same line box as the real
 * content it replaces, so the switch to data is a paint, not a jump.
 */
export function BooksSkeleton() {
  return (
    <div aria-busy="true">
      <p role="status" className="sr-only">
        {adminStrings.loading}
      </p>
      <ul aria-hidden="true">
        {Array.from({ length: 6 }, (_, index) => (
          <li key={index} className={BOOK_ROW_CLASS}>
            <div className="min-w-0">
              <div className="h-6 w-3/4 bg-paper-tint" />
              <div className="mt-2 h-4 w-1/3 bg-paper-tint" />
              <div className="mt-2 h-4 w-1/2 bg-paper-tint" />
            </div>
            <div className="h-5 w-24 bg-paper-tint" />
            <div className="h-5 w-24 bg-paper-tint" />
            <div className="flex gap-2">
              <div className="h-8 w-20 bg-paper-tint" />
              <div className="h-8 w-16 bg-paper-tint" />
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function BooksHydrateFallback() {
  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-6">
      <div className="h-8 w-32 bg-paper-tint" />
      <div className="mt-4 h-14 w-full max-w-xl bg-paper-tint" />
      <div className="mt-6">
        <BooksSkeleton />
      </div>
    </div>
  );
}

export default function BooksRoute() {
  const data = useLoaderData<typeof booksLoader>();
  const navigation = useNavigation();
  const refreshing = navigation.state === "loading";
  const hasQuery = data.query !== "";
  const showEmpty = data.items.length === 0;

  return (
    <section aria-labelledby="books-title">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1
            id="books-title"
            className="font-naskh text-h1 font-bold text-brand-900"
          >
            {adminStrings.booksTitle}
          </h1>
          <p className="mt-1 font-sans-ar text-body text-ink-muted">
            {adminStrings.booksIntro}
          </p>
        </div>
        <p className="font-sans-ar text-meta text-ink-muted">
          {adminStrings.bookCount(data.totalItems)}
        </p>
      </div>

      <Form method="get" role="search" className="mt-4 flex flex-wrap gap-2">
        <label className="sr-only" htmlFor="books-search">
          {adminStrings.searchLabel}
        </label>
        <input
          id="books-search"
          key={data.query}
          name="q"
          type="search"
          defaultValue={data.query}
          placeholder={adminStrings.searchPlaceholder}
          className="min-h-14 min-w-0 flex-1 basis-64 border border-frame bg-paper px-3 font-sans-ar text-body text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus"
        />
        <button
          type="submit"
          className="inline-flex min-h-14 items-center justify-center border border-brand-700 bg-brand-700 px-5 font-sans-ar text-body font-semibold text-paper hover:bg-brand-900"
        >
          {adminStrings.search}
        </button>
        {hasQuery && (
          <Link
            to="/books"
            className="inline-flex min-h-14 items-center border border-frame px-4 font-sans-ar text-label font-semibold text-brand-700 hover:border-brand-500"
          >
            {adminStrings.clearSearch}
          </Link>
        )}
      </Form>

      {/* Fixed line height: a refresh announces itself without moving rows. */}
      <p
        role="status"
        aria-live="polite"
        className="mt-2 min-h-5 font-sans-ar text-meta text-ink-muted"
      >
        {refreshing ? adminStrings.refreshing : ""}
      </p>

      {showEmpty ? (
        <div className="mt-2 border border-frame bg-paper-tint p-6">
          <p className="font-naskh text-h3 font-bold text-ink">
            {adminStrings.emptyTitle}
          </p>
          <p className="mt-1 font-sans-ar text-body text-ink-muted">
            {adminStrings.emptyBody}
          </p>
          <Link
            to="/books"
            className="mt-4 inline-flex min-h-14 items-center border border-brand-700 px-4 font-sans-ar text-label font-semibold text-brand-700 hover:bg-brand-50"
          >
            {adminStrings.clearSearch}
          </Link>
        </div>
      ) : (
        <ul aria-label={adminStrings.booksTitle} className="mt-2">
          {data.items.map((book) => (
            <BookRowView key={book.id} book={book} />
          ))}
        </ul>
      )}

      <nav
        aria-label={adminStrings.paginationNav}
        className="mt-6 flex flex-wrap items-center justify-between gap-3"
      >
        <PageLink
          page={data.page - 1}
          query={data.query}
          disabled={data.page <= 1}
          label={adminStrings.previous}
        />
        <p className="font-sans-ar text-meta text-ink-muted">
          {adminStrings.pageOf(data.page, data.totalPages)}
        </p>
        <PageLink
          page={data.page + 1}
          query={data.query}
          disabled={data.page >= data.totalPages}
          label={adminStrings.next}
        />
      </nav>
    </section>
  );
}

function PageLink({
  page,
  query,
  disabled,
  label,
}: {
  page: number;
  query: string;
  disabled: boolean;
  label: string;
}) {
  if (disabled) {
    return (
      <span
        aria-disabled="true"
        className="inline-flex min-h-14 items-center border border-frame px-4 font-sans-ar text-label text-ink-faint"
      >
        {label}
      </span>
    );
  }
  return (
    <Link
      to={booksPath(page, query)}
      className="inline-flex min-h-14 items-center border border-frame px-4 font-sans-ar text-label font-semibold text-brand-700 hover:border-brand-500"
    >
      {label}
    </Link>
  );
}
