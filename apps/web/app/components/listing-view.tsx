import { formatArabicDate } from "~/lib/format";
import type { ListingPayload, StockFilter } from "~/lib/listing-types";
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

const FILTER_LABELS: Array<[StockFilter | null, string]> = [
  [null, filterStrings.all],
  ["available", filterStrings.available],
  ["on-order", filterStrings.onOrder],
  ["out-of-print", filterStrings.outOfPrint],
];

/**
 * One listing surface shared by the catalog, category and author pages:
 * stock filter, the BookCard grid, an honest dated empty state, and plain
 * anchor pagination. All of it is server-rendered — nothing here needs JS.
 */
export function ListingView({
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
}: ListingViewProps) {
  const generated = formatArabicDate(listing.generatedAt);
  const isEmpty = listing.items.length === 0;
  const from = (listing.page - 1) * listing.perPage + 1;
  const to = Math.min(listing.page * listing.perPage, listing.totalItems);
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
              items={listing.items}
              priorityCount={4}
              showEditions={showEditions}
            />
          </div>
          <Pagination
            page={listing.page}
            totalPages={listing.totalPages}
            hrefFor={hrefForPage}
          />
        </>
      )}
    </section>
  );
}
