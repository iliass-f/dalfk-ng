import type { FieldPath } from "react-hook-form";

import type {
  AdminBookDetail,
  AdminBookUpdate,
  AdminEditionDetail,
  AttributionKindKey,
  LegalRoleKey,
  StockStateKey,
} from "./admin-types";

export interface EditorValues {
  titleAr: string;
  titleFr: string;
  description: string;
  categoryId: number | null;
  authorIds: number[];
  attributionKind: AttributionKindKey;
  attributionName: string;
  legalRole: LegalRoleKey;
  editionNumber: number | undefined;
  priceMad: number | undefined;
  printDate: string;
  stockState: StockStateKey;
  isbn: string;
  pageCount: number | undefined;
  widthMm: number | undefined;
  heightMm: number | undefined;
}

export function toFormValues(book: AdminBookDetail): EditorValues {
  const edition = book.edition;
  return {
    titleAr: book.titleAr,
    titleFr: book.titleFr ?? "",
    description: book.description,
    categoryId: book.categoryId,
    authorIds: book.authors.map((author) => author.id),
    attributionKind: book.attributionKind,
    attributionName: book.attributionName ?? "",
    legalRole: book.legalRole,
    editionNumber: edition?.editionNumber,
    priceMad: edition ? edition.priceCentimes / 100 : undefined,
    printDate: edition?.printDate ?? "",
    stockState: edition?.stockState ?? "unknown",
    isbn: edition?.isbn ?? "",
    pageCount: edition?.pageCount ?? undefined,
    widthMm: edition?.widthMm ?? undefined,
    heightMm: edition?.heightMm ?? undefined,
  };
}

/**
 * The one place dirhams become integer centimes. The API stores 7000 for
 * 70.00 MAD; rounding here keeps the fixed retail price exact on the wire.
 */
export function buildUpdatePayload(
  values: EditorValues,
  edition: AdminEditionDetail | null,
): AdminBookUpdate {
  return {
    title_ar: values.titleAr.trim(),
    title_fr: values.titleFr.trim() || null,
    description: values.description.trim() || null,
    category_id: values.categoryId,
    author_ids: values.authorIds,
    attribution_kind: values.attributionKind,
    attribution_name:
      values.attributionKind === "published_by"
        ? null
        : values.attributionName.trim() || null,
    legal_role: values.legalRole,
    edition: edition
      ? {
          edition_number: values.editionNumber ?? edition.editionNumber,
          price_centimes: Math.round((values.priceMad ?? 0) * 100),
          print_date: values.printDate || null,
          stock_state: values.stockState,
          isbn: values.isbn.trim() || null,
          page_count: values.pageCount ?? null,
          width_mm: values.widthMm ?? null,
          height_mm: values.heightMm ?? null,
        }
      : null,
  };
}

/** Server field names → react-hook-form field paths (beneath the control). */
export const SERVER_FIELD_TO_FORM: Record<string, FieldPath<EditorValues>> = {
  title_ar: "titleAr",
  title_fr: "titleFr",
  description: "description",
  category_id: "categoryId",
  author_ids: "authorIds",
  attribution_kind: "attributionKind",
  attribution_name: "attributionName",
  legal_role: "legalRole",
  edition_number: "editionNumber",
  price_centimes: "priceMad",
  print_date: "printDate",
  stock_state: "stockState",
  isbn: "isbn",
  page_count: "pageCount",
  width_mm: "widthMm",
  height_mm: "heightMm",
};
