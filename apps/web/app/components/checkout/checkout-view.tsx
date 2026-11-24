import { PriceTag, formatPrice } from "@dalfk/ui";
import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import {
  Button,
  FieldError,
  Input,
  Label,
  Text,
  TextArea,
  TextField,
} from "react-aria-components";

import { toArabicDigits } from "~/lib/format";
import {
  checkoutPhoneHint,
  formatCheckoutPhone,
  PHONE_HINT,
  validateCheckoutPhone,
} from "~/lib/phone";
import {
  cartCount,
  cartTotalCentimes,
  useCartStore,
  type CartItem,
} from "../cart/cart-store";
import { checkoutStrings } from "./checkout.strings";

const labelClass =
  "font-sans-ar text-label font-semibold text-ink";
const requiredMark = "after:content-['*'] after:ms-1 after:text-brand-700";
const inputClass =
  "min-h-12 w-full border border-frame bg-paper px-3 font-sans-ar text-body text-ink placeholder:text-ink-faint focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus data-[invalid]:border-stock-out";
const errorClass = "font-sans-ar text-label font-semibold text-stock-out";
const hintClass = "font-sans-ar text-micro text-ink-faint";
const primaryActionClass =
  "flex min-h-14 w-full items-center justify-center bg-brand-500 px-4 font-sans-ar text-body font-semibold text-paper hover:bg-brand-700 active:bg-brand-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus";
const secondaryActionClass =
  "flex min-h-11 w-full items-center justify-center border border-brand-500 px-4 font-sans-ar text-label font-semibold text-brand-700 hover:bg-brand-50";

export interface CheckoutValues {
  name: string;
  phone: string;
  city: string;
  note: string;
}

export type CheckoutField = keyof CheckoutValues;

export interface CheckoutFormViewProps {
  items: CartItem[];
  values: CheckoutValues;
  errors: Partial<Record<CheckoutField, string>>;
  busy: boolean;
  formError: string | null;
  onChange: (field: CheckoutField, value: string) => void;
  onBlur: (field: CheckoutField) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  whatsappHref: string;
  /** The invisible honeypot; real visitors never see or fill it. */
  website?: string;
  onWebsiteChange?: (value: string) => void;
}

/** The prefilled WhatsApp message: every line, the quantity and the total. */
export function whatsappOrderHref(items: CartItem[]): string {
  const lines = items.map((item) =>
    checkoutStrings.whatsappLine(item.title, toArabicDigits(item.quantity)),
  );
  const message = [
    checkoutStrings.whatsappIntro,
    ...lines,
    checkoutStrings.whatsappTotal(formatPrice(cartTotalCentimes(items))),
  ].join("\n");
  return `${checkoutStrings.whatsappHref}?text=${encodeURIComponent(message)}`;
}

export function CheckoutShell() {
  return (
    <div className="flex flex-col gap-4">
      <header className="flex flex-col gap-1">
        <h1 className="font-naskh text-h1 font-bold text-brand-900">
          {checkoutStrings.title}
        </h1>
        <p className="font-sans-ar text-meta text-ink-muted">
          {checkoutStrings.intro}
        </p>
      </header>
      <p role="status" className="font-sans-ar text-meta text-ink-muted">
        {checkoutStrings.loading}
      </p>
    </div>
  );
}

export function CheckoutEmpty() {
  return (
    <div className="flex flex-col gap-4">
      <header className="flex flex-col gap-1">
        <h1 className="font-naskh text-h1 font-bold text-brand-900">
          {checkoutStrings.title}
        </h1>
      </header>
      <section className="flex flex-col items-start gap-3 border border-frame bg-paper-tint p-6">
        <h2 className="font-naskh text-h2 font-bold text-ink">
          {checkoutStrings.emptyTitle}
        </h2>
        <p className="font-sans-ar text-meta text-ink-muted">
          {checkoutStrings.emptyHint}
        </p>
        <a href="/catalog" className={secondaryActionClass}>
          {checkoutStrings.browse}
        </a>
      </section>
    </div>
  );
}

export function CheckoutConfirmation({ message }: { message: string }) {
  return (
    <section
      aria-labelledby="checkout-confirmation-title"
      className="flex flex-col gap-3 border border-frame bg-paper p-6"
    >
      <h1
        id="checkout-confirmation-title"
        className="font-naskh text-h1 font-bold text-brand-900"
      >
        {checkoutStrings.confirmationTitle}
      </h1>
      {/* One atomic promise: payment and instant fulfilment are never implied. */}
      <p
        role="status"
        aria-live="polite"
        aria-atomic="true"
        className="font-sans-ar text-body-lg text-ink"
      >
        {message}
      </p>
      <p className="font-sans-ar text-meta text-ink-muted">
        {checkoutStrings.confirmationNote}
      </p>
      <a href="/catalog" className={secondaryActionClass}>
        {checkoutStrings.browse}
      </a>
    </section>
  );
}

function SummaryLine({ item }: { item: CartItem }) {
  return (
    <li className="flex items-baseline justify-between gap-3 border-b border-frame py-2 last:border-b-0">
      <span className="font-naskh text-label text-ink">
        {item.title}{" "}
        <span className="font-sans-ar text-micro text-ink-faint">
          × {toArabicDigits(item.quantity)}
        </span>
      </span>
      <PriceTag centimes={item.quantity * item.unitPriceCentimes} size="sm" />
    </li>
  );
}

/**
 * The checkout body, presentational for the prerender/tests and stateful in the
 * route wrapper below. React Aria owns the field semantics; validation is
 * explicit per field so blur can speak before submit, and a server error never
 * clears what the visitor typed.
 */
export function CheckoutFormView({
  items,
  values,
  errors,
  busy,
  formError,
  onChange,
  onBlur,
  onSubmit,
  whatsappHref,
  website = "",
  onWebsiteChange,
}: CheckoutFormViewProps) {
  const total = cartTotalCentimes(items);

  return (
    <div className="flex flex-col gap-5">
      <header className="flex flex-col gap-1">
        <h1 className="font-naskh text-h1 font-bold text-brand-900">
          {checkoutStrings.title}
        </h1>
        <p className="font-sans-ar text-meta text-ink-muted">
          {checkoutStrings.intro}
        </p>
      </header>

      <section
        aria-labelledby="checkout-summary-title"
        className="border border-frame bg-paper-tint p-4"
      >
        <h2
          id="checkout-summary-title"
          className="font-naskh text-h2 font-bold text-ink"
        >
          {checkoutStrings.summaryTitle}
        </h2>
        <p className="font-sans-ar text-meta text-ink-muted">
          {checkoutStrings.summaryItems(cartCount(items))}
        </p>
        <ul className="mt-2">
          {items.map((item) => (
            <SummaryLine key={item.slug} item={item} />
          ))}
        </ul>
        <p
          aria-live="polite"
          aria-atomic="true"
          className="mt-2 flex items-baseline justify-between gap-3"
        >
          <span className="font-sans-ar text-meta font-semibold text-ink">
            {checkoutStrings.total}
          </span>
          <PriceTag centimes={total} />
        </p>
        <a href={whatsappHref} className={`${secondaryActionClass} mt-3`}>
          {checkoutStrings.whatsapp}
        </a>
      </section>

      <form
        onSubmit={onSubmit}
        aria-busy={busy}
        noValidate
        className="flex flex-col gap-4"
      >
        {formError && (
          <p role="alert" className={errorClass}>
            {formError}
          </p>
        )}

        <TextField
          name="name"
          value={values.name}
          onChange={(value) => onChange("name", value)}
          isInvalid={Boolean(errors.name)}
          className="flex flex-col gap-1"
        >
          <Label className={`${labelClass} ${requiredMark}`}>
            {checkoutStrings.nameLabel}
          </Label>
          <Input
            autoComplete="name"
            placeholder={checkoutStrings.namePlaceholder}
            onBlur={() => onBlur("name")}
            className={inputClass}
          />
          {errors.name && (
            <FieldError className={errorClass}>{errors.name}</FieldError>
          )}
        </TextField>

        <TextField
          name="phone"
          value={values.phone}
          onChange={(value) => onChange("phone", value)}
          isInvalid={Boolean(errors.phone)}
          className="flex flex-col gap-1"
        >
          <Label className={`${labelClass} ${requiredMark}`}>
            {checkoutStrings.phoneLabel}
          </Label>
          <Input
            type="tel"
            inputMode="tel"
            autoComplete="tel"
            dir="ltr"
            onBlur={() => onBlur("phone")}
            className={`${inputClass} text-start`}
          />
          {errors.phone && (
            <FieldError className={errorClass}>{errors.phone}</FieldError>
          )}
          <Text slot="description" className={hintClass}>
            {values.phone.trim()
              ? `${checkoutPhoneHint(values.phone)} · ${PHONE_HINT}`
              : PHONE_HINT}
          </Text>
        </TextField>

        <TextField
          name="city"
          value={values.city}
          onChange={(value) => onChange("city", value)}
          isInvalid={Boolean(errors.city)}
          className="flex flex-col gap-1"
        >
          <Label className={`${labelClass} ${requiredMark}`}>
            {checkoutStrings.cityLabel}
          </Label>
          <Input
            autoComplete="address-level2"
            placeholder={checkoutStrings.cityPlaceholder}
            onBlur={() => onBlur("city")}
            className={inputClass}
          />
          {errors.city && (
            <FieldError className={errorClass}>{errors.city}</FieldError>
          )}
        </TextField>

        <TextField
          name="note"
          value={values.note}
          onChange={(value) => onChange("note", value)}
          className="flex flex-col gap-1"
        >
          <Label className={labelClass}>{checkoutStrings.noteLabel}</Label>
          <TextArea
            rows={3}
            placeholder={checkoutStrings.notePlaceholder}
            className={inputClass}
          />
        </TextField>

        {/*
         * The honeypot: not reachable by tab, not announced, visually collapsed.
         * A form-filling bot trips it; a person never knows it exists.
         */}
        <div aria-hidden="true" className="absolute h-0 w-0 overflow-hidden opacity-0">
          <label htmlFor="checkout-website">website</label>
          <input
            id="checkout-website"
            name="website"
            type="text"
            tabIndex={-1}
            autoComplete="off"
            value={website}
            onChange={(event) => onWebsiteChange?.(event.target.value)}
          />
        </div>

        <Button type="submit" className={primaryActionClass}>
          {busy ? checkoutStrings.submitting : checkoutStrings.submit}
        </Button>
        <p className="text-center font-sans-ar text-micro text-ink-muted">
          {checkoutStrings.formHint}
        </p>
      </form>
    </div>
  );
}

interface OrderResponse {
  orderId?: number;
  message?: string;
  detail?: string;
  code?: string;
  fields?: Record<string, string>;
}

function CheckoutForm({
  items,
  onPlaced,
}: {
  items: CartItem[];
  onPlaced: (message: string) => void;
}) {
  const [values, setValues] = useState<CheckoutValues>({
    name: "",
    phone: "",
    city: "",
    note: "",
  });
  const [errors, setErrors] = useState<Partial<Record<CheckoutField, string>>>(
    {},
  );
  const [website, setWebsite] = useState("");
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const fieldError = (field: CheckoutField): string | null => {
    if (field === "name") {
      return values.name.trim() ? null : checkoutStrings.nameRequired;
    }
    if (field === "phone") {
      return validateCheckoutPhone(values.phone);
    }
    if (field === "city") {
      return values.city.trim() ? null : checkoutStrings.cityRequired;
    }
    return null;
  };

  const setFieldError = (field: CheckoutField, message: string | null) => {
    setErrors((previous) => {
      const next = { ...previous };
      if (message) {
        next[field] = message;
      } else {
        delete next[field];
      }
      return next;
    });
  };

  const handleBlur = (field: CheckoutField) =>
    setFieldError(field, fieldError(field));

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (busy) {
      return;
    }

    const next: Partial<Record<CheckoutField, string>> = {};
    for (const field of ["name", "phone", "city"] as const) {
      const message = fieldError(field);
      if (message) {
        next[field] = message;
      }
    }
    setErrors(next);
    setFormError(null);
    const firstInvalid = (["name", "phone", "city"] as const).find(
      (field) => next[field],
    );
    if (firstInvalid) {
      document
        .querySelector<HTMLElement>(`[name="${firstInvalid}"]`)
        ?.focus();
      return;
    }

    setBusy(true);
    try {
      const response = await fetch("/api/orders", {
        method: "POST",
        headers: {
          Accept: "application/json",
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          ...values,
          items: items.map(({ slug, quantity }) => ({ slug, quantity })),
          website,
        }),
      });
      const payload = (await response
        .json()
        .catch(() => null)) as OrderResponse | null;

      if (response.ok) {
        onPlaced(
          payload?.message ??
            checkoutStrings.promise(formatCheckoutPhone(values.phone)),
        );
        return;
      }
      if (response.status === 429) {
        setFormError(checkoutStrings.rateLimited);
        return;
      }

      const fields = payload?.fields ?? {};
      const itemProblem = fields.items;
      const fieldEntries = Object.entries(fields).filter(
        ([field]) => field !== "items",
      );
      if (fieldEntries.length > 0) {
        setErrors((previous) => {
          const merged = { ...previous };
          for (const [field, message] of fieldEntries) {
            if (
              ["name", "phone", "city", "note"].includes(field)
            ) {
              merged[field as CheckoutField] = message;
            }
          }
          return merged;
        });
      }
      setFormError(itemProblem ?? payload?.detail ?? checkoutStrings.genericError);
    } catch {
      setFormError(checkoutStrings.genericError);
    } finally {
      setBusy(false);
    }
  };

  return (
    <CheckoutFormView
      items={items}
      values={values}
      errors={errors}
      busy={busy}
      formError={formError}
      onChange={(field, value) => {
        setValues((previous) => ({ ...previous, [field]: value }));
        if (errors[field]) {
          setFieldError(field, null);
        }
      }}
      onBlur={handleBlur}
      onSubmit={handleSubmit}
      whatsappHref={whatsappOrderHref(items)}
      website={website}
      onWebsiteChange={setWebsite}
    />
  );
}

/**
 * The checkout page (Story 5.5).
 *
 * The persisted tray is read after first paint; until then the page is the
 * honest shell, not a claim that the tray is empty. Placing an order clears the
 * tray and swaps the whole form for the single atomic confirmation.
 */
export function CheckoutView() {
  const items = useCartStore((state) => state.items);
  const clear = useCartStore((state) => state.clear);
  const [hydrated, setHydrated] = useState(false);
  const [confirmation, setConfirmation] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    void Promise.resolve(useCartStore.persist.rehydrate())
      .catch(() => undefined)
      .finally(() => {
        if (alive) {
          setHydrated(true);
        }
      });
    return () => {
      alive = false;
    };
  }, []);

  if (!hydrated) {
    return <CheckoutShell />;
  }
  if (confirmation) {
    return <CheckoutConfirmation message={confirmation} />;
  }
  if (items.length === 0) {
    return <CheckoutEmpty />;
  }
  return (
    <CheckoutForm
      items={items}
      onPlaced={(message) => {
        clear();
        setConfirmation(message);
      }}
    />
  );
}
