/**
 * Arabic strings for StockChip. NFR-18: UI copy lives here, never inline in
 * the component file. The state must always be announced in full — the chip's
 * colour never carries meaning alone.
 */
export const stockChipStrings = {
  available: "متوفر",
  onOrder: "متوفر طلبًا",
  outOfPrint: "نفدت",
  availableState: "متوفر — يمكن طلبه الآن",
  onOrderState: "متوفر طلبًا — سيصلك عند توفّره",
  outOfPrintState: "نفدت",
  outOfPrintWithSuccessor: (successorLabel: string) =>
    `نفدت — ${successorLabel} متوفرة`,
  notify: "أخبرني عند التوفّر",
  notifyAria: "أخبرني عند توفّر هذا الكتاب",
  successorLink: "الطبعة الحالية ←",
  successorLinkAria: "انتقل إلى الطبعة الحالية",
} as const;
