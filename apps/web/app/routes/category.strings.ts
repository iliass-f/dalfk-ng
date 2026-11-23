/** Arabic strings for a category listing page. */
export const categoryStrings = {
  breadcrumb: "الفئات",
  title: (name: string) => `كتب ${name}`,
  titlePaged: (name: string, page: number) =>
    `كتب ${name} — الصفحة ${page}`,
  description: (name: string) =>
    `كتب دار الآفاق المغربية في ${name}: الطبعة الحالية، حالة التوفّر، والسعر الثابت.`,
  intro: "الطبعات الحالية في هذه الفئة — حالة المخزون كما هي اليوم.",
} as const;
