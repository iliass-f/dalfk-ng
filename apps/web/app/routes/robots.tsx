import { publicOrigin } from "~/lib/internal-api.server";

/** Crawl policy: the public catalog only; API and admin are never indexed. */
export function loader() {
  const body = [
    "User-agent: *",
    "Disallow: /api/",
    "Disallow: /admin/",
    "",
    `Sitemap: ${publicOrigin()}/sitemap.xml`,
    "",
  ].join("\n");

  return new Response(body, {
    headers: {
      "Content-Type": "text/plain; charset=utf-8",
      "Cache-Control": "public, max-age=300",
    },
  });
}
