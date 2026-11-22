import { paginationStrings } from "./pagination.strings";

export interface PaginationProps {
  page: number;
  totalPages: number;
  hrefFor: (page: number) => string;
}

/**
 * Plain anchors — the full page list is in the initial HTML, so pagination
 * works with JavaScript disabled and Google follows every page. Only rendered
 * when there is more than one page.
 */
export function Pagination({ page, totalPages, hrefFor }: PaginationProps) {
  if (totalPages <= 1) {
    return null;
  }

  const pages = Array.from({ length: totalPages }, (_, index) => index + 1);

  return (
    <nav aria-label={paginationStrings.navLabel} className="mt-10">
      <ul className="flex flex-wrap items-center justify-center gap-2 font-sans-ar text-meta">
        {page > 1 && (
          <li>
            <a
              href={hrefFor(page - 1)}
              rel="prev"
              className="inline-flex min-h-11 items-center border border-frame px-3 hover:border-brand-500 hover:text-brand-700"
            >
              {paginationStrings.previous}
            </a>
          </li>
        )}
        {pages.map((number) => (
          <li key={number}>
            <a
              href={hrefFor(number)}
              aria-current={number === page ? "page" : undefined}
              aria-label={
                number === page
                  ? paginationStrings.current(number)
                  : paginationStrings.page(number)
              }
              className={
                number === page
                  ? "inline-flex min-h-11 min-w-11 items-center justify-center border border-brand-700 bg-brand-700 px-3 font-semibold text-paper"
                  : "inline-flex min-h-11 min-w-11 items-center justify-center border border-frame px-3 hover:border-brand-500 hover:text-brand-700"
              }
            >
              {number}
            </a>
          </li>
        ))}
        {page < totalPages && (
          <li>
            <a
              href={hrefFor(page + 1)}
              rel="next"
              className="inline-flex min-h-11 items-center border border-frame px-3 hover:border-brand-500 hover:text-brand-700"
            >
              {paginationStrings.next}
            </a>
          </li>
        )}
      </ul>
    </nav>
  );
}
