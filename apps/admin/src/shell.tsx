import type { ReactNode } from "react";
import { Form, Link, NavLink } from "react-router";

import { Seal, SealDefs, cx } from "@dalfk/ui";

import type { StaffAccount } from "./lib/api";
import {
  ADMIN_MANAGER_NAV_ITEMS,
  ADMIN_NAV_ITEMS,
  adminStrings,
} from "./strings";

/**
 * The admin's RTL shell (Story 2.2).
 *
 * Landmarks are explicit (`header` → `nav` → `main`), every interactive target
 * is at least 56px (the counter-tablet floor), and there is deliberately no
 * dashboard furniture: no charts, widgets, counters or access trees. The
 * nav renders only shipped surfaces via `ADMIN_NAV_ITEMS`; manager surfaces
 * are added only for an account holding the one flag.
 */

const navItemClass = ({ isActive }: { isActive: boolean }) =>
  cx(
    "inline-flex min-h-14 items-center border-b-2 px-3 font-sans-ar text-body font-semibold",
    isActive
      ? "border-brand-700 text-brand-900"
      : "border-transparent text-ink-muted hover:border-brand-500 hover:text-brand-900",
  );

export interface AdminShellProps {
  account: StaffAccount;
  children: ReactNode;
}

export function AdminShell({ account, children }: AdminShellProps) {
  return (
    <div className="flex min-h-screen flex-col bg-paper text-ink">
      <SealDefs />
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:start-4 focus:top-4 focus:z-50 focus:inline-flex focus:min-h-14 focus:items-center focus:border focus:border-brand-700 focus:bg-paper focus:px-4 focus:font-sans-ar focus:text-body focus:text-brand-900 print:hidden"
      >
        {adminStrings.skipToContent}
      </a>

      <header className="border-b border-frame bg-paper print:hidden">
        <div className="mx-auto flex w-full max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-2">
          <Link
            to="/books"
            className="flex min-h-14 items-center gap-2 text-brand-900"
          >
            <Seal size={28} />
            <span className="font-naskh text-h3 font-bold">
              {adminStrings.brand}
            </span>
          </Link>

          <nav
            aria-label={adminStrings.primaryNav}
            className="flex items-stretch"
          >
            {[...ADMIN_NAV_ITEMS, ...(account.can_manage_users ? ADMIN_MANAGER_NAV_ITEMS : [])].map(
              (item) => (
                <NavLink key={item.to} to={item.to} className={navItemClass}>
                  {item.label}
                </NavLink>
              ),
            )}
          </nav>

          <div className="ms-auto flex flex-wrap items-center gap-3">
            <p className="font-sans-ar text-meta text-ink-muted">
              {adminStrings.signedInAs}{" "}
              <strong className="font-semibold text-ink">
                {account.account_name}
              </strong>
            </p>
            <Form method="post" action="/logout">
              <button
                type="submit"
                className="inline-flex min-h-14 items-center border border-frame px-4 font-sans-ar text-label font-semibold text-brand-700 hover:border-brand-500 hover:bg-brand-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus"
              >
                {adminStrings.logout}
              </button>
            </Form>
          </div>
        </div>
      </header>

      <main
        id="main"
        tabIndex={-1}
        className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 print:max-w-none print:p-0"
      >
        {children}
      </main>
    </div>
  );
}
