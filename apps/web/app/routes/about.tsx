import { Breadcrumb } from "~/components/breadcrumb";
import {
  fetchSiteAsset,
  InternalApiError,
  publicOrigin,
} from "~/lib/internal-api.server";
import type { SiteAssetPayload } from "~/lib/listing-types";
import { shareMeta } from "~/lib/seo";
import type { Route } from "./+types/about";
import { aboutStrings } from "./about.strings";
import { layoutStrings } from "./public-layout.strings";

/**
 * The About page (Story 1.17) — the company's own trust surface.
 *
 * The content is the legacy `daralafak.com/about` copy, served complete in the
 * initial HTML. The books photo is a pipeline asset: its hash-versioned URL and
 * intrinsic size come from the internal API, so the page reserves the right box
 * and never invents a media path. No JavaScript and no new fonts are added.
 */
export async function loader() {
  // Offline image builds (DALFK_SKIP_PRERENDER=1) have no API to talk to.
  if (process.env.DALFK_SKIP_PRERENDER === "1") {
    return { origin: publicOrigin(), photo: null };
  }

  let photo: SiteAssetPayload | null = null;
  try {
    photo = await fetchSiteAsset("about-books");
  } catch (error) {
    // Not migrated yet is an honest empty state, not a broken build.
    if (!(error instanceof InternalApiError) || error.status !== 404) {
      throw error;
    }
  }
  return { origin: publicOrigin(), photo };
}

export function meta({ data }: Route.MetaArgs) {
  const origin = data?.origin ?? "";
  const photo = data?.photo ?? null;
  return shareMeta({
    origin,
    path: "/about",
    title: aboutStrings.metaTitle,
    description: aboutStrings.metaDescription,
    imagePath: photo?.ogUrl ?? photo?.url,
    siteName: layoutStrings.siteName,
  });
}

export function AboutPageView({ photo }: { photo: SiteAssetPayload | null }) {
  return (
    <article className="mx-auto w-full max-w-content">
      <Breadcrumb
        items={[
          { label: layoutStrings.siteName, href: "/" },
          { label: aboutStrings.breadcrumb },
        ]}
      />

      <header>
        <h1 className="text-h1 font-bold text-brand-900">
          {aboutStrings.title}
        </h1>
        <p className="mt-1 font-sans-ar text-body-lg text-ink-muted">
          {aboutStrings.subtitle}
        </p>
        <p className="mt-4 max-w-prose text-body leading-relaxed text-ink">
          {aboutStrings.intro}
        </p>
      </header>

      {photo ? (
        <figure className="mt-6">
          <img
            src={photo.url}
            alt={aboutStrings.photoAlt}
            width={photo.width ?? undefined}
            height={photo.height ?? undefined}
            loading="lazy"
            decoding="async"
            className="h-auto w-full max-w-xl border border-frame"
          />
        </figure>
      ) : null}

      <div className="mt-8 space-y-8">
        <section aria-labelledby="about-vision">
          <h2
            id="about-vision"
            className="border-b border-frame pb-2 font-naskh text-h2 font-bold text-brand-900"
          >
            {aboutStrings.visionTitle}
          </h2>
          <p className="mt-3 max-w-prose text-body leading-relaxed text-ink">
            {aboutStrings.vision}
          </p>
        </section>

        <section aria-labelledby="about-mission">
          <h2
            id="about-mission"
            className="border-b border-frame pb-2 font-naskh text-h2 font-bold text-brand-900"
          >
            {aboutStrings.missionTitle}
          </h2>
          <p className="mt-3 max-w-prose text-body leading-relaxed text-ink">
            {aboutStrings.mission}
          </p>
        </section>

        <section aria-labelledby="about-services">
          <h2
            id="about-services"
            className="border-b border-frame pb-2 font-naskh text-h2 font-bold text-brand-900"
          >
            {aboutStrings.servicesTitle}
          </h2>
          <ul className="mt-3 max-w-prose list-disc space-y-2 ps-6 text-body leading-relaxed text-ink">
            {aboutStrings.services.map((service) => (
              <li key={service}>{service}</li>
            ))}
          </ul>
          <p className="mt-4 max-w-prose text-body leading-relaxed text-ink">
            {aboutStrings.servicesClosing}
          </p>
          <p className="mt-3 max-w-prose text-body leading-relaxed text-ink">
            {aboutStrings.servicesCooperation}
          </p>
        </section>

        <section aria-labelledby="about-values">
          <h2
            id="about-values"
            className="border-b border-frame pb-2 font-naskh text-h2 font-bold text-brand-900"
          >
            {aboutStrings.valuesTitle}
          </h2>
          <ul className="mt-3 flex max-w-prose flex-wrap gap-2">
            {aboutStrings.values.map((value) => (
              <li
                key={value}
                className="border border-brand-100 bg-brand-50 px-3 py-2 font-sans-ar text-label font-semibold text-brand-900"
              >
                {value}
              </li>
            ))}
          </ul>
        </section>
      </div>

      <div className="mt-8 flex flex-wrap gap-3">
        <a
          href="/catalog"
          className="inline-flex min-h-11 items-center border border-brand-700 bg-brand-700 px-4 font-sans-ar text-label font-semibold text-paper hover:bg-brand-900"
        >
          {aboutStrings.catalogCta}
        </a>
        <a
          href={layoutStrings.phoneHref}
          className="inline-flex min-h-11 items-center border border-frame px-4 font-sans-ar text-label font-semibold text-ink hover:border-brand-500 hover:text-brand-700"
        >
          {aboutStrings.contactCta} — {layoutStrings.phoneNumber}
        </a>
      </div>
    </article>
  );
}

export default function About({ loaderData }: Route.ComponentProps) {
  return <AboutPageView photo={loaderData.photo} />;
}
