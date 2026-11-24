import { useEffect, useRef, useState } from "react";
import { redirect, useLoaderData, useRevalidator } from "react-router";

import { ApiError, apiFetch } from "../lib/api";
import type {
  LedgerOrder,
  LedgerPayload,
  OrderBookOption,
  OrderBookOptionsPayload,
  OrderQuickAddBody,
  OrderQuickAddValues,
  OrderStateKey,
} from "../lib/admin-types";
import {
  LedgerView,
  type CustomerCorrectionValues,
  type CustomerMutationResult,
} from "../components/order-ledger";
import { ledgerStrings } from "../strings";
import { ErrorPanel } from "./root";

/**
 * Story 5.1 — the Order Ledger route.
 *
 * The loader is the day's list (server state, never copied into a store). The
 * quick-add row posts to the session-gated admin API, keeps the form values on
 * any failure, and shows the duplicate prompt before a second order for the
 * same phone is created.
 */
export async function ordersLoader() {
  try {
    return await apiFetch<LedgerPayload>("/api/admin/orders");
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      throw redirect("/login");
    }
    throw error;
  }
}

/** Story 5.2 — the ledger refreshes in place every 30 seconds. */
export const LEDGER_POLL_MS = 30_000;

export function OrdersRouteBoundary() {
  return (
    <section>
      <ErrorPanel />
    </section>
  );
}

export function OrdersHydrateFallback() {
  return (
    <div className="mx-auto w-full max-w-5xl px-4 py-6" aria-busy="true">
      <p role="status" className="sr-only">
        {ledgerStrings.loading}
      </p>
      <div className="h-8 w-48 bg-paper-tint" />
      <div className="mt-4 h-40 w-full border border-frame bg-paper-tint" />
      <div className="mt-6 h-24 w-full border border-frame bg-paper-tint" />
    </div>
  );
}

function toBody(
  values: OrderQuickAddValues,
  confirmDuplicate: boolean,
): OrderQuickAddBody {
  return {
    title: values.title.trim(),
    quantity: values.quantity,
    unit_price_centimes: Math.round(values.priceMad * 100),
    phone: values.phone.trim(),
    city: values.city.trim() || null,
    note: values.note.trim() || null,
    source: values.source,
    book_id: values.bookId,
    confirm_duplicate: confirmDuplicate,
  };
}

export default function OrdersRoute() {
  const payload = useLoaderData<typeof ordersLoader>();
  const revalidator = useRevalidator();
  const [suggestions, setSuggestions] = useState<OrderBookOption[]>([]);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [duplicatePhone, setDuplicatePhone] = useState<string | null>(null);
  const [resetToken, setResetToken] = useState(0);
  const searchTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  function search(query: string) {
    if (searchTimer.current) clearTimeout(searchTimer.current);
    const trimmed = query.trim();
    if (trimmed.length < 2) {
      setSuggestions([]);
      return;
    }
    searchTimer.current = setTimeout(() => {
      void apiFetch<OrderBookOptionsPayload>(
        `/api/admin/orders/book-options?q=${encodeURIComponent(trimmed)}`,
      )
        .then((result) => setSuggestions(result.items))
        .catch(() => setSuggestions([]));
    }, 250);
  }

  useEffect(() => {
    const timer = setInterval(() => {
      revalidator.revalidate();
    }, LEDGER_POLL_MS);
    return () => clearInterval(timer);
  }, [revalidator]);

  async function transition(
    order: LedgerOrder,
    state: OrderStateKey,
    reason?: string,
  ) {    if (state === "cancelled" && !(reason ?? "").trim()) {
      setError(ledgerStrings.cancelReasonRequired);
      return;
    }
    setError(null);
    setErrors({});
    try {
      const response = await fetch(
        `/api/admin/orders/${order.id}/transitions`,
        {
          method: "POST",
          credentials: "same-origin",
          headers: {
            Accept: "application/json",
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ state, reason: reason ?? null }),
        },
      );
      const body = (await response.json().catch(() => null)) as
        | Record<string, unknown>
        | null;
      if (!response.ok) {
        setError(
          typeof body?.detail === "string"
            ? body.detail
            : ledgerStrings.genericError,
        );
        const fields =
          body?.fields && typeof body.fields === "object"
            ? (body.fields as Record<string, string>)
            : {};
        setErrors(fields);
        return;
      }
      revalidator.revalidate();
    } catch {
      setError(ledgerStrings.genericError);
    }
  }

  async function submit(
    values: OrderQuickAddValues,
    options: { confirmDuplicate?: boolean } = {},
  ) {    setBusy(true);
    setError(null);
    setErrors({});
    try {
      const response = await fetch("/api/admin/orders/quick-add", {
        method: "POST",
        credentials: "same-origin",
        headers: {
          Accept: "application/json",
          "Content-Type": "application/json",
        },
        body: JSON.stringify(
          toBody(values, options.confirmDuplicate ?? false),
        ),
      });
      const body = (await response.json().catch(() => null)) as
        | Record<string, unknown>
        | null;

      if (response.status === 409) {
        const duplicate = body?.duplicateOrder as LedgerOrder | null | undefined;
        setDuplicatePhone(duplicate?.phone ?? values.phone);
        return;
      }
      if (!response.ok) {
        const detail =
          typeof body?.detail === "string"
            ? body.detail
            : ledgerStrings.genericError;
        const fields =
          body?.fields && typeof body.fields === "object"
            ? (body.fields as Record<string, string>)
            : {};
        setErrors(fields);
        setError(detail);
        return;
      }

      setDuplicatePhone(null);
      setSuggestions([]);
      setResetToken((token) => token + 1);
      const created = body as LedgerOrder | null;
      if (created?.id) {
        revalidator.revalidate();
      }
    } catch {
      setError(ledgerStrings.genericError);
    } finally {
      setBusy(false);
    }
  }

  async function correctCustomer(
    order: LedgerOrder,
    values: CustomerCorrectionValues,
  ): Promise<CustomerMutationResult> {
    try {
      const response = await fetch(
        `/api/admin/orders/${order.id}/customer`,
        {
          method: "PATCH",
          credentials: "same-origin",
          headers: {
            Accept: "application/json",
            "Content-Type": "application/json",
          },
          body: JSON.stringify(values),
        },
      );
      const body = (await response.json().catch(() => null)) as
        | Record<string, unknown>
        | null;
      if (!response.ok) {
        return {
          ok: false,
          error:
            typeof body?.detail === "string"
              ? body.detail
              : ledgerStrings.genericError,
          fields:
            body?.fields && typeof body.fields === "object"
              ? (body.fields as Record<string, string>)
              : {},
        };
      }
      revalidator.revalidate();
      return { ok: true };
    } catch {
      return { ok: false, error: ledgerStrings.genericError };
    }
  }

  async function redactCustomer(
    order: LedgerOrder,
  ): Promise<CustomerMutationResult> {
    try {
      const response = await fetch(
        `/api/admin/orders/${order.id}/redact`,
        {
          method: "POST",
          credentials: "same-origin",
          headers: { Accept: "application/json" },
        },
      );
      if (!response.ok) {
        const body = (await response.json().catch(() => null)) as
          | Record<string, unknown>
          | null;
        return {
          ok: false,
          error:
            typeof body?.detail === "string"
              ? body.detail
              : ledgerStrings.genericError,
        };
      }
      revalidator.revalidate();
      return { ok: true };
    } catch {
      return { ok: false, error: ledgerStrings.genericError };
    }
  }

  return (
    <LedgerView
      payload={payload}
      suggestions={suggestions}
      errors={errors}
      error={error ?? undefined}
      busy={busy}
      duplicatePhone={duplicatePhone}
      resetToken={resetToken}
      refreshing={revalidator.state === "loading"}
      onSearch={search}
      onSubmit={submit}
      onCancelDuplicate={() => setDuplicatePhone(null)}
      onTransition={transition}
      onCorrect={correctCustomer}
      onRedact={redactCustomer}
    />
  );
}
