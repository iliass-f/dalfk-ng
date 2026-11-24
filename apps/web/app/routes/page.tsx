import { useLoaderData } from "react-router";

import { GulfPageView } from "~/components/gulf-page-view";
import { gulfStrings } from "~/components/gulf-page.strings";
import {
  fetchSiteAsset,
  InternalApiError,
  publicOrigin,
} from "~/lib/internal-api.server";
import type { SiteAssetPayload } from "~/lib/listing-types";
import { shareMeta } from "~/lib/seo";
import { layoutStrings } from "./public-layout.strings";

import type { Route } from "./+types/page";

/**
 * The `pages` content route (Story 5.8).
 *
 * One static, canonical page today: the Gulf welcome mat at `/pages/gulf`.
 * The loader is build-time only (`ssr: false`): the page is prerendered, and
 * the brand photo supplies a WhatsApp-safe OG image. The inquiry mailbox is
 * build configuration (`DALFK_CONTACT_EMAIL`) with the shop address as the
 * documented default.
 */
const KNOWN_SLUGS = new Set(["gulf"]);

const DEFAULT_CONTACT_EMAIL = "contact@daralafak.com";

function contactEmail(): string {
  const configured = process.env.DALFK_CONTACT_EMAIL?.trim();
  return configured || DEFAULT_CONTACT_EMAIL;
}

export async function loader({ params }: Route.LoaderArgs) {
  if (!params.slug || !KNOWN_SLUGS.has(params.slug)) {
    throw new Response("Not Found", { status: 404 });
  }

  // Offline image builds (DALFK_SKIP_PRERENDER=1) have no API to talk to.
  if (process.env.DALFK_SKIP_PRERENDER === "1") {
    return { origin: publicOrigin(), contactEmail: contactEmail(), photo: null };
  }

  let photo: SiteAssetPayload | null = null;
  try {
    photo = await fetchSiteAsset("about-books");
  } catch (error) {
    // No brand photo yet is an honest no-image card, never a broken build.
    if (!(error instanceof InternalApiError) || error.status !== 404) {
      throw error;
    }
  }
  return { origin: publicOrigin(), contactEmail: contactEmail(), photo };
}

export function meta({ data }: Route.MetaArgs) {
  const origin = data?.origin ?? "";
  return shareMeta({
    origin,
    path: "/pages/gulf",
    title: gulfStrings.metaTitle,
    description: gulfStrings.metaDescription,
    imagePath: data?.photo?.ogUrl ?? data?.photo?.url,
    siteName: layoutStrings.siteName,
  });
}

export default function GulfRoute() {
  const { contactEmail } = useLoaderData<typeof loader>();
  return <GulfPageView contactEmail={contactEmail} />;
}
