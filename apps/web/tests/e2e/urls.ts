import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const BUILD_ROOT = fileURLToPath(new URL("../../build/client", import.meta.url));

export function sitemapPaths(root = BUILD_ROOT): string[] {
  const xml = readFileSync(`${root}/sitemap.xml`, "utf8");
  return [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((match) => {
    const url = new URL(match[1]);
    return `${url.pathname}${url.search}`;
  });
}

export function bookPaths(limit = 100, root = BUILD_ROOT): string[] {
  return sitemapPaths(root)
    .filter((path) => path.startsWith("/books/"))
    .slice(0, limit);
}

export function publicHtmlPaths(root = BUILD_ROOT): string[] {
  return sitemapPaths(root).filter(
    (path) => path !== "/sitemap.xml" && path !== "/robots.txt",
  );
}

export function firstAuthorPath(root = BUILD_ROOT): string {
  return sitemapPaths(root).find((path) => path.startsWith("/authors/")) ?? "/authors";
}

export function firstCategoryPath(root = BUILD_ROOT): string {
  return (
    sitemapPaths(root).find((path) => path.startsWith("/categories/")) ?? "/categories"
  );
}
