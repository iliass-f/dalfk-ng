/** Arabic strings for pagination and listing filters. */
export const paginationStrings = {
  navLabel: "تصفّح الصفحات",
  previous: "السابق",
  next: "التالي",
  page: (number: number) => `الصفحة ${number}`,
  current: (number: number) => `الصفحة ${number}، الحالية`,
} as const;

export const filterStrings = {
  navLabel: "تصفية حسب التوفّر",
  all: "الكل",
  available: "متوفر",
  onOrder: "متوفر طلبًا",
  outOfPrint: "نفدت",
} as const;

export const listingStrings = {
  emptyTitle: "لا كتب هنا بعد",
  emptyDated: (date: string) =>
    `لا توجد كتب في هذا القسم حتى ${date}. نضيف الطبعات الجديدة فور صدورها.`,
  emptyFiltered: (date: string) =>
    `لا توجد كتب بهذه الحالة حتى ${date}. جرّب عرض كل الكتب.`,
  browse: "تصفّح كل الكتب",
  whatsNew: "إصدارات جديدة",
  updated: (date: string) => `آخر تحديث: ${date}`,
  showing: (from: number, to: number, total: number) =>
    `عرض ${from}–${to} من ${total}`,
  // Story 1.15 — progressive enhancement; pagination stays in the HTML.
  loadingMore: "جارٍ تحميل المزيد…",
  loadMoreFailed: "تعذّر تحميل المزيد الآن. يمكنك متابعة التصفّح عبر روابط الصفحات.",
  retryLoad: "أعد المحاولة",
  moreLoaded: (count: number, page: number) =>
    count === 1
      ? `أُضيفت نتيجة جديدة — الصفحة ${page}`
      : `أُضيفت ${count} نتيجة جديدة — الصفحة ${page}`,
} as const;
