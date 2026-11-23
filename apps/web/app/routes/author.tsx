import { Seal } from "@dalfk/ui";

import { Breadcrumb } from "~/components/breadcrumb";
import { ListingView } from "~/components/listing-view";
import {
  fetchAuthor,
  fetchListing,
  InternalApiError,
  publicOrigin,
} from "~/lib/internal-api.server";
import {
  authorPath,
  canonicalAuthorPath,
  parseTaxonomySplat,
} from "~/lib/listing-paths";
import {
  SHARE_FALLBACK_IMAGE,
  shareMeta,
  structuredData,
} from "~/lib/seo";
import { layoutStrings } from "./public-layout.strings";

import type { Route } from "./+types/author";
import { authorStrings } from "./author.strings";

export async function loader({ params }: Route.LoaderArgs) {
  const address = parseTaxonomySplat(params["*"]);
  // Author pages list works; a stock segment has no meaning here.
  if (!address || address.stock !== null) {
    throw new Response("Not Found", { status: 404 });
  }

  let author;
  try {
    author = await fetchAuthor(address.slug);
  } catch (error) {
    if (error instanceof InternalApiError && error.status === 404) {
      throw new Response("Not Found", { status: 404 });
    }
    throw error;
  }

  const listing = await fetchListing({
    page: address.page,
    author: address.slug,
  });
  if (address.page > listing.totalPages) {
    throw new Response("Not Found", { status: 404 });
  }

  return {
    author,
    listing,
    canonicalPath: canonicalAuthorPath(address.slug, address.page),
    origin: publicOrigin(),
  };
}

export function meta({ data }: Route.MetaArgs) {
  if (!data) {
    return [{ title: layoutStrings.siteName }];
  }
  const title =
    data.listing.page > 1
      ? authorStrings.worksPaged(data.author.nameAr, data.listing.page)
      : authorStrings.works(data.author.nameAr);
  const canonical = `${data.origin}${data.canonicalPath}`;
  const description =
    data.author.bioExcerpt ?? authorStrings.description(data.author.nameAr);

  const authorSchema = {
    "@context": "https://schema.org",
    "@type": "Person",
    name: data.author.nameAr,
    url: canonical,
    ...(data.author.nameFr ? { alternateName: data.author.nameFr } : {}),
    ...(description ? { description } : {}),
    image: `${data.origin}${data.author.ogImageUrl ?? SHARE_FALLBACK_IMAGE}`,
  };

  return [
    ...shareMeta({
      origin: data.origin,
      path: data.canonicalPath,
      title,
      description,
      imagePath: data.author.ogImageUrl ?? SHARE_FALLBACK_IMAGE,
      type: "profile",
      siteName: layoutStrings.siteName,
    }),
    structuredData(authorSchema),
  ];
}

export default function Author({ loaderData }: Route.ComponentProps) {
  return <AuthorPageView author={loaderData.author} listing={loaderData.listing} />;
}

/** The page body, testable without a data-router context. */
export function AuthorPageView({
  author,
  listing,
}: {
  author: Route.ComponentProps["loaderData"]["author"];
  listing: Route.ComponentProps["loaderData"]["listing"];
}) {
  return (
    <>
      <Breadcrumb
        items={[
          { label: layoutStrings.siteName, href: "/" },
          { label: authorStrings.breadcrumb, href: "/authors" },
          { label: author.nameAr },
        ]}
      />

      <header className="mb-8 flex flex-col gap-4 border border-frame p-4 sm:flex-row sm:items-start">
        <div className="size-24 shrink-0 overflow-hidden border border-frame bg-paper-tint">
          {author.photoUrl ? (
            <img
              src={author.photoUrl}
              alt={authorStrings.photoAlt(author.nameAr)}
              width={96}
              height={96}
              loading="lazy"
              decoding="async"
              className="size-full object-cover"
            />
          ) : (
            <span className="flex size-full items-center justify-center">
              <Seal size={40} monochrome />
            </span>
          )}
        </div>
        <div>
          <h1 className="text-h1 font-bold text-brand-900">{author.nameAr}</h1>
          {author.nameFr && (
            <p lang="fr" dir="ltr" className="font-sans-latin text-meta text-ink-faint">
              {author.nameFr}
            </p>
          )}
          {author.bioHtml ? (
            /*
             * Sanitized server-side against the description allow-list (the
             * importer stores nh3-cleaned HTML; the API sanitizes once more
             * for rows written before Story 1.14). `.book-description` owns
             * the RTL type scale and 60–70ch measure.
             */
            <div
              className="book-description mt-2"
              dangerouslySetInnerHTML={{ __html: author.bioHtml }}
            />
          ) : (
            <p className="mt-2 max-w-prose text-body text-ink-muted">
              {authorStrings.noBio}
            </p>
          )}
        </div>
      </header>

      <ListingView
        heading={authorStrings.works(author.nameAr)}
        headingId="author-works-heading"
        listing={listing}
        hrefForPage={(page) => authorPath(author.slug, page)}
        hrefForFilter={() => authorPath(author.slug)}
        browseHref="/catalog"
        showFilters={false}
        showEditions
        headingLevel={2}
      />
    </>
  );
}
