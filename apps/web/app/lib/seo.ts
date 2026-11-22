import type { MetaDescriptor } from "react-router";

/**
 * Shared head metadata for the public share surfaces (Story 1.8).
 *
 * Book and author pages are the things people forward in WhatsApp, so they
 * carry a unique Arabic title, a plain-text description, a canonical URL, an
 * absolute Open Graph image, and Twitter-card equivalents. Images are always
 * the pipeline's 1200px JPEG siblings — the WhatsApp-safe variant — never a
 * raw WebP or a relative URL.
 */
export interface ShareMetaInput {
  origin: string;
  path: string;
  title: string;
  description: string;
  imagePath?: string | null;
  type?: "book" | "profile" | "website";
  siteName: string;
}

export function absoluteUrl(origin: string, path: string): string {
  return `${origin.replace(/\/+$/, "")}${path.startsWith("/") ? path : `/${path}`}`;
}

/** Used when a work has no pipeline cover yet; still WhatsApp-safe JPEG. */
export const SHARE_FALLBACK_IMAGE = "/share-fallback.jpg";

function absoluteImage(
  origin: string,
  imagePath: string | null | undefined,
): string | null {
  if (!imagePath) return null;
  return imagePath.startsWith("http")
    ? imagePath
    : absoluteUrl(origin, imagePath);
}

export function shareMeta({
  origin,
  path,
  title,
  description,
  imagePath,
  type = "website",
  siteName,
}: ShareMetaInput): MetaDescriptor[] {
  const url = absoluteUrl(origin, path);
  const image = absoluteImage(origin, imagePath);

  return [
    { title: `${title} — ${siteName}` },
    { name: "description", content: description },
    { tagName: "link", rel: "canonical", href: url },
    { property: "og:type", content: type },
    { property: "og:site_name", content: siteName },
    { property: "og:locale", content: "ar_MA" },
    { property: "og:title", content: title },
    { property: "og:description", content: description },
    { property: "og:url", content: url },
    ...(image
      ? [
          { property: "og:image", content: image },
          { property: "og:image:alt", content: title },
        ]
      : []),
    {
      name: "twitter:card",
      content: image ? "summary_large_image" : "summary",
    },
    { name: "twitter:title", content: title },
    { name: "twitter:description", content: description },
    ...(image ? [{ name: "twitter:image", content: image }] : []),
  ];
}

/** A schema.org JSON-LD block, rendered by React Router's meta pipeline. */
export function structuredData(
  data: Record<string, unknown>,
): MetaDescriptor {
  return { "script:ld+json": data };
}
