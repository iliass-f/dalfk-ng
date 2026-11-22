import { BookPageView } from "~/components/book-page-view";
import { bookPageStrings } from "~/components/book-page-view.strings";
import {
  fetchBook,
  InternalApiError,
  publicOrigin,
} from "~/lib/internal-api.server";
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

export function meta({ data }: Route.MetaArgs) {
  if (!data) {
    return [{ title: layoutStrings.siteName }];
  }

  const { book } = data;
  const year = book.printYear
    ? String(book.printYear)
    : bookPageStrings.noPrintDate;
  return [
    { title: `${book.titleAr} — ${layoutStrings.siteName}` },
    {
      name: "description",
      content: bookPageStrings.metaDescription(
        book.titleAr,
        book.authorLine || bookPageStrings.noAuthor,
        book.editionNumber,
        year,
      ),
    },
    {
      tagName: "link",
      rel: "canonical",
      href: `${data.origin}${book.canonicalPath}`,
    },
  ];
}

export default function BookPage({ loaderData }: Route.ComponentProps) {
  return <BookPageView book={loaderData.book} />;
}
