/** Arabic strings for the catalog card grid (page chrome, not catalog data). */
export const bookGridStrings = {
  orderByPhone: "اطلبه هاتفيًا",
  unavailable: "غير متوفرة حاليًا",
  edition: (number: number) => `الطبعة ${number}`,
  editionsLabel: "طبعات الكتاب",
  editionLinkAria: (number: number, isCurrent: boolean) =>
    isCurrent ? `الطبعة ${number} — الطبعة الحالية` : `الطبعة ${number}`,
} as const;
