import { useCallback, useEffect, useRef, useState } from "react";
import type { RefObject } from "react";
import { useFetcher, useInRouterContext } from "react-router";

import { formatArabicDate } from "~/lib/format";
import type {
  BookCardPayload,
  ListingPayload,
  StockFilter,
} from "~/lib/listing-types";
import { BookGrid } from "./book-grid";
import { Pagination } from "./pagination";
import { filterStrings, listingStrings } from "./pagination.strings";

export interface ListingViewProps {
  heading: string;
  headingId: string;
  intro?: string;
  listing: ListingPayload;
  hrefForPage: (page: number) => string;
  hrefForFilter: (stock: StockFilter | null) => string;
  browseHref: string;
  /** Author pages are works lists without a stock view. */
  showFilters?: boolean;
  /** Show each work's published edition strip (author pages). */
  showEditions?: boolean;
  /** Use h2 when another h1 already leads the page (author header). */
  headingLevel?: 1 | 2;
}

interface ListingFetcherData {
  listing: ListingPayload;
}

interface ListingBodyProps extends ListingViewProps {
  items: BookCardPayload[];
  latestPage: number;
  canLoadMore: boolean;
  loading?: boolean;
  loadError?: boolean;
  announcement?: string;
  sentinelRef?: RefObject<HTMLDivElement | null>;
  onRetry?: () => void;
}

const FILTER_LABELS: Array<[StockFilter | null, string]> = [
  [null, filterStrings.all],
  ["available", filterStrings.available],
  ["on-order", filterStrings.onOrder],
  ["out-of-print", filterStrings.outOfPrint],
];

/**
 * One listing surface shared by the catalog, category and author pages.
 *
 * The initial HTML is complete on its own: the BookCards, stock filters and
 * plain anchor pagination are server-rendered. Inside the hydrated router the
 * component additionally appends the next page when a sentinel reaches the
 * viewport (Story 1.15), fetching the **existing** prerendered `.data` payload
 * — there is no new API and no replacement for the pagination links.
 */
export function ListingView(props: ListingViewProps) {
  // Outside a data router (unit tests render static markup) there is nothing
  // to fetch; keep the complete no-JS body and skip the fetcher entirely.
  const inRouter = useInRouterContext();
  if (!inRouter) {
    return (
      <ListingBody
        {...props}
        items={props.listing.items}
        latestPage={props.listing.page}
        canLoadMore={false}
      />
    );
  }
  return <InteractiveListingView {...props} />;
}

function InteractiveListingView(props: ListingViewProps) {
  const { listing, hrefForPage } = props;
  const fetcher = useFetcher<ListingFetcherData>();
  const [items, setItems] = useState<BookCardPayload[]>(listing.items);
  const [latestPage, setLatestPage] = useState(listing.page);
  const [announcement, setAnnouncement] = useState("");
  const [loadError, setLoadError] = useState(false);
  const sentinelRef = useRef<HTMLDivElement>(null);
  const pendingPage = useRef<number | null>(null);
  const loading = fetcher.state !== "idle";
  const canLoadMore = latestPage < listing.totalPages;

  // A client navigation to another listing page (or filter) replaces the
  // route loader data; start that view at its own first page.
  useEffect(() => {
    setItems(listing.items);
    setLatestPage(listing.page);
    setAnnouncement("");
    setLoadError(false);
    pendingPage.current = null;
  }, [listing.page, listing.items]);

  const loadNext = useCallback(() => {
    if (loading || latestPage >= listing.totalPages) return;
    const page = latestPage + 1;
    pendingPage.current = page;
    setLoadError(false);
    void fetcher
      .load(hrefForPage(page))
      .catch(() => setLoadError(true));
  }, [fetcher, hrefForPage, latestPage, listing.totalPages, loading]);

  // The fetcher returns exactly the loader data the prerender emitted for
  // that page. Append it, dedupe defensively, and record the URL entry.
  useEffect(() => {
    if (fetcher.state !== "idle" || !fetcher.data) return;
    const incoming = fetcher.data.listing;
    if (!incoming || incoming.page !== pendingPage.current) return;
    pendingPage.current = null;

    setItems((current) => {
      const seen = new Set(current.map((item) => item.slug));
      return [
        ...current,
        ...incoming.items.filter((item) => !seen.has(item.slug)),
      ];
    });
    setLatestPage(
      incoming.items.length === 0 ? listing.totalPages : incoming.page,
    );
    setAnnouncement(
      incoming.items.length === 0
        ? ""
        : listingStrings.moreLoaded(incoming.items.length, incoming.page),
    );
    setLoadError(false);

    const nextHref = hrefForPage(incoming.page);
    window.history.pushState(
      {
        ...window.history.state,
        dalfkInfinitePage: incoming.page,
      },
      "",
      nextHref,
    );
  }, [fetcher.state, fetcher.data, hrefForPage, listing.totalPages]);

  // A fetcher request that settles without the expected page is a real
  // failure (a stale static build, a dropped network). Keep the next step
  // visible and retryable; never silently stop.
  useEffect(() => {
    if (fetcher.state === "idle" && pendingPage.current !== null) {
      pendingPage.current = null;
      setLoadError(true);
    }
  }, [fetcher.state, fetcher.data]);

  useEffect(() => {
    const node = sentinelRef.current;
    if (!node || !canLoadMore || loadError) return;
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) loadNext();
      },
      { rootMargin: "320px 0px" },
    );
    observer.observe(node);
    return () => observer.disconnect();
  }, [canLoadMore, loadError, loadNext]);

  return (
    <ListingBody
      {...props}
      items={items}
      latestPage={latestPage}
      canLoadMore={canLoadMore}
      loading={loading}
      loadError={loadError}
      announcement={announcement}
      sentinelRef={sentinelRef}
      onRetry={loadNext}
    />
  );
}

function ListingBody({
  heading,
  headingId,
  intro,
  listing,
  hrefForPage,
  hrefForFilter,
  browseHref,
  showFilters = true,
  showEditions = false,
  headingLevel = 1,
  items,
  latestPage,
  canLoadMore,
  loading = false,
  loadError = false,
  announcement = "",
  sentinelRef,
  onRetry,
}: ListingBodyProps) {
  const generated = formatArabicDate(listing.generatedAt);
  const isEmpty = items.length === 0;
  const from = (listing.page - 1) * listing.perPage + 1;
  const to = Math.min(from + items.length - 1, listing.totalItems);
  const Heading = headingLevel === 2 ? "h2" : "h1";

  return (
    <section aria-labelledby={headingId}>
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <Heading id={headingId} className="text-h1 font-bold text-brand-900">
            {heading}
          </Heading>
          {intro && <p className="mt-1 text-body text-ink-muted">{intro}</p>}
        </div>
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
          <a
            href="/#whats-new"
            className="font-sans-ar text-label font-semibold text-brand-700 underline underline-offset-2 hover:text-brand-900"
          >
            {listingStrings.whatsNew}
          </a>
          <p className="font-sans-ar text-micro text-ink-faint">
            {listingStrings.updated(generated)}
          </p>
        </div>
      </div>

      {showFilters && (
        <nav aria-label={filterStrings.navLabel} className="mt-6">
          <ul className="flex flex-wrap gap-2 font-sans-ar text-label">
            {FILTER_LABELS.map(([value, label]) => {
              const active = listing.stockFilter === value;
              const count =
                value === null
                  ? listing.stockCounts.available +
                    listing.stockCounts["on-order"] +
                    listing.stockCounts["out-of-print"]
                  : listing.stockCounts[value];
              return (
                <li key={value ?? "all"}>
                  <a
                    href={hrefForFilter(value)}
                    aria-current={active ? "page" : undefined}
                    className={
                      active
                        ? "inline-flex min-h-11 items-center gap-1 border border-brand-700 bg-brand-700 px-3 font-semibold text-paper"
                        : "inline-flex min-h-11 items-center gap-1 border border-frame px-3 text-ink hover:border-brand-500 hover:text-brand-700"
                    }
                  >
                    <span>{label}</span>
                    <span className="text-micro" aria-hidden="true">
                      ({count})
                    </span>
                  </a>
                </li>
              );
            })}
          </ul>
        </nav>
      )}

      {isEmpty ? (
        <div
          role="status"
          className="mt-8 border border-frame bg-paper-tint p-6"
        >
          <h2 className="text-h2 font-bold text-ink">
            {listingStrings.emptyTitle}
          </h2>
          <p className="mt-2 text-body text-ink-muted">
            {listing.stockFilter
              ? listingStrings.emptyFiltered(generated)
              : listingStrings.emptyDated(generated)}
          </p>
          <a
            href={browseHref}
            className="mt-4 inline-flex min-h-11 items-center border border-brand-700 px-4 font-sans-ar text-label font-semibold text-brand-700 hover:bg-brand-50"
          >
            {listingStrings.browse}
          </a>
        </div>
      ) : (
        <>
          <p className="mt-4 font-sans-ar text-meta text-ink-faint">
            {listingStrings.showing(from, to, listing.totalItems)}
          </p>
          <div className="mt-4">
            <BookGrid
              items={items}
              priorityCount={4}
              showEditions={showEditions}
            />
          </div>

          {canLoadMore && (
            <div
              ref={sentinelRef}
              data-infinite-sentinel
              aria-hidden="true"
              className="h-px w-full"
            />
          )}

          {loading && (
            <p
              data-infinite-loading
              role="status"
              aria-live="polite"
              className="mt-6 text-center font-sans-ar text-label text-ink-muted"
            >
              {listingStrings.loadingMore}
            </p>
          )}

          {loadError && (
            <div
              role="alert"
              className="mt-6 border border-frame bg-paper-tint p-4 text-center"
            >
              <p className="font-sans-ar text-label text-ink">
                {listingStrings.loadMoreFailed}
              </p>
              {onRetry && (
                <button
                  type="button"
                  onClick={onRetry}
                  className="mt-3 inline-flex min-h-11 items-center border border-brand-700 px-4 font-sans-ar text-label font-semibold text-brand-700 hover:bg-brand-50"
                >
                  {listingStrings.retryLoad}
                </button>
              )}
            </div>
          )}

          <div
            data-infinite-announcement
            aria-live="polite"
            className="sr-only"
          >
            {announcement}
          </div>

          <Pagination
            page={latestPage}
            totalPages={listing.totalPages}
            hrefFor={hrefForPage}
          />
        </>
      )}
    </section>
  );
}
