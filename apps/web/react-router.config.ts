import type { Config } from "@react-router/dev/config";

const DEFAULT_INTERNAL_API_URL = "http://127.0.0.1:8000";

/**
 * Public site: a prerendered static build.
 *
 * `ssr: false` means no request-time Node runtime. The builder container runs
 * `react-router build` against the live database through the read-only
 * `/api/internal/*` API; the path list comes from Python's sitemap query so
 * every canonical page (and every pagination page) exists as a static file
 * Caddy's `file_server` can serve (architecture decision #1).
 */
async function prerenderPaths(): Promise<string[]> {
  // Image builds (deploy/Dockerfile) run without a live API: the prerender
  // happens in the builder container against the real catalog at deploy
  // time (architecture decision #1). Skip cleanly when flagged.
  if (process.env.DALFK_SKIP_PRERENDER === "1") {
    return [];
  }
  const base = process.env.DALFK_INTERNAL_API_URL || DEFAULT_INTERNAL_API_URL;
  const url = new URL("/api/internal/sitemap", base);
  const headers: Record<string, string> = { Accept: "application/json" };
  const token = process.env.DALFK_INTERNAL_API_TOKEN;
  if (token) {
    headers["X-Internal-Token"] = token;
  }

  const response = await fetch(url, { headers });
  if (!response.ok) {
    throw new Error(
      `prerender: /api/internal/sitemap answered ${response.status}. ` +
        "Is the API up and DALFK_INTERNAL_API_URL correct?",
    );
  }
  const payload = (await response.json()) as { prerender?: string[]; paths: string[] };
  // The prerender superset includes the stock-filter views the filter chips
  // link to; fall back to the canonical list when the API predates it.
  return payload.prerender ?? payload.paths;
}

export default {
  ssr: false,
  prerender: {
    paths: prerenderPaths,
    // The catalog is a few dozen pages today; a little concurrency keeps a
    // rebuild inside the 1–3 minute freshness window without memory spikes.
    concurrency: 4,
  },
} satisfies Config;
