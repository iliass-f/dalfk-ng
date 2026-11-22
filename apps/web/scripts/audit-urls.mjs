/**
 * Deterministic URL sets for the release gates (Story 1.11).
 *
 * The builder already emitted `sitemap.xml` with every canonical public path,
 * so the gates read that instead of running their own SQL or guessing. The
 * "100 most-visited" seed has fewer than 100 book URLs today; all of them are
 * included and the list is capped at 100 when the catalog grows.
 */
import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";

const BUILD_ROOT = fileURLToPath(new URL("../build/client", import.meta.url));

export async function sitemapPaths(root = BUILD_ROOT) {
  const xml = await readFile(`${root}/sitemap.xml`, "utf8");
  return [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((match) => {
    const url = new URL(match[1]);
    return `${url.pathname}${url.search}`;
  });
}

export async function bookPaths(limit = 100, root = BUILD_ROOT) {
  const paths = await sitemapPaths(root);
  return paths.filter((path) => path.startsWith("/books/")).slice(0, limit);
}

export async function deepAuditUrls(limit = 100, root = BUILD_ROOT) {
  const paths = await sitemapPaths(root);
  const books = paths.filter((path) => path.startsWith("/books/"));
  const categories = paths.filter((path) => path.startsWith("/categories/"));
  const authors = paths.filter((path) => path.startsWith("/authors/"));

  const priority = [
    "/",
    "/catalog",
    "/categories",
    "/authors",
    "/search",
    ...books.slice(0, 10),
    ...categories.slice(0, 8),
    ...authors.slice(0, 8),
  ];
  const seen = new Set();
  const ordered = [];
  for (const path of [...priority, ...books, ...categories, ...authors, ...paths]) {
    if (seen.has(path)) continue;
    seen.add(path);
    ordered.push(path);
    if (ordered.length >= limit) break;
  }
  return ordered;
}
