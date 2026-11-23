import { useState } from "react";
import type { ActionFunctionArgs } from "react-router";
import {
  redirect,
  useFetcher,
  useLoaderData,
  useRouteLoaderData,
} from "react-router";

import { cx } from "@dalfk/ui";

import { ApiError, apiFetch } from "../lib/api";
import type { StaffAccount } from "../lib/api";
import type {
  AccountQrPayload,
  AccountsPayload,
  StaffAccountSummary,
} from "../lib/admin-types";
import { accountsStrings } from "../strings";
import { ErrorPanel } from "./root";

/**
 * Story 2.6 — the manager roster. The route is unavailable to a helper: the
 * loader turns the API's 403 into a redirect, and the shell never renders the
 * nav entry without `can_manage_users`. The flag is a boolean on one account,
 * never an access tree; creating an account never grants it.
 */
export async function accountsLoader() {
  try {
    return await apiFetch<AccountsPayload>("/api/admin/accounts");
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      throw redirect("/login");
    }
    if (error instanceof ApiError && error.status === 403) {
      throw redirect("/books");
    }
    throw error;
  }
}

export interface AccountsActionResult {
  ok: boolean;
  error?: string;
  fields?: Record<string, string>;
  account?: StaffAccountSummary;
  qr?: string;
}

export async function accountsAction({
  request,
}: ActionFunctionArgs): Promise<AccountsActionResult> {
  const form = await request.formData();
  const intent = String(form.get("intent") ?? "");
  const accountId = String(form.get("account_id") ?? "");

  try {
    if (intent === "create") {
      const accountName = String(form.get("account_name") ?? "").trim();
      const result = await apiFetch<AccountQrPayload>("/api/admin/accounts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ account_name: accountName }),
      });
      return { ok: true, account: result.account, qr: result.qr };
    }

    if ((intent === "deactivate" || intent === "reissue-totp") && accountId) {
      if (intent === "reissue-totp") {
        const result = await apiFetch<AccountQrPayload>(
          `/api/admin/accounts/${accountId}/reissue-totp`,
          { method: "POST" },
        );
        return { ok: true, account: result.account, qr: result.qr };
      }
      const account = await apiFetch<StaffAccountSummary>(
        `/api/admin/accounts/${accountId}/deactivate`,
        { method: "POST" },
      );
      return { ok: true, account };
    }

    return { ok: false, error: accountsStrings.errorGeneric };
  } catch (error) {
    if (error instanceof ApiError) {
      if (error.status === 401) throw redirect("/login");
      if (error.status === 403) throw redirect("/books");
      return { ok: false, error: error.message, fields: error.fields };
    }
    return { ok: false, error: accountsStrings.errorGeneric };
  }
}

export function AccountsRouteBoundary() {
  return (
    <section>
      <ErrorPanel />
    </section>
  );
}

export function AccountsHydrateFallback() {
  return (
    <div className="mx-auto w-full max-w-4xl px-4 py-6" aria-busy="true">
      <p role="status" className="sr-only">
        {accountsStrings.loading}
      </p>
      <div className="h-8 w-48 bg-paper-tint" />
      <div className="mt-4 h-14 w-full bg-paper-tint" />
      <div className="mt-6 h-24 w-full border border-frame bg-paper-tint" />
    </div>
  );
}

function formatLastLogin(value: string | null): string {
  if (!value) return accountsStrings.neverLoggedIn;
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return accountsStrings.neverLoggedIn;
  return new Intl.DateTimeFormat("ar-MA", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

export default function AccountsRoute() {
  const data = useLoaderData<typeof accountsLoader>();
  const root = useRouteLoaderData("root") as
    | { account: StaffAccount }
    | undefined;
  const createFetcher = useFetcher<typeof accountsAction>();
  const rowFetcher = useFetcher<typeof accountsAction>();

  const [lastAction, setLastAction] = useState<
    "create" | "deactivate" | "reissue-totp" | null
  >(null);
  const [confirm, setConfirm] = useState<{
    id: number;
    intent: "deactivate" | "reissue-totp";
    name: string;
  } | null>(null);
  const [qrDismissed, setQrDismissed] = useState(false);

  const actionData =
    lastAction === "create" ? createFetcher.data : rowFetcher.data;
  const actionSuccess = actionData?.ok ? actionData : null;
  const createError =
    lastAction === "create" && createFetcher.data && !createFetcher.data.ok
      ? createFetcher.data
      : null;
  const rowError =
    lastAction !== null &&
    lastAction !== "create" &&
    rowFetcher.data &&
    !rowFetcher.data.ok
      ? rowFetcher.data
      : null;

  const showQr =
    !qrDismissed &&
    (lastAction === "create" || lastAction === "reissue-totp") &&
    Boolean(actionSuccess?.qr && actionSuccess.account);

  const successMessage = (() => {
    if (!actionSuccess?.account) return null;
    const name = actionSuccess.account.accountName;
    if (lastAction === "create") return accountsStrings.created(name);
    if (lastAction === "deactivate") return accountsStrings.deactivated(name);
    if (lastAction === "reissue-totp") return accountsStrings.reissued(name);
    return null;
  })();

  function submitRow(id: number, intent: "deactivate" | "reissue-totp") {
    setConfirm(null);
    setQrDismissed(false);
    setLastAction(intent);
    const form = new FormData();
    form.set("intent", intent);
    form.set("account_id", String(id));
    rowFetcher.submit(form, { method: "post" });
  }

  const busy =
    createFetcher.state !== "idle" || rowFetcher.state !== "idle";

  return (
    <section className="mx-auto max-w-4xl" aria-labelledby="accounts-title">
      <h1
        id="accounts-title"
        className="font-naskh text-h1 font-bold text-brand-900"
      >
        {accountsStrings.title}
      </h1>
      <p className="mt-1 font-sans-ar text-body text-ink-muted">
        {accountsStrings.intro}
      </p>

      <createFetcher.Form
        method="post"
        onSubmit={() => {
          setLastAction("create");
          setQrDismissed(false);
        }}
        className="mt-6 border border-frame p-4"
      >
        <input type="hidden" name="intent" value="create" />
        <h2 className="font-naskh text-h3 font-bold text-brand-900">
          {accountsStrings.createTitle}
        </h2>
        <div className="mt-3 flex flex-wrap items-start gap-3">
          <div className="min-w-0 flex-1 basis-64">
            <label
              htmlFor="new-account-name"
              className="font-sans-ar text-label font-semibold text-ink"
            >
              {accountsStrings.nameLabel}
            </label>
            <input
              id="new-account-name"
              name="account_name"
              required
              maxLength={80}
              dir="auto"
              autoComplete="off"
              placeholder={accountsStrings.namePlaceholder}
              aria-invalid={Boolean(createError?.fields?.account_name)}
              aria-describedby={
                createError?.fields?.account_name
                  ? "new-account-name-error"
                  : undefined
              }
              className="mt-1 min-h-14 w-full border border-frame bg-paper px-3 font-sans-ar text-body text-ink placeholder:text-ink-faint focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus"
            />
            {createError?.fields?.account_name && (
              <p
                id="new-account-name-error"
                role="alert"
                className="mt-1 font-sans-ar text-meta text-stock-out"
              >
                {createError.fields.account_name}
              </p>
            )}
          </div>
          <button
            type="submit"
            disabled={createFetcher.state !== "idle"}
            aria-busy={createFetcher.state !== "idle"}
            className="inline-flex min-h-14 items-center border border-brand-700 bg-brand-700 px-5 font-sans-ar text-body font-semibold text-paper hover:bg-brand-900 disabled:opacity-60"
          >
            {createFetcher.state !== "idle"
              ? accountsStrings.creating
              : accountsStrings.create}
          </button>
        </div>
      </createFetcher.Form>

      {showQr && actionSuccess?.qr && actionSuccess.account && (
        <section
          aria-live="polite"
          className="mt-4 border border-brand-700 bg-paper p-4"
        >
          <h2 className="font-naskh text-h3 font-bold text-brand-900">
            {accountsStrings.qrTitle}
          </h2>
          <p className="mt-1 font-sans-ar text-body text-ink">
            <strong className="font-semibold">
              {actionSuccess.account.accountName}
            </strong>
          </p>
          <p className="mt-1 font-sans-ar text-meta text-ink-muted">
            {accountsStrings.qrHint}
          </p>
          <img
            src={actionSuccess.qr}
            alt={accountsStrings.qrAlt(actionSuccess.account.accountName)}
            width={220}
            height={220}
            className="mt-3 border border-frame bg-paper"
          />
          <div className="mt-3">
            <button
              type="button"
              onClick={() => setQrDismissed(true)}
              className="inline-flex min-h-14 items-center border border-frame px-4 font-sans-ar text-label font-semibold text-brand-700 hover:border-brand-500"
            >
              {accountsStrings.closeQr}
            </button>
          </div>
        </section>
      )}

      {successMessage && !showQr && (
        <p
          role="status"
          aria-live="polite"
          className="mt-4 font-sans-ar text-meta text-stock-available"
        >
          {successMessage}
        </p>
      )}

      {createError && !createError.fields?.account_name && (
        <p
          role="alert"
          className="mt-4 border border-stock-out p-3 font-sans-ar text-meta text-stock-out"
        >
          {createError.error}
        </p>
      )}

      {rowError && (
        <p
          role="alert"
          className="mt-4 border border-stock-out p-3 font-sans-ar text-meta text-stock-out"
        >
          {rowError.error}
        </p>
      )}

      <h2 className="mt-8 font-naskh text-h3 font-bold text-brand-900">
        {accountsStrings.listTitle}
      </h2>
      {data.items.length === 0 ? (
        <p className="mt-2 font-sans-ar text-body text-ink-muted">
          {accountsStrings.empty}
        </p>
      ) : (
        <ul className="mt-2" aria-label={accountsStrings.listTitle}>
          {data.items.map((account) => {
            const isSelf =
              root?.account.account_name === account.accountName;
            const confirming = confirm?.id === account.id;
            return (
              <li
                key={account.id}
                className="border-b border-frame px-3 py-3"
              >
                <div className="flex flex-wrap items-center gap-2">
                  <p className="font-naskh text-h3 font-bold text-ink">
                    {account.accountName}
                  </p>
                  <span
                    className={cx(
                      "inline-flex min-h-8 items-center border px-2 font-sans-ar text-label font-semibold",
                      account.isActive
                        ? "border-stock-available text-stock-available"
                        : "border-ink-faint text-ink-muted",
                    )}
                  >
                    {account.isActive
                      ? accountsStrings.active
                      : accountsStrings.inactive}
                  </span>
                  {account.canManageUsers && (
                    <span className="inline-flex min-h-8 items-center border border-brand-700 bg-brand-50 px-2 font-sans-ar text-label font-semibold text-brand-900">
                      {accountsStrings.managerBadge}
                    </span>
                  )}
                  {isSelf && (
                    <span className="font-sans-ar text-meta text-ink-muted">
                      {accountsStrings.youBadge}
                    </span>
                  )}

                  <div className="ms-auto flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() =>
                        setConfirm({
                          id: account.id,
                          intent: "reissue-totp",
                          name: account.accountName,
                        })
                      }
                      disabled={busy}
                      className="inline-flex min-h-14 items-center border border-brand-700 bg-paper px-4 font-sans-ar text-label font-semibold text-brand-700 hover:bg-brand-50 disabled:opacity-60"
                    >
                      {accountsStrings.reissue}
                    </button>
                    {account.isActive && !isSelf && (
                      <button
                        type="button"
                        onClick={() =>
                          setConfirm({
                            id: account.id,
                            intent: "deactivate",
                            name: account.accountName,
                          })
                        }
                        disabled={busy}
                        className="inline-flex min-h-14 items-center border border-stock-out px-4 font-sans-ar text-label font-semibold text-stock-out hover:bg-paper disabled:opacity-60"
                      >
                        {accountsStrings.deactivate}
                      </button>
                    )}
                  </div>
                </div>

                <p className="mt-1 font-sans-ar text-meta text-ink-muted">
                  {accountsStrings.lastLogin}{" "}
                  {formatLastLogin(account.lastLoginAt)}
                </p>
                {isSelf && (
                  <p className="mt-1 font-sans-ar text-meta text-ink-muted">
                    {accountsStrings.selfDeactivateHint}
                  </p>
                )}

                {confirming && confirm && (
                  <div className="mt-2 border border-brand-500 bg-paper-tint p-3">
                    <p
                      role="alert"
                      className="font-sans-ar text-body text-ink"
                    >
                      {confirm.intent === "deactivate"
                        ? accountsStrings.confirmDeactivate(confirm.name)
                        : accountsStrings.confirmReissue(confirm.name)}
                    </p>
                    <div className="mt-2 flex flex-wrap gap-2">
                      <button
                        type="button"
                        onClick={() => submitRow(confirm.id, confirm.intent)}
                        disabled={busy}
                        className={cx(
                          "inline-flex min-h-14 items-center px-4 font-sans-ar text-label font-semibold text-paper disabled:opacity-60",
                          confirm.intent === "deactivate"
                            ? "border border-stock-out bg-stock-out"
                            : "border border-brand-700 bg-brand-700",
                        )}
                      >
                        {accountsStrings.confirm}
                      </button>
                      <button
                        type="button"
                        onClick={() => setConfirm(null)}
                        disabled={busy}
                        className="inline-flex min-h-14 items-center border border-frame px-4 font-sans-ar text-label font-semibold text-ink-muted hover:border-brand-500"
                      >
                        {accountsStrings.cancel}
                      </button>
                    </div>
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
