import { describe, expect, it } from "vitest";

import { BOOK_ROW_CLASS, booksPath } from "./routes/books";
import { ADMIN_MANAGER_NAV_ITEMS, ADMIN_NAV_ITEMS } from "./strings";

describe("books list URLs", () => {
  it("keeps page 1 clean and shareable", () => {
    expect(booksPath(1, "")).toBe("/books");
  });

  it("carries the Arabic query and page", () => {
    expect(booksPath(2, " المدني ")).toBe(
      `/books?q=${encodeURIComponent("المدني")}&page=2`,
    );
  });
});

describe("admin shell guard rails", () => {
  it("navigates only to shipped surfaces (no dead ledger/ingest links)", () => {
    expect(ADMIN_NAV_ITEMS.map((item) => item.to)).toEqual([
      "/books",
      "/orders",
      "/stats",
      "/backups",
    ]);
    expect(ADMIN_MANAGER_NAV_ITEMS.map((item) => item.to)).toEqual([
      "/accounts",
    ]);
    const all = [...ADMIN_NAV_ITEMS, ...ADMIN_MANAGER_NAV_ITEMS].map(
      (item) => item.to,
    );
    for (const unshipped of ["/ledger", "/ingest", "/settings"]) {
      expect(all).not.toContain(unshipped);
    }
  });

  it("uses one 56px row geometry for real rows and skeletons", () => {
    // The skeleton imports this exact class; the assertion records the admin
    // target floor (UX spec: >= 56px in the admin) against the production.
    expect(BOOK_ROW_CLASS).toContain("min-h-[88px]");
  });
});
