import { fetchSitemap, publicOrigin } from "~/lib/internal-api.server";

/**
 * XML sitemap, generated at build time from the internal listing API.
 *
 * Only canonical URLs appear: pagination pages are individual files, stock
 * filters canonicalise elsewhere, and every author (even one without a work
 * yet) has a page. The builder reruns this with every catalog event, so the
 * map tracks the catalog (Story 1.5's crawl contract).
 */
export async function loader() {
  const { paths } = await fetchSitemap();
  const origin = publicOrigin();

  const urls = paths
    .filter((path) => path !== "/sitemap.xml" && path !== "/robots.txt")
    .map(
      (path) =>
        `  <url>\n    <loc>${escapeXml(`${origin}${path}`)}</loc>\n    <changefreq>weekly</changefreq>\n  </url>`,
    )
    .join("\n");

  const xml = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls}\n</urlset>\n`;

  return new Response(xml, {
    headers: {
      "Content-Type": "application/xml; charset=utf-8",
      "Cache-Control": "public, max-age=300",
    },
  });
}

function escapeXml(value: string): string {
  return value
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&apos;");
}
