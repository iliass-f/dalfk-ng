/** Arabic strings for the author roster. */
export const authorsStrings = {
  breadcrumb: "المؤلفون",
  title: "المؤلفون",
  description:
    "مؤلفو دار الآفاق المغربية: أساتذة القانون والمحامون والباحثون، وأعمالهم المنشورة.",
  intro: "كل مؤلف له صفحة تجمع أعماله وطبعاتها.",
  count: (count: number) =>
    count === 1 ? "عمل واحد" : `${count} أعمال`,
  noWorks: "لا أعمال منشورة بعد",
  empty: "لا يوجد مؤلفون بعد. عد قريبًا.",
  photoAlt: (name: string) => `صورة ${name}`,
} as const;
