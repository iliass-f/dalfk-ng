import { BookPageView } from "~/components/book-page-view";
import { bookPageStrings } from "~/components/book-page-view.strings";
import {
  fetchBook,
  InternalApiError,
  publicOrigin,
} from "~/lib/internal-api.server";
import {
  SHARE_FALLBACK_IMAGE,
  shareMeta,
  structuredData,
} from "~/lib/seo";
import { layoutStrings } from "./public-layout.strings";

import type { Route } from "./+types/book";

/** One public edition page — a draft slug is a 404, never a leak. */
export async function loader({ params }: Route.LoaderArgs) {
  if (!params.slug) {
    throw new Response("Not Found", { status: 404 });
  }

  let book;
  try {
    book = await fetchBook(params.slug);
  } catch (error) {
    if (error instanceof InternalApiError && error.status === 404) {
      throw new Response("Not Found", { status: 404 });
    }
    throw error;
  }

  return { book, origin: publicOrigin() };
}

const schemaAvailability: Record<string, string | undefined> = {
  available: "https://schema.org/InStock",
  "on-order": "https://schema.org/BackOrder",
  "out-of-print": "https://schema.org/OutOfStock",
};

export function meta({ data }: Route.MetaArgs) {
  if (!data) {
    return [{ title: layoutStrings.siteName }];
  }

  const { book, origin } = data;
  const year = book.printYear
    ? String(book.printYear)
    : bookPageStrings.noPrintDate;
  const description =
    book.descriptionExcerpt ??
    bookPageStrings.metaDescription(
      book.titleAr,
      book.authorLine || bookPageStrings.noAuthor,
      book.editionNumber,
      year,
    );
  const canonical = `${origin}${book.canonicalPath}`;

  const bookSchema = {
    "@context": "https://schema.org",
    "@type": "Book",
    name: book.titleAr,
    inLanguage: "ar",
    url: canonical,
    ...(book.ogImageUrl
      ? { image: `${origin}${book.ogImageUrl}` }
      : { image: `${origin}${SHARE_FALLBACK_IMAGE}` }),
    author: book.authors.map((author) => ({
      "@type": "Person",
      name: author.nameAr,
      ...(author.nameFr ? { alternateName: author.nameFr } : {}),
    })),
    publisher: {
      "@type": "Organization",
      name: bookPageStrings.publisherName,
    },
    bookEdition: String(book.editionNumber),
    ...(book.printDate ? { datePublished: book.printDate } : {}),
    ...(book.isbn ? { isbn: book.isbn } : {}),
    ...(book.pageCount ? { numberOfPages: book.pageCount } : {}),
    offers: {
      "@type": "Offer",
      price: (book.priceCentimes / 100).toFixed(2),
      priceCurrency: "MAD",
      url: canonical,
      ...(schemaAvailability[book.stockState]
        ? { availability: schemaAvailability[book.stockState] }
        : {}),
    },
  };

  return [
    ...shareMeta({
      origin,
      path: book.canonicalPath,
      title: book.titleAr,
      description,
      imagePath: book.ogImageUrl ?? SHARE_FALLBACK_IMAGE,
      type: "book",
      siteName: layoutStrings.siteName,
    }),
    structuredData(bookSchema),
  ];
}

export default function BookPage({ loaderData }: Route.ComponentProps) {
  return <BookPageView book={loaderData.book} />;
}
