import {
  breadcrumbStrings,
  type BreadcrumbItem,
} from "./breadcrumb.strings";

/**
 * The legacy pink breadcrumb, retained and RTL-native (UX spec: continuity
 * for Google and regulars alike). Rendered as an ordered list inside a
 * labelled `<nav>`; the current page is plain text with `aria-current`.
 */
export function Breadcrumb({ items }: { items: BreadcrumbItem[] }) {
  return (
    <nav aria-label={breadcrumbStrings.navLabel} className="mb-6 print:hidden">
      <ol className="flex flex-wrap items-center gap-x-2 gap-y-1 border border-brand-100 bg-brand-50 px-3 py-2 font-sans-ar text-meta text-ink-muted">
        {items.map((item, index) => {
          const isLast = index === items.length - 1;
          return (
            <li key={`${item.label}-${index}`} className="flex items-center gap-2">
              {index > 0 && (
                <span aria-hidden="true" className="text-brand-300">
                  ‹
                </span>
              )}
              {item.href && !isLast ? (
                <a
                  href={item.href}
                  className="underline underline-offset-2 hover:text-brand-700"
                >
                  {item.label}
                </a>
              ) : (
                <span
                  aria-current={isLast ? "page" : undefined}
                  className={isLast ? "font-semibold text-brand-700" : undefined}
                >
                  {item.label}
                </span>
              )}
            </li>
          );
        })}
      </ol>
    </nav>
  );
}
