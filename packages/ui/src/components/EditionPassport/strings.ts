/**
 * Arabic strings for EditionPassport. Functions return whole sentences so RTL
 * word order is never assembled from fragments at the call site (NFR-18).
 */
export const editionPassportStrings = {
  title: "جواز الطبعة",
  currentBadge: "الطبعة الحالية",
  supersededBadge: "غير محدّثة",
  editionLabel: "الطبعة",
  printDateLabel: "تاريخ الطباعة",
  pagesLabel: "الصفحات",
  pagesValue: (count: number | string) => `${count} صفحة`,
  isbnLabel: "ردمك",
  successorLink: (editionNumber: number | string) =>
    `الطبعة ${editionNumber} تحلّ محلّ هذه ←`,
  successorLinkAria: (editionNumber: number | string) =>
    `الطبعة ${editionNumber} تحلّ محلّ هذه — انتقل إلى الطبعة الحالية`,
  archiveLine: (year: number | string) => `القانون كما كان عليه في ${year}`,
} as const;
