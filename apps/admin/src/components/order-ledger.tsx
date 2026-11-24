import { useState } from "react";
import type { FormEvent } from "react";

import { cx } from "@dalfk/ui";

import type {
  LedgerOrder,
  LedgerPayload,
  OrderBookOption,
  OrderQuickAddValues,
  OrderSourceKey,
  OrderStateKey,
} from "../lib/admin-types";
import { formatWhen } from "../lib/datetime";
import { money } from "../lib/money";
import { telHref, whatsappHref } from "../lib/phone";
import { ledgerStrings, slipStrings } from "../strings";

/**
 * Story 5.1 — the Order Ledger's inline quick-add row and list.
 *
 * The row is deliberately the first focusable element on the page: every field
 * has a visible Arabic label, the title searches existing books while still
 * accepting free text, and the total is computed by the server. The duplicate
 * prompt is a confirmation, never a silent second order.
 */

const inputClass =
  "min-h-14 w-full border border-frame bg-paper px-3 font-sans-ar text-body text-ink placeholder:text-ink-faint focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus";
const labelClass = "font-sans-ar text-label font-semibold text-ink";
const errorClass = "font-sans-ar text-meta text-stock-out";
const hintClass = "font-sans-ar text-meta text-ink-muted";

const SOURCE_LABELS: Record<OrderSourceKey, string> = {
  web: ledgerStrings.sourceWeb,
  whatsapp: ledgerStrings.sourceWhatsapp,
  phone: ledgerStrings.sourcePhone,
};

const STATE_LABELS: Record<OrderStateKey, string> = {
  new: ledgerStrings.stateNew,
  contacted: ledgerStrings.stateContacted,
  prepared: ledgerStrings.statePrepared,
  done: ledgerStrings.stateDone,
  cancelled: ledgerStrings.stateCancelled,
};

const EMPTY_VALUES: OrderQuickAddValues = {
  title: "",
  quantity: 1,
  priceMad: 0,
  phone: "",
  city: "",
  note: "",
  source: "phone",
  bookId: null,
};

const OPERATIONAL_STATES: OrderStateKey[] = [
  "new",
  "contacted",
  "prepared",
  "done",
];

const STATE_TIMESTAMP: Record<OrderStateKey, keyof LedgerOrder> = {
  new: "createdAt",
  contacted: "contactedAt",
  prepared: "preparedAt",
  done: "doneAt",
  cancelled: "cancelledAt",
}

function PhoneIcon() {
  return (
    <svg
      viewBox="0 0 20 20"
      className="size-4 shrink-0"
      aria-hidden="true"
      focusable="false"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M5 3.5h2l1 3-1.5 1a9 9 0 0 0 6 6L14 12l3 1v2a2 2 0 0 1-2 2A12 12 0 0 1 3 5.5a2 2 0 0 1 2-2Z" />
    </svg>
  );
}

function WhatsAppIcon() {
  return (
    <svg
      viewBox="0 0 20 20"
      className="size-4 shrink-0"
      aria-hidden="true"
      focusable="false"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M10 3a7 7 0 0 0-6 10.5L3.5 17l3.6-.9A7 7 0 1 0 10 3Z" />
      <path d="M7.5 7.5c.4 1.9 2.1 3.8 4.5 4.5" />
    </svg>
  );
}

export interface OrderQuickAddRowProps {
  suggestions?: OrderBookOption[];
  errors?: Record<string, string>;
  error?: string;
  busy?: boolean;
  duplicatePhone?: string | null;
  resetToken?: number;
  onSearch?: (query: string) => void;
  onSubmit?: (
    values: OrderQuickAddValues,
    options?: { confirmDuplicate?: boolean },
  ) => void;
  onCancelDuplicate?: () => void;
}

export function OrderQuickAddRow({
  suggestions = [],
  errors = {},
  error,
  busy = false,
  duplicatePhone = null,
  onSearch,
  onSubmit,
  onCancelDuplicate,
}: OrderQuickAddRowProps) {
  const [values, setValues] = useState<OrderQuickAddValues>(EMPTY_VALUES);

  function update<K extends keyof OrderQuickAddValues>(
    key: K,
    value: OrderQuickAddValues[K],
  ) {
    setValues((current) => ({ ...current, [key]: value }));
  }

  function onTitleChange(value: string) {
    update("title", value);
    const match = suggestions.find((option) => option.titleAr === value);
    if (match) {
      setValues((current) => ({
        ...current,
        title: match.titleAr,
        bookId: match.id,
        priceMad:
          match.priceCentimes === null ? current.priceMad : match.priceCentimes / 100,
      }));
    } else {
      update("bookId", null);
    }
    onSearch?.(value);
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onSubmit?.(values, { confirmDuplicate: Boolean(duplicatePhone) });
  }

  return (
    <section
      aria-labelledby="quick-add-title"
      className="border border-frame bg-paper p-4"
    >
      <h2
        id="quick-add-title"
        className="font-naskh text-h2 font-bold text-brand-900"
      >
        {ledgerStrings.quickAddTitle}
      </h2>
      <p className="mt-1 font-sans-ar text-meta text-ink-muted">
        {ledgerStrings.quickAddHint}
      </p>

      <form className="mt-4" onSubmit={submit} noValidate>
        {error ? (
          <p role="alert" className="mb-3 font-sans-ar text-body text-stock-out">
            {error}
          </p>
        ) : null}
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          <div className="flex flex-col gap-1 xl:col-span-2">
            <label htmlFor="quick-add-book" className={labelClass}>
              {ledgerStrings.titleLabel}
            </label>
            <input
              id="quick-add-book"
              name="title"
              value={values.title}
              onChange={(event) => onTitleChange(event.target.value)}
              list="ledger-book-options"
              autoComplete="off"
              placeholder={ledgerStrings.titlePlaceholder}
              aria-invalid={Boolean(errors.title)}
              aria-describedby={errors.title ? "quick-add-title-error" : undefined}
              className={inputClass}
            />
            <datalist id="ledger-book-options">
              {suggestions.map((option) => (
                <option key={option.id} value={option.titleAr}>
                  {option.priceCentimes === null
                    ? option.titleAr
                    : `${option.titleAr} — ${money(option.priceCentimes)}`}
                </option>
              ))}
            </datalist>
            {errors.title ? (
              <p id="quick-add-title-error" className={errorClass} role="alert">
                {errors.title}
              </p>
            ) : null}
          </div>

          <fieldset className="flex flex-col gap-1">
            <legend className={labelClass}>{ledgerStrings.sourceLabel}</legend>
            <div className="flex min-h-14 items-stretch gap-2">
              {(["phone", "whatsapp"] as const).map((source) => (
                <label
                  key={source}
                  className={cx(
                    "inline-flex min-h-14 flex-1 cursor-pointer items-center gap-2 border px-3 font-sans-ar text-label font-semibold",
                    values.source === source
                      ? "border-brand-700 bg-brand-50 text-brand-900"
                      : "border-frame text-ink-muted",
                  )}
                >
                  <input
                    type="radio"
                    name="source"
                    value={source}
                    checked={values.source === source}
                    onChange={() => update("source", source)}
                  />
                  {SOURCE_LABELS[source]}
                </label>
              ))}
            </div>
          </fieldset>

          <div className="flex flex-col gap-1">
            <label htmlFor="quick-add-quantity" className={labelClass}>
              {ledgerStrings.quantityLabel}
            </label>
            <input
              id="quick-add-quantity"
              name="quantity"
              type="number"
              min={1}
              max={999}
              inputMode="numeric"
              value={values.quantity}
              onChange={(event) =>
                update("quantity", Number(event.target.value) || 0)
              }
              aria-invalid={Boolean(errors.quantity)}
              className={cx(inputClass, "font-sans-latin")}
            />
            <p className={hintClass}>{ledgerStrings.quantityHint}</p>
            {errors.quantity ? (
              <p className={errorClass} role="alert">
                {errors.quantity}
              </p>
            ) : null}
          </div>

          <div className="flex flex-col gap-1">
            <label htmlFor="quick-add-price" className={labelClass}>
              {ledgerStrings.priceLabel}
            </label>
            <input
              id="quick-add-price"
              name="price"
              type="number"
              min={0}
              step="0.01"
              inputMode="decimal"
              value={values.priceMad}
              onChange={(event) =>
                update("priceMad", Number(event.target.value) || 0)
              }
              aria-invalid={Boolean(errors.unit_price_centimes)}
              className={cx(inputClass, "font-sans-latin")}
            />
            <p className={hintClass}>{ledgerStrings.priceHint}</p>
            {errors.unit_price_centimes ? (
              <p className={errorClass} role="alert">
                {errors.unit_price_centimes}
              </p>
            ) : null}
          </div>

          <div className="flex flex-col gap-1">
            <label htmlFor="quick-add-phone" className={labelClass}>
              {ledgerStrings.phoneLabel}
            </label>
            <input
              id="quick-add-phone"
              name="phone"
              type="tel"
              dir="ltr"
              inputMode="tel"
              autoComplete="tel"
              value={values.phone}
              onChange={(event) => update("phone", event.target.value)}
              placeholder={ledgerStrings.phonePlaceholder}
              aria-invalid={Boolean(errors.phone)}
              aria-describedby={errors.phone ? "quick-add-phone-error" : undefined}
              className={cx(inputClass, "font-sans-latin text-start")}
            />
            {errors.phone ? (
              <p id="quick-add-phone-error" className={errorClass} role="alert">
                {errors.phone}
              </p>
            ) : null}
          </div>

          <div className="flex flex-col gap-1">
            <label htmlFor="quick-add-city" className={labelClass}>
              {ledgerStrings.cityLabel}
            </label>
            <input
              id="quick-add-city"
              name="city"
              value={values.city}
              onChange={(event) => update("city", event.target.value)}
              placeholder={ledgerStrings.cityPlaceholder}
              className={inputClass}
            />
          </div>

          <div className="flex flex-col gap-1 md:col-span-2 xl:col-span-3">
            <label htmlFor="quick-add-note" className={labelClass}>
              {ledgerStrings.noteLabel}
            </label>
            <input
              id="quick-add-note"
              name="note"
              value={values.note}
              onChange={(event) => update("note", event.target.value)}
              placeholder={ledgerStrings.notePlaceholder}
              className={inputClass}
            />
          </div>
        </div>

        {duplicatePhone ? (
          <div
            role="alert"
            className="mt-4 border border-stock-on-order bg-paper p-3"
          >
            <p className="font-sans-ar text-body font-semibold text-ink">
              {ledgerStrings.duplicate}
            </p>
            <p className="mt-1 font-sans-ar text-meta text-ink-muted">
              {ledgerStrings.duplicateHint} ({duplicatePhone})
            </p>
            <div className="mt-3 flex flex-wrap gap-2">
              <button
                type="submit"
                className="min-h-14 border border-brand-700 bg-brand-700 px-4 font-sans-ar text-label font-semibold text-paper"
              >
                {ledgerStrings.confirmDuplicate}
              </button>
              <button
                type="button"
                onClick={onCancelDuplicate}
                className="min-h-14 border border-frame px-4 font-sans-ar text-label font-semibold text-ink"
              >
                {ledgerStrings.cancel}
              </button>
            </div>
          </div>
        ) : (
          <button
            type="submit"
            disabled={busy}
            className="mt-4 inline-flex min-h-14 items-center border border-brand-700 bg-brand-700 px-6 font-sans-ar text-label font-semibold text-paper disabled:opacity-60"
          >
            {busy ? ledgerStrings.adding : ledgerStrings.add}
          </button>
        )}
      </form>
    </section>
  );
}

export interface CustomerCorrectionValues {
  name: string;
  phone: string;
  city: string;
  note: string;
}

export interface CustomerMutationResult {
  ok: boolean;
  error?: string;
  fields?: Record<string, string>;
}

export interface OrderRowProps {
  order: LedgerOrder;
  onTransition?: (
    order: LedgerOrder,
    state: OrderStateKey,
    reason?: string,
  ) => void;
  /** Story 5.9 — rectification on the same card (access is the card itself). */
  onCorrect?: (
    order: LedgerOrder,
    values: CustomerCorrectionValues,
  ) => Promise<CustomerMutationResult>;
  onRedact?: (order: LedgerOrder) => Promise<CustomerMutationResult>;
}

function CustomerDataTools({
  order,
  onCorrect,
  onRedact,
}: {
  order: LedgerOrder;
  onCorrect?: OrderRowProps["onCorrect"];
  onRedact?: OrderRowProps["onRedact"];
}) {
  const [correction, setCorrection] = useState<CustomerCorrectionValues>({
    name: order.name ?? "",
    phone: order.phone ?? "",
    city: order.city ?? "",
    note: order.note ?? "",
  });
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState<"done" | "failed" | null>(null);

  const anonymized = Boolean(order.anonymizedAt);

  async function copyData() {
    const text = [order.name, order.phone, order.city, order.note]
      .filter(Boolean)
      .join("\n");
    if (!text) {
      setCopied("failed");
      return;
    }
    try {
      await navigator.clipboard.writeText(text);
      setCopied("done");
    } catch {
      setCopied("failed");
    }
  }

  async function saveCorrection(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || !onCorrect) return;
    setBusy(true);
    setError(null);
    setFieldErrors({});
    const result = await onCorrect(order, correction);
    setBusy(false);
    if (!result.ok) {
      setError(result.error ?? ledgerStrings.genericError);
      setFieldErrors(result.fields ?? {});
    }
  }

  async function removeData() {
    if (busy || !onRedact) return;
    setBusy(true);
    setError(null);
    const result = await onRedact(order);
    setBusy(false);
    if (!result.ok) {
      setError(result.error ?? ledgerStrings.genericError);
    }
  }

  return (
    <section
      aria-labelledby={`order-${order.id}-customer-title`}
      className="mt-3 border border-frame p-3"
    >
      <h4
        id={`order-${order.id}-customer-title`}
        className="font-sans-ar text-label font-semibold text-brand-900"
      >
        {anonymized
          ? ledgerStrings.anonymizedBadge
          : ledgerStrings.customerToolsTitle}
      </h4>

      {anonymized ? (
        <p className="mt-1 font-sans-ar text-meta text-ink-muted">
          {ledgerStrings.anonymizedHint}
        </p>
      ) : (
        <>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={copyData}
              className="inline-flex min-h-11 items-center border border-frame px-3 font-sans-ar text-label font-semibold text-ink hover:border-brand-500 hover:bg-brand-50"
            >
              {ledgerStrings.copyCustomer}
            </button>
            <p
              role="status"
              aria-live="polite"
              className="min-h-5 font-sans-ar text-meta text-ink-muted"
            >
              {copied === "done"
                ? ledgerStrings.copied
                : copied === "failed"
                  ? ledgerStrings.copyFailed
                  : ""}
            </p>
          </div>

          <details className="mt-2 border border-frame">
            <summary className="inline-flex min-h-11 cursor-pointer items-center px-3 font-sans-ar text-label font-semibold text-brand-700">
              {ledgerStrings.correctCustomer}
            </summary>
            <form
              onSubmit={saveCorrection}
              noValidate
              className="border-t border-frame p-3"
            >
              <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                {(
                  [
                    ["name", ledgerStrings.customerNameLabel],
                    ["phone", ledgerStrings.phoneLabel],
                    ["city", ledgerStrings.cityLabel],
                    ["note", ledgerStrings.noteLabel],
                  ] as const
                ).map(([field, label]) => (
                  <div key={field} className="flex flex-col gap-1">
                    <label
                      htmlFor={`order-${order.id}-${field}`}
                      className="font-sans-ar text-label font-semibold text-ink"
                    >
                      {label}
                    </label>
                    <input
                      id={`order-${order.id}-${field}`}
                      name={field}
                      type={field === "phone" ? "tel" : "text"}
                      dir={field === "phone" ? "ltr" : undefined}
                      value={correction[field]}
                      onChange={(event) =>
                        setCorrection((current) => ({
                          ...current,
                          [field]: event.target.value,
                        }))
                      }
                      aria-invalid={Boolean(fieldErrors[field])}
                      aria-describedby={
                        fieldErrors[field]
                          ? `order-${order.id}-${field}-error`
                          : undefined
                      }
                      className="min-h-11 w-full border border-frame bg-paper px-3 font-sans-ar text-body text-ink"
                    />
                    {fieldErrors[field] ? (
                      <p
                        id={`order-${order.id}-${field}-error`}
                        role="alert"
                        className="font-sans-ar text-meta text-stock-out"
                      >
                        {fieldErrors[field]}
                      </p>
                    ) : null}
                  </div>
                ))}
              </div>
              <button
                type="submit"
                className="mt-3 inline-flex min-h-11 items-center border border-brand-700 bg-brand-700 px-4 font-sans-ar text-label font-semibold text-paper hover:bg-brand-900"
              >
                {busy
                  ? ledgerStrings.savingCorrection
                  : ledgerStrings.saveCorrection}
              </button>
            </form>
          </details>

          <details className="mt-2 border border-stock-out">
            <summary className="inline-flex min-h-11 cursor-pointer items-center px-3 font-sans-ar text-label font-semibold text-stock-out">
              {ledgerStrings.deleteCustomer}
            </summary>
            <div className="border-t border-frame p-3">
              <p className="font-sans-ar text-meta text-ink-muted">
                {ledgerStrings.deleteCustomerWarning}
              </p>
              <button
                type="button"
                onClick={removeData}
                className="mt-2 inline-flex min-h-11 items-center border border-stock-out px-4 font-sans-ar text-label font-semibold text-stock-out"
              >
                {ledgerStrings.deleteCustomerConfirm}
              </button>
            </div>
          </details>
        </>
      )}

      {error ? (
        <p role="alert" className="mt-2 font-sans-ar text-meta text-stock-out">
          {error}
        </p>
      ) : null}
    </section>
  );
}

function OrderRow({
  order,
  onTransition,
  onCorrect,
  onRedact,
}: OrderRowProps) {
  const [cancelReason, setCancelReason] = useState("");
  const history = order.customerHistory ?? [];
  const totalOrders = order.customerOrderCount ?? 1;

  return (
    <article
      aria-labelledby={`order-${order.id}-title`}
      className="border-b border-frame px-3 py-4"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3
          id={`order-${order.id}-title`}
          className="font-naskh text-h3 font-bold text-brand-900"
        >
          {order.title}
        </h3>
        <span className="font-sans-ar text-label font-semibold text-brand-700">
          {money(order.totalCentimes)}
        </span>
      </div>

      {order.isStale ? (
        <p
          role="status"
          className="mt-2 flex items-center gap-2 border border-stock-on-order bg-paper px-2 py-1 font-sans-ar text-label font-semibold text-ink"
        >
          <span aria-hidden="true">⚠</span>
          <span>{ledgerStrings.stale}</span>
          <span className="font-normal text-ink-muted">
            {ledgerStrings.staleAnnounce(order.title)}
          </span>
        </p>
      ) : null}

      <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-2 font-sans-ar text-meta text-ink-muted">
        <span className="inline-flex min-h-8 items-center border border-frame px-2 font-semibold text-ink">
          {SOURCE_LABELS[order.source]}
        </span>
        {/* Real links (FR-22): the dialer opens on any device, and WhatsApp
            receives the international number without a lookup. A deleted
            customer has no number left to act on (Story 5.9). */}
        {order.phone ? (
          <>
            <a
              href={telHref(order.phone)}
              aria-label={ledgerStrings.callAria(order.phone)}
              className="inline-flex min-h-11 items-center gap-1 border border-frame px-2 font-semibold text-brand-700 hover:border-brand-500 hover:bg-brand-50"
            >
              <PhoneIcon />
              <span dir="ltr" className="font-sans-latin">
                {order.phone}
              </span>
            </a>
            <a
              href={whatsappHref(order.phone)}
              aria-label={ledgerStrings.whatsappAria(order.phone)}
              className="inline-flex min-h-11 items-center gap-1 border border-frame px-2 font-semibold text-brand-700 hover:border-brand-500 hover:bg-brand-50"
            >
              <WhatsAppIcon />
              {ledgerStrings.whatsappCustomer}
            </a>
          </>
        ) : (
          <span className="inline-flex min-h-8 items-center border border-frame px-2 text-ink-faint">
            {ledgerStrings.phoneMissing}
          </span>
        )}
        <span>
          {ledgerStrings.createdLabel} {formatWhen(order.createdAt)}
        </span>
        {/* Story 5.7 — one tap to the printable slip (FR-24). */}
        <a
          href={`/admin/orders/${order.id}/slip`}
          aria-label={slipStrings.printAria(order.title)}
          className="inline-flex min-h-11 items-center border border-frame px-2 font-semibold text-ink hover:border-brand-500 hover:bg-brand-50"
        >
          {slipStrings.printAction}
        </a>
      </div>

      <ul className="mt-2 font-sans-ar text-body text-ink">
        {order.lineItems.map((line, index) => (
          <li key={`${order.id}-${index}`}>
            {line.quantity} × {line.title}
          </li>
        ))}
      </ul>
      {order.city || order.note ? (
        <p className="mt-1 font-sans-ar text-meta text-ink-muted">
          {[order.city, order.note].filter(Boolean).join(" — ")}
        </p>
      ) : null}

      <div
        role="radiogroup"
        aria-label={ledgerStrings.stateGroupLabel}
        className="mt-3 flex flex-wrap gap-2"
      >
        {OPERATIONAL_STATES.map((state) => (
          <button
            key={state}
            type="button"
            aria-pressed={order.state === state}
            onClick={() => onTransition?.(order, state)}
            className={cx(
              "inline-flex min-h-14 items-center border px-3 font-sans-ar text-label font-semibold",
              order.state === state
                ? "border-brand-700 bg-brand-50 text-brand-900"
                : "border-frame text-ink-muted hover:border-brand-500 hover:text-brand-900",
            )}
          >
            {STATE_LABELS[state]}
          </button>
        ))}
      </div>

      <p className="mt-2 flex flex-wrap gap-x-4 gap-y-1 font-sans-ar text-meta text-ink-muted">
        {OPERATIONAL_STATES.map((state) => {
          const value = order[STATE_TIMESTAMP[state]];
          if (typeof value !== "string") return null;
          return (
            <span key={state}>
              {ledgerStrings.stateAt(
                STATE_LABELS[state],
                formatWhen(value),
              )}
            </span>
          );
        })}
        {order.cancelledAt ? (
          <span>
            {ledgerStrings.stateAt(
              ledgerStrings.stateCancelled,
              formatWhen(order.cancelledAt),
            )}
          </span>
        ) : null}
      </p>

      {/* Story 5.6: recognition by number alone — the customer's other orders,
          never an account, a login prompt or a profile. */}
      {totalOrders > 1 && (
        <section
          aria-labelledby={`order-${order.id}-history-title`}
          className="mt-3 border border-frame bg-paper-tint p-3"
        >
          <h4
            id={`order-${order.id}-history-title`}
            className="font-sans-ar text-label font-semibold text-brand-900"
          >
            {ledgerStrings.returningCustomer(totalOrders)}
          </h4>
          {history.length > 0 && (
            <>
              <p className="mt-1 font-sans-ar text-micro text-ink-muted">
                {ledgerStrings.historyTitle}
              </p>
              <ul className="mt-1 flex flex-col gap-1">
                {history.map((entry) => (
                  <li
                    key={entry.id}
                    className="flex flex-wrap items-baseline justify-between gap-x-3 border-b border-frame pb-1 last:border-b-0 last:pb-0"
                  >
                    <span className="font-naskh text-label text-ink">
                      {entry.title}
                    </span>
                    <span className="font-sans-ar text-micro text-ink-muted">
                      {ledgerStrings.historyMeta(
                        money(entry.totalCentimes),
                        STATE_LABELS[entry.state],
                        formatWhen(entry.createdAt),
                      )}
                    </span>
                  </li>
                ))}
              </ul>
            </>
          )}
        </section>
      )}

      <CustomerDataTools
        order={order}
        onCorrect={onCorrect}
        onRedact={onRedact}
      />

      <details className="mt-2 border border-frame">
        <summary className="inline-flex min-h-14 cursor-pointer items-center px-3 font-sans-ar text-label font-semibold text-stock-out">
          {ledgerStrings.cancelTitle}
        </summary>
        <div className="border-t border-frame p-3">
          <label
            htmlFor={`order-${order.id}-cancel-reason`}
            className="font-sans-ar text-label font-semibold text-ink"
          >
            {ledgerStrings.cancelReason}
          </label>
          <input
            id={`order-${order.id}-cancel-reason`}
            value={cancelReason}
            onChange={(event) => setCancelReason(event.target.value)}
            placeholder={ledgerStrings.cancelReasonPlaceholder}
            className="mt-1 min-h-14 w-full border border-frame bg-paper px-3 font-sans-ar text-body text-ink"
          />
          <p className="mt-1 font-sans-ar text-meta text-ink-muted">
            {ledgerStrings.cancelHint}
          </p>
          <button
            type="button"
            onClick={() =>
              onTransition?.(order, "cancelled", cancelReason.trim())
            }
            className="mt-2 inline-flex min-h-14 items-center border border-stock-out px-4 font-sans-ar text-label font-semibold text-stock-out"
          >
            {ledgerStrings.cancelConfirm}
          </button>
        </div>
      </details>
    </article>
  );
}

export interface LedgerViewProps extends OrderQuickAddRowProps {
  payload: LedgerPayload;
  refreshing?: boolean;
  onTransition?: (
    order: LedgerOrder,
    state: OrderStateKey,
    reason?: string,
  ) => void;
  onCorrect?: OrderRowProps["onCorrect"];
  onRedact?: OrderRowProps["onRedact"];
}

export function LedgerView({
  payload,
  suggestions,
  errors,
  error,
  busy,
  duplicatePhone,
  resetToken,
  refreshing = false,
  onSearch,
  onSubmit,
  onCancelDuplicate,
  onTransition,
  onCorrect,
  onRedact,
}: LedgerViewProps) {
  return (
    <section className="mx-auto max-w-5xl" aria-labelledby="ledger-title">
      <h1
        id="ledger-title"
        className="font-naskh text-h1 font-bold text-brand-900"
      >
        {ledgerStrings.title}
      </h1>
      <p className="mt-1 font-sans-ar text-body text-ink-muted">
        {ledgerStrings.intro}
      </p>

      <div className="mt-6">
        <OrderQuickAddRow
          key={resetToken}
          suggestions={suggestions}
          errors={errors}
          error={error}
          busy={busy}
          duplicatePhone={duplicatePhone}
          resetToken={resetToken}
          onSearch={onSearch}
          onSubmit={onSubmit}
          onCancelDuplicate={onCancelDuplicate}
        />
      </div>

      <div className="mt-8" aria-labelledby="ledger-list-title">
        <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-frame pb-2">
          <h2
            id="ledger-list-title"
            className="font-naskh text-h2 font-bold text-brand-900"
          >
            {ledgerStrings.listTitle}
          </h2>
          <p className="font-sans-ar text-meta text-ink-muted">
            {ledgerStrings.count(payload.items.length)}
          </p>
        </div>
        <p
          aria-live="polite"
          className="min-h-5 font-sans-ar text-meta text-ink-muted"
        >
          {refreshing ? ledgerStrings.refreshing : ""}
        </p>

        {payload.empty ? (
          <div className="py-8" role="status">
            <p className="font-sans-ar text-body font-semibold text-ink">
              {ledgerStrings.empty}
            </p>
            <p className="mt-1 font-sans-ar text-meta text-ink-muted">
              {ledgerStrings.emptyHint}
            </p>
          </div>
        ) : (
          <div>
            {payload.items.map((order) => (
              <OrderRow
                key={order.id}
                order={order}
                onTransition={onTransition}
                onCorrect={onCorrect}
                onRedact={onRedact}
              />
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
