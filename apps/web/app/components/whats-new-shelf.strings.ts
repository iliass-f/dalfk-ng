/** Arabic copy for the dated what's-new shelf (Story 1.10). */
export const whatsNewStrings = {
  title: "إصدارات جديدة",
  intro:
    "أحدث الطبعات وعودة الكتب إلى المخزون خلال الثلاثين يومًا الأخيرة، بحسب تاريخ الحدث.",
  newEdition: "طبعة جديدة",
  restock: "عاد إلى المخزون",
  empty: "لا إصدارات جديدة في الثلاثين يومًا الأخيرة",
  browse: "تصفّح كل الكتب",
  window: (days: string) => `${days} يومًا`,
  entryAria: (title: string, kind: string, date: string) =>
    `${title} — ${kind}، ${date}`,
} as const;
