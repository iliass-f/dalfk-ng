import { Breadcrumb } from "~/components/breadcrumb";
import { fetchCategories, publicOrigin } from "~/lib/internal-api.server";
import { categoryPath } from "~/lib/listing-paths";
import { layoutStrings } from "./public-layout.strings";

import type { Route } from "./+types/categories";
import { categoriesStrings } from "./categories.strings";

export async function loader() {
  return {
    categories: await fetchCategories(),
    origin: publicOrigin(),
  };
}

export function meta({ data }: Route.MetaArgs) {
  const origin = data?.origin ?? "";
  return [
    {
      title: `${categoriesStrings.title} — ${layoutStrings.siteName}`,
    },
    { name: "description", content: categoriesStrings.description },
    {
      tagName: "link",
      rel: "canonical",
      href: `${origin}/categories`,
    },
  ];
}

export default function Categories({ loaderData }: Route.ComponentProps) {
  const { categories } = loaderData;

  return (
    <>
      <Breadcrumb
        items={[
          { label: layoutStrings.siteName, href: "/" },
          { label: categoriesStrings.breadcrumb },
        ]}
      />
      <h1 className="text-h1 font-bold text-brand-900">
        {categoriesStrings.title}
      </h1>
      <p className="mt-1 text-body text-ink-muted">{categoriesStrings.intro}</p>

      {categories.length === 0 ? (
        <p role="status" className="mt-6 text-body text-ink-muted">
          {categoriesStrings.empty}
        </p>
      ) : (
        <ul className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {categories.map((category) => (
            <li key={category.slug}>
              <a
                href={categoryPath(category.slug)}
                className="flex min-h-16 items-center justify-between gap-3 border border-frame px-4 py-3 hover:border-brand-500"
              >
                <span className="font-naskh text-h3 font-bold text-ink">
                  {category.nameAr}
                </span>
                <span className="font-sans-ar text-meta text-ink-faint">
                  {categoriesStrings.count(category.bookCount)}
                </span>
              </a>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
