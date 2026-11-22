/**
 * Arabic strings for PriceTag. The currency is a fixed retail fact — the
 * component never renders "price on request" or an empty slot.
 */
export const priceTagStrings = {
  currency: "د.م.",
  currencySpoken: "درهم",
  accessible: (amount: string) => `السعر ${amount} ${priceTagStrings.currencySpoken}`,
} as const;
