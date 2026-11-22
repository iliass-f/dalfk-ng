/** Arabic strings for the shared breadcrumb. */
export const breadcrumbStrings = {
  navLabel: "مسار الصفحة",
  separatorLabel: "/",
} as const;

export interface BreadcrumbItem {
  label: string;
  /** Omit on the current page — it is rendered as plain text, not a link. */
  href?: string;
}
