import type { SearchPayload, SuggestPayload } from "./listing-types";

export class SearchRequestError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = "SearchRequestError";
  }
}

/**
 * The runtime search call. The public site is static, so this is the one
 * browser-side request the visitor makes; it never runs during the build.
 */
export async function fetchSearch(query: string): Promise<SearchPayload> {
  const params = new URLSearchParams({ q: query });
  const response = await fetch(`/api/search?${params.toString()}`, {
    headers: { Accept: "application/json" },
  });

  if (!response.ok) {
    let message = "";
    try {
      const body = (await response.json()) as { detail?: string };
      message = body.detail ?? "";
    } catch {
      // A non-JSON error still gets the shared Arabic fallback in the view.
    }
    throw new SearchRequestError(response.status, message);
  }

  return (await response.json()) as SearchPayload;
}

/**
 * Type-ahead suggestions (Story 1.16). The abort signal is owned by the
 * combobox: every keystroke cancels the previous request so a late response
 * can never overwrite the current query's list.
 */
export async function fetchSuggest(
  query: string,
  signal?: AbortSignal,
): Promise<SuggestPayload> {
  const params = new URLSearchParams({ q: query });
  const response = await fetch(`/api/suggest?${params.toString()}`, {
    headers: { Accept: "application/json" },
    signal,
  });

  if (!response.ok) {
    let message = "";
    try {
      const body = (await response.json()) as { detail?: string };
      message = body.detail ?? "";
    } catch {
      // The combobox stays quiet on a malformed error body.
    }
    throw new SearchRequestError(response.status, message);
  }

  return (await response.json()) as SuggestPayload;
}
