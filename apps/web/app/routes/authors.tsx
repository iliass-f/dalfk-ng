import { Seal } from "@dalfk/ui";

import { Breadcrumb } from "~/components/breadcrumb";
import { fetchAuthors, publicOrigin } from "~/lib/internal-api.server";
import { authorPath } from "~/lib/listing-paths";
import { layoutStrings } from "./public-layout.strings";

import type { Route } from "./+types/authors";
import { authorsStrings } from "./authors.strings";

export async function loader() {
  return {
    authors: await fetchAuthors(),
    origin: publicOrigin(),
  };
}

export function meta({ data }: Route.MetaArgs) {
  const origin = data?.origin ?? "";
  return [
    { title: `${authorsStrings.title} — ${layoutStrings.siteName}` },
    { name: "description", content: authorsStrings.description },
    { tagName: "link", rel: "canonical", href: `${origin}/authors` },
  ];
}

export default function Authors({ loaderData }: Route.ComponentProps) {
  const { authors } = loaderData;

  return (
    <>
      <Breadcrumb
        items={[
          { label: layoutStrings.siteName, href: "/" },
          { label: authorsStrings.breadcrumb },
        ]}
      />
      <h1 className="text-h1 font-bold text-brand-900">
        {authorsStrings.title}
      </h1>
      <p className="mt-1 text-body text-ink-muted">{authorsStrings.intro}</p>

      {authors.length === 0 ? (
        <p role="status" className="mt-6 text-body text-ink-muted">
          {authorsStrings.empty}
        </p>
      ) : (
        <ul className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {authors.map((author) => (
            <li
              key={author.slug}
              className="flex items-start gap-4 border border-frame p-4"
            >
              <div className="size-16 shrink-0 overflow-hidden border border-frame bg-paper-tint">
                {author.photoUrl ? (
                  <img
                    src={author.photoUrl}
                    alt={authorsStrings.photoAlt(author.nameAr)}
                    width={64}
                    height={64}
                    loading="lazy"
                    decoding="async"
                    className="size-full object-cover"
                  />
                ) : (
                  <span className="flex size-full items-center justify-center">
                    <Seal size={32} monochrome />
                  </span>
                )}
              </div>
              <div className="min-w-0">
                <h2 className="font-naskh text-h3 font-bold text-ink">
                  <a
                    href={authorPath(author.slug)}
                    className="underline-offset-2 hover:text-brand-700 hover:underline"
                  >
                    {author.nameAr}
                  </a>
                </h2>
                {author.bio && (
                  <p className="mt-1 line-clamp-2 font-sans-ar text-meta text-ink-muted">
                    {author.bio}
                  </p>
                )}
                <p className="mt-1 font-sans-ar text-micro text-ink-faint">
                  {author.bookCount > 0
                    ? authorsStrings.count(author.bookCount)
                    : authorsStrings.noWorks}
                </p>
              </div>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
