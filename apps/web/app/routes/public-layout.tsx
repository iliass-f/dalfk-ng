import { Seal } from "@dalfk/ui";
import { Outlet } from "react-router";

import { CartIndicator } from "~/components/cart/cart-indicator";
import { SearchField } from "~/components/search-field";
import { layoutStrings } from "./public-layout.strings";

const NAV_LINKS = [
  { href: "/catalog", label: layoutStrings.catalog },
  { href: "/categories", label: layoutStrings.categories },
  { href: "/authors", label: layoutStrings.authors },
  { href: "/about", label: layoutStrings.about },
] as const;

/** The masthead: seal, the four content entrances, search and the phone. */
export function PublicHeader() {
  return (
    <header className="site-header border-b border-frame bg-paper print:hidden">
      <div className="mx-auto flex w-full max-w-content flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
        <a
          href="/"
          aria-label={layoutStrings.homeLabel}
          className="flex items-center gap-2 text-brand-900"
        >
          <Seal size={36} label={layoutStrings.sealLabel} />
          <span className="font-naskh text-h2 font-bold">
            {layoutStrings.siteName}
          </span>
        </a>

        <nav
          aria-label={layoutStrings.mainNavLabel}
          className="order-3 w-full sm:order-none sm:w-auto"
        >
          <ul className="flex flex-wrap gap-x-2 gap-y-1 font-sans-ar text-body sm:gap-x-5">
            {NAV_LINKS.map((link) => (
              <li key={link.href}>
                <a
                  href={link.href}
                  className="hover:text-brand-700 hover:underline"
                >
                  {link.label}
                </a>
              </li>
            ))}
            <li className="ms-auto flex items-center gap-2">
              <CartIndicator />
              <SearchField />
            </li>
          </ul>
        </nav>

        <a
          href={layoutStrings.phoneHref}
          aria-label={layoutStrings.phoneLabel}
          className="ms-auto inline-flex min-h-11 items-center font-sans-ar text-meta font-semibold text-brand-700 underline-offset-2 hover:underline"
        >
          {layoutStrings.phoneNumber}
        </a>
      </div>
    </header>
  );
}

/** The footer: the same surfaces as the nav, plus the order promise. */
export function PublicFooter() {
  return (
    <footer className="site-footer mt-10 border-t border-frame bg-paper-tint print:hidden">
      <div className="mx-auto w-full max-w-content px-4 py-6 font-sans-ar text-meta text-ink-muted">
        <nav aria-label={layoutStrings.footerNavLabel}>
          <ul className="flex flex-wrap gap-x-5 gap-y-1">
            {NAV_LINKS.map((link) => (
              <li key={link.href}>
                <a
                  href={link.href}
                  className="underline-offset-2 hover:text-brand-700 hover:underline"
                >
                  {link.label}
                </a>
              </li>
            ))}
            <li>
              <a
                href="/pages/gulf"
                className="underline-offset-2 hover:text-brand-700 hover:underline"
              >
                {layoutStrings.gulf}
              </a>
            </li>
          </ul>
        </nav>
        <p className="mt-3">{layoutStrings.footerNote}</p>
      </div>
    </footer>
  );
}

/**
 * Public chrome shared by every content page: the masthead carries the seal,
 * the four content entrances and the phone (legacy continuity), and the footer
 * repeats them with the order promise. Plain anchors keep it complete with
 * JavaScript disabled.
 */
export default function PublicLayout() {
  return (
    <div className="min-h-dvh bg-paper">
      <PublicHeader />
      <main id="main" className="mx-auto w-full max-w-content px-4 py-6">
        <Outlet />
      </main>
      <PublicFooter />
    </div>
  );
}
