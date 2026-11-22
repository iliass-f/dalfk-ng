import { Breadcrumb } from "~/components/breadcrumb";
import { ListingView } from "~/components/listing-view";
import {
  fetchCategory,
  fetchListing,
  InternalApiError,
  publicOrigin,
} from "~/lib/internal-api.server";
import {
  canonicalCategoryPath,
  categoryPath,
  parseTaxonomySplat,
} from "~/lib/listing-paths";
import { layoutStrings } from "./public-layout.strings";

import type { Route } from "./+types/category";
import { categoryStrings } from "./category.strings";

export async function loader({ params }: Route.LoaderArgs) {
  const address = parseTaxonomySplat(params["*"]);
  if (!address) {
    throw new Response("Not Found", { status: 404 });
  }

  let category;
  try {
    category = await fetchCategory(address.slug);
  } catch (error) {
    if (error instanceof InternalApiError && error.status === 404) {
      throw new Response("Not Found", { status: 404 });
    }
    throw error;
  }

  const listing = await fetchListing({
    page: address.page,
    stock: address.stock,
    category: address.slug,
  });
  if (address.page > listing.totalPages) {
    throw new Response("Not Found", { status: 404 });
  }

  return {
    category,
    listing,
    stock: address.stock,
    canonicalPath: canonicalCategoryPath(address.slug, address.page),
    origin: publicOrigin(),
  };
}

export function meta({ data }: Route.MetaArgs) {
  if (!data) {
    return [{ title: layoutStrings.siteName }];
  }
  const title =
    data.listing.page > 1
      ? categoryStrings.titlePaged(data.category.nameAr, data.listing.page)
      : categoryStrings.title(data.category.nameAr);
  return [
    { title: `${title} — ${layoutStrings.siteName}` },
    { name: "description", content: categoryStrings.description(data.category.nameAr) },
    {
      tagName: "link",
      rel: "canonical",
      href: `${data.origin}${data.canonicalPath}`,
    },
  ];
}

export default function Category({ loaderData }: Route.ComponentProps) {
  const { category, listing, stock } = loaderData;

  return (
    <>
      <Breadcrumb
        items={[
          { label: layoutStrings.siteName, href: "/" },
          { label: categoryStrings.breadcrumb, href: "/categories" },
          { label: category.nameAr },
        ]}
      />
      <ListingView
        heading={categoryStrings.title(category.nameAr)}
        headingId="category-heading"
        intro={categoryStrings.intro}
        listing={listing}
        hrefForPage={(page) => categoryPath(category.slug, page, stock)}
        hrefForFilter={(value) => categoryPath(category.slug, 1, value)}
        browseHref="/catalog"
      />
    </>
  );
}
