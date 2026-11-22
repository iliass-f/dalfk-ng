import { Breadcrumb } from "~/components/breadcrumb";
import { ListingView } from "~/components/listing-view";
import { layoutStrings } from "./public-layout.strings";
import { fetchListing, publicOrigin } from "~/lib/internal-api.server";
import {
  canonicalCatalogPath,
  catalogPath,
  parseListingSplat,
} from "~/lib/listing-paths";

import type { Route } from "./+types/catalog";
import { catalogStrings } from "./catalog.strings";

export async function loader({ params }: Route.LoaderArgs) {
  const address = parseListingSplat(params["*"]);
  if (!address) {
    throw new Response("Not Found", { status: 404 });
  }

  const listing = await fetchListing({
    page: address.page,
    stock: address.stock,
  });
  if (address.page > listing.totalPages) {
    throw new Response("Not Found", { status: 404 });
  }

  return {
    listing,
    stock: address.stock,
    canonicalPath: canonicalCatalogPath(address.page),
    origin: publicOrigin(),
  };
}

export function meta({ data }: Route.MetaArgs) {
  if (!data) {
    return [{ title: catalogStrings.title }];
  }
  const title =
    data.listing.page > 1
      ? catalogStrings.titlePaged(data.listing.page)
      : catalogStrings.title;
  return [
    { title: `${title} — ${layoutStrings.siteName}` },
    { name: "description", content: catalogStrings.description },
    {
      tagName: "link",
      rel: "canonical",
      href: `${data.origin}${data.canonicalPath}`,
    },
  ];
}

export default function Catalog({ loaderData }: Route.ComponentProps) {
  const { listing, stock } = loaderData;

  return (
    <>
      <Breadcrumb
        items={[
          { label: layoutStrings.siteName, href: "/" },
          { label: catalogStrings.breadcrumb },
        ]}
      />
      <ListingView
        heading={catalogStrings.title}
        headingId="catalog-heading"
        intro={catalogStrings.intro}
        listing={listing}
        hrefForPage={(page) => catalogPath(page, stock)}
        hrefForFilter={(value) => catalogPath(1, value)}
        browseHref="/catalog"
      />
    </>
  );
}
