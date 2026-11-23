/**
 * Arabic strings for AttributionLine. The role and the publisher name are
 * composed into one accessible sentence here, because splitting them into two
 * fragments breaks RTL word order for a screen reader.
 */
export const attributionLineStrings = {
  selfPublisher: "دار الآفاق المغربية للنشر والتوزيع",
  publishedBy: "صدر عن",
  distributedFor: "نُشر لـ",
  coPublished: "بالاشتراك مع",
  combined: (role: string, publisher: string) => `${role} ${publisher}`,
} as const;
