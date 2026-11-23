import type { LoaderFunctionArgs } from "react-router";
import { redirect, useLoaderData } from "react-router";

import { BookEditor } from "../components/book-editor";
import { ApiError, apiFetch } from "../lib/api";
import type { AdminBookDetail, AdminOptions } from "../lib/admin-types";
import { ErrorPanel } from "./root";
import { editorStrings } from "../strings";

/**
 * The editor route. Both reads run in parallel through the loader, so the form
 * receives complete server state (and no client store ever holds catalog data).
 */
export async function bookEditorLoader({ params }: LoaderFunctionArgs) {
  const bookId = Number(params.bookId);
  if (!Number.isInteger(bookId) || bookId <= 0) {
    throw new ApiError(
      "الكتاب غير موجود. ربما حُذف؛ عُد إلى قائمة الكتب.",
      "book_not_found",
      404,
    );
  }

  try {
    const [book, options] = await Promise.all([
      apiFetch<AdminBookDetail>(`/api/admin/books/${bookId}`),
      apiFetch<AdminOptions>("/api/admin/options"),
    ]);
    return { book, options };
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      throw redirect("/login");
    }
    throw error;
  }
}

export function BookEditorRouteBoundary() {
  return (
    <section>
      <ErrorPanel />
    </section>
  );
}

export function EditorHydrateFallback() {
  return (
    <div className="mx-auto w-full max-w-4xl px-4 py-6" aria-busy="true">
      <p role="status" className="sr-only">
        {editorStrings.loadingEditor}
      </p>
      <div className="h-6 w-24 bg-paper-tint" />
      <div className="mt-4 h-9 w-2/3 bg-paper-tint" />
      <div className="mt-8 h-64 w-full border border-frame bg-paper-tint" />
      <div className="mt-6 h-48 w-full border border-frame bg-paper-tint" />
    </div>
  );
}

export default function BookEditorRoute() {
  const { book, options } = useLoaderData<typeof bookEditorLoader>();
  return <BookEditor key={book.id} book={book} options={options} />;
}
