import { useEffect } from "react";
import type { ReactNode } from "react";

import { BookGrid } from "~/components/book-grid";
import { searchStrings } from "~/components/search.strings";
import { publicOrigin } from "~/lib/internal-api.server";
import type {
  SearchGroupPayload,
  SearchPayload,
} from "~/lib/listing-types";
import { fetchSearch, SearchRequestError } from "~/lib/search-api.client";
import { layoutStrings } from "./public-layout.strings";

import type { Route } from "./+types/search";

type SearchError = "rate-limited" | "error" | null;

export interface SearchLoaderData {
  q: string;
  results: SearchPayload | null;
  error: SearchError;
  origin: string;
}

type SearchViewProps = Pick<SearchLoaderData, "q" | "results" | "error">;

/**
 * The search shell is prerendered; the query runs in the browser against
 * `/api/search`. This is the one deliberate runtime surface for a static site:
 * the URL carries the query (shareable), the header form is a plain GET, and
 * the page degrades to an honest prompt without JavaScript (Story 1.9).
 */
export function loader(): SearchLoaderData {
  return { q: "", results: null, error: null, origin: publicOrigin() };
}

export async function clientLoader({
  request,
}: Route.ClientLoaderArgs): Promise<SearchLoaderData> {
  const url = new URL(request.url);
  const q = (url.searchParams.get("q") ?? "").trim();
  const origin = url.origin;

  if (!q) {
    return { q, results: null, error: null, origin };
  }

  try {
    return { q, results: await fetchSearch(q), error: null, origin };
  } catch (problem) {
    const rateLimited =
      problem instanceof SearchRequestError && problem.status === 429;
    return {
      q,
      results: null,
      error: rateLimited ? "rate-limited" : "error",
      origin,
    };
  }
}

clientLoader.hydrate = true as const;

export function meta({ data }: Route.MetaArgs) {
  const q = data?.q ?? "";
  const origin = data?.origin ?? "";
  const title = q
    ? `${searchStrings.resultsFor(q)} — ${layoutStrings.siteName}`
    : `${searchStrings.title} — ${layoutStrings.siteName}`;
  const canonical = `${origin}/search${q ? `?q=${encodeURIComponent(q)}` : ""}`;

  return [
    { title },
    {
      name: "description",
      content: q ? searchStrings.metaDescription(q) : searchStrings.intro,
    },
    { tagName: "link", rel: "canonical", href: canonical },
  ];
}

export function HydrateFallback() {
  // The prerendered shell must still say something true with JavaScript off:
  // a real search form and the blank-query prompt, not a spinner.
  return <SearchView q="" results={null} error={null} />;
}

export default function SearchPage({ loaderData }: Route.ComponentProps) {
  return (
    <SearchView
      q={loaderData.q}
      results={loaderData.results}
      error={loaderData.error}
    />
  );
}

export function SearchView({ q, results, error }: SearchViewProps) {
  return (
    <SearchShell q={q}>
      {error && (
        <div role="alert" className="mt-8 border border-frame bg-paper-tint p-6">
          <p className="text-body text-ink">
            {error === "rate-limited"
              ? searchStrings.rateLimited
              : searchStrings.error}
          </p>
          <a
            href={q ? `/search?q=${encodeURIComponent(q)}` : "/search"}
            className="mt-4 inline-flex min-h-11 items-center border border-brand-700 px-4 font-sans-ar text-label font-semibold text-brand-700 hover:bg-brand-50"
          >
            {searchStrings.retry}
          </a>
        </div>
      )}

      {!error && !q && (
        <div className="mt-8">
          <p className="text-body text-ink-muted">{searchStrings.prompt}</p>
          <a
            href="/catalog"
            className="mt-4 inline-flex min-h-11 items-center border border-brand-700 px-4 font-sans-ar text-label font-semibold text-brand-700 hover:bg-brand-50"
          >
            {searchStrings.browse}
          </a>
        </div>
      )}

      {!error && results && results.totalItems === 0 && (
        <div
          role="status"
          className="mt-8 border border-frame bg-paper-tint p-6"
        >
          <h2 className="font-naskh text-h2 font-bold text-ink">
            {searchStrings.noResults(results.query)}
          </h2>
          <p className="mt-2 text-body text-ink-muted">
            {searchStrings.noResultsHint}
          </p>
          <ul className="mt-4 flex flex-wrap gap-2">
            {results.suggestedCategories.map((category) => (
              <li key={category.slug}>
                <a
                  href={`/categories/${category.slug}`}
                  className="inline-flex min-h-11 items-center border border-frame px-3 font-sans-ar text-label text-ink hover:border-brand-500 hover:text-brand-700"
                >
                  {category.nameAr}
                </a>
              </li>
            ))}
          </ul>
          <a
            href="/catalog"
            className="mt-4 inline-flex min-h-11 items-center border border-brand-700 px-4 font-sans-ar text-label font-semibold text-brand-700 hover:bg-brand-50"
          >
            {searchStrings.browse}
          </a>
        </div>
      )}

      {!error && results && results.totalItems > 0 && (
        <section aria-labelledby="search-results-heading" className="mt-8">
          <h2
            id="search-results-heading"
            className="font-naskh text-h2 font-bold text-ink"
          >
            {searchStrings.resultsFor(results.query)}
          </h2>
          <p className="mt-1 font-sans-ar text-meta text-ink-faint">
            {searchStrings.resultCount(results.totalItems)}
          </p>

          <div className="mt-6 space-y-8">
            {results.groups.map((group) => (
              <SearchResultGroup key={group.role} group={group} />
            ))}
          </div>
        </section>
      )}
    </SearchShell>
  );
}

function SearchResultGroup({ group }: { group: SearchGroupPayload }) {
  const headingId = `search-group-${group.role}`;
  return (
    <section
      aria-labelledby={headingId}
      className="border-t border-frame pt-4"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3
          id={headingId}
          className="font-naskh text-h3 font-bold text-brand-900"
        >
          {searchStrings.groupLabels[group.role]}
        </h3>
        <p className="font-sans-ar text-micro text-ink-faint">
          {searchStrings.groupCount(group.count)}
        </p>
      </div>
      <div className="mt-4">
        <BookGrid items={group.items} priorityCount={4} />
      </div>
    </section>
  );
}

function SearchShell({ q, children }: { q: string; children: ReactNode }) {
  // A document title that follows the query once the client loader answers;
  // the prerendered shell keeps the plain title for crawlers.
  useEffect(() => {
    if (q) document.title = `${searchStrings.resultsFor(q)} — ${layoutStrings.siteName}`;
  }, [q]);

  return (
    <div className="mx-auto w-full max-w-content">
      <h1 className="text-h1 font-bold text-brand-900">{searchStrings.title}</h1>
      <p className="mt-1 text-body text-ink-muted">{searchStrings.intro}</p>

      <form
        action="/search"
        method="get"
        role="search"
        aria-label={searchStrings.label}
        className="mt-4 flex items-stretch gap-2"
      >
        <label htmlFor="search-page-q" className="sr-only">
          {searchStrings.label}
        </label>
        <input
          id="search-page-q"
          name="q"
          type="search"
          dir="auto"
          enterKeyHint="search"
          defaultValue={q}
          placeholder={searchStrings.placeholder}
          className="min-h-12 w-full min-w-0 border border-frame bg-paper px-3 font-sans-ar text-body text-ink placeholder:text-ink-faint"
        />
        <button
          type="submit"
          className="min-h-12 shrink-0 border border-brand-700 bg-brand-700 px-5 font-sans-ar text-label font-semibold text-paper hover:bg-brand-900"
        >
          {searchStrings.submit}
        </button>
      </form>

      {children}
    </div>
  );
}
