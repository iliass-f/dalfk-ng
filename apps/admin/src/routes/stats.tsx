import { redirect, useLoaderData } from "react-router";

import { ApiError, apiFetch } from "../lib/api";
import type { AdminStatsPayload, StatsEventRow } from "../lib/admin-types";
import { eventLabel, statsStrings } from "../strings";
import { ErrorPanel } from "./root";

/**
 * Story 4.2 — the admin stats surface.
 *
 * A calm record, not a dashboard: counts by event from the shop's own
 * `analytics_events` / `change_log` tables, read server-side. No third-party
 * tracker is involved, and the surface is ready for later epics' events
 * without a schema or UI change.
 */
export async function statsLoader() {
  try {
    return await apiFetch<AdminStatsPayload>("/api/admin/stats");
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      throw redirect("/login");
    }
    throw error;
  }
}

function formatWhen(value: string | null): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return new Intl.DateTimeFormat("ar-MA", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

function EventTable({
  rows,
  empty,
}: {
  rows: StatsEventRow[];
  empty: string;
}) {
  if (rows.length === 0) {
    return (
      <p role="status" className="mt-3 font-sans-ar text-body text-ink-muted">
        {empty}
      </p>
    );
  }

  return (
    <div className="mt-3 overflow-x-auto border border-frame">
      <table className="w-full border-collapse text-start font-sans-ar text-body">
        <thead>
          <tr className="bg-paper-tint text-ink-muted">
            <th scope="col" className="px-3 py-2 text-start font-semibold">
              {statsStrings.eventHeader}
            </th>
            <th scope="col" className="px-3 py-2 text-start font-semibold">
              {statsStrings.countHeader}
            </th>
            <th scope="col" className="px-3 py-2 text-start font-semibold">
              {statsStrings.lastHeader}
            </th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.event} className="border-t border-frame">
              <td className="px-3 py-2 text-ink">{eventLabel(row.event)}</td>
              <td className="px-3 py-2 font-semibold text-ink">{row.count}</td>
              <td className="px-3 py-2 text-ink-muted">
                {formatWhen(row.lastAt)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function StatsView({ payload }: { payload: AdminStatsPayload }) {
  return (
    <section className="mx-auto max-w-4xl" aria-labelledby="stats-title">
      <h1
        id="stats-title"
        className="font-naskh text-h1 font-bold text-brand-900"
      >
        {statsStrings.title}
      </h1>
      <p className="mt-1 font-sans-ar text-body text-ink-muted">
        {statsStrings.intro}
      </p>
      <p className="mt-1 font-sans-ar text-meta text-ink-faint">
        {statsStrings.generatedAt} {formatWhen(payload.generatedAt)}
      </p>

      <section className="mt-8" aria-labelledby="stats-analytics-title">
        <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-frame pb-2">
          <h2
            id="stats-analytics-title"
            className="font-naskh text-h2 font-bold text-brand-900"
          >
            {statsStrings.analyticsTitle}
          </h2>
          <p className="font-sans-ar text-meta text-ink-muted">
            {statsStrings.total(payload.analytics.total)}
          </p>
        </div>
        <EventTable
          rows={payload.analytics.events}
          empty={statsStrings.emptyAnalytics}
        />
      </section>

      <section className="mt-8" aria-labelledby="stats-catalog-title">
        <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-frame pb-2">
          <h2
            id="stats-catalog-title"
            className="font-naskh text-h2 font-bold text-brand-900"
          >
            {statsStrings.catalogTitle}
          </h2>
          <p className="font-sans-ar text-meta text-ink-muted">
            {statsStrings.total(payload.catalog.total)}
          </p>
        </div>
        <EventTable
          rows={payload.catalog.events}
          empty={statsStrings.emptyCatalog}
        />
      </section>
    </section>
  );
}

export default function StatsRoute() {
  const payload = useLoaderData<typeof statsLoader>();
  return <StatsView payload={payload} />;
}

export function StatsRouteBoundary() {
  return (
    <section>
      <ErrorPanel />
    </section>
  );
}

export function StatsHydrateFallback() {
  return (
    <div className="mx-auto w-full max-w-4xl px-4 py-6" aria-busy="true">
      <p role="status" className="sr-only">
        {statsStrings.loading}
      </p>
      <div className="h-8 w-48 bg-paper-tint" />
      <div className="mt-4 h-14 w-full bg-paper-tint" />
      <div className="mt-6 h-24 w-full border border-frame bg-paper-tint" />
    </div>
  );
}
