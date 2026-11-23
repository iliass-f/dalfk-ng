import type { ReactNode } from "react";
import { redirect, useLoaderData } from "react-router";

import { ApiError, apiFetch } from "../lib/api";
import type { BackupStatusPayload } from "../lib/admin-types";
import { backupStrings } from "../strings";
import { ErrorPanel } from "./root";

/**
 * Story 4.3 — the owner's backup status screen.
 *
 * A calm record, not a dashboard: the last successful archive, the next run,
 * the weekly restore test and any failure — all in Arabic, all from the file
 * the host cron writes. Nothing here reads an archive at request time.
 */
export async function backupsLoader() {
  try {
    return await apiFetch<BackupStatusPayload>("/api/admin/backup-status");
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      throw redirect("/login");
    }
    throw error;
  }
}

function formatWhen(value: string | null): string {
  if (!value) return backupStrings.unknown;
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return backupStrings.unknown;
  return new Intl.DateTimeFormat("ar-MA", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

function formatBytes(bytes: number): string {
  if (bytes >= 1024 * 1024) {
    return `${(bytes / (1024 * 1024)).toFixed(1)} ميغابايت`;
  }
  if (bytes >= 1024) return `${Math.round(bytes / 1024)} كيلوبايت`;
  return `${bytes} بايت`;
}

function StatusCard({
  title,
  children,
  tone = "neutral",
}: {
  title: string;
  children: ReactNode;
  tone?: "neutral" | "ok" | "bad";
}) {
  const toneClass =
    tone === "bad"
      ? "border-stock-out text-stock-out"
      : tone === "ok"
        ? "border-brand-500 text-ink"
        : "border-frame text-ink";
  return (
    <section className="mt-4 border p-4" aria-label={title}>
      <h2 className="font-naskh text-h3 font-bold text-brand-900">{title}</h2>
      <div className={`mt-2 border-t pt-3 font-sans-ar text-body ${toneClass}`}>
        {children}
      </div>
    </section>
  );
}

export function BackupView({ payload }: { payload: BackupStatusPayload }) {
  const lastBackup = payload.lastBackup;
  const restore = payload.lastRestoreTest;
  const offsite = payload.lastOffsiteSync;

  return (
    <section className="mx-auto max-w-4xl" aria-labelledby="backups-title">
      <h1
        id="backups-title"
        className="font-naskh text-h1 font-bold text-brand-900"
      >
        {backupStrings.title}
      </h1>
      <p className="mt-1 font-sans-ar text-body text-ink-muted">
        {backupStrings.intro}
      </p>
      <p className="mt-1 font-sans-ar text-meta text-ink-faint">
        {backupStrings.generatedAt} {formatWhen(payload.generatedAt)}
      </p>

      <StatusCard
        title={backupStrings.lastBackupTitle}
        tone={lastBackup ? "ok" : "neutral"}
      >
        {lastBackup ? (
          <>
            <p>{formatWhen(lastBackup.at)}</p>
            <p className="mt-1 text-ink-muted">
              {backupStrings.backupSummary(
                formatBytes(lastBackup.sizeBytes),
                lastBackup.counts.books ?? 0,
              )}
            </p>
            <p className="mt-1 text-ink-faint">
              {backupStrings.countLine(payload.backupCount)}
            </p>
          </>
        ) : (
          <p role="status">{backupStrings.noBackup}</p>
        )}
        <p className="mt-2 text-ink-muted">{backupStrings.nextRunTitle}</p>
        <p>{backupStrings.nextRun(formatWhen(payload.nextScheduledAt))}</p>
      </StatusCard>

      <StatusCard
        title={backupStrings.restoreTitle}
        tone={restore ? (restore.ok ? "ok" : "bad") : "neutral"}
      >
        {restore ? (
          restore.ok ? (
            <p>
              {restore.messageAr ??
                backupStrings.restoreSuccess(
                  restore.counts?.books ?? 0,
                  restore.sampleSize,
                  restore.readable,
                )}
            </p>
          ) : (
            <p role="alert">
              {restore.messageAr ??
                backupStrings.restoreFailed(restore.readable, restore.sampleSize)}
            </p>
          )
        ) : (
          <p role="status">{backupStrings.noRestoreTest}</p>
        )}
        {restore ? (
          <p className="mt-1 text-ink-muted">{formatWhen(restore.at)}</p>
        ) : null}
      </StatusCard>

      <StatusCard
        title={backupStrings.offsiteTitle}
        tone={offsite ? (offsite.ok ? "ok" : "bad") : "neutral"}
      >
        {offsite ? (
          <p role={offsite.ok ? "status" : "alert"}>
            {offsite.messageAr ??
              (offsite.ok
                ? backupStrings.offsiteOk
                : backupStrings.offsiteFailed)}
          </p>
        ) : (
          <p role="status">{backupStrings.noOffsiteYet}</p>
        )}
      </StatusCard>

      <StatusCard
        title={backupStrings.failureTitle}
        tone={payload.lastFailure ? "bad" : "neutral"}
      >
        {payload.lastFailure ? (
          <>
            <p role="alert">{payload.lastFailure.messageAr}</p>
            <p className="mt-1 text-ink-muted">
              {formatWhen(payload.lastFailure.at)}
            </p>
          </>
        ) : (
          <p role="status">{backupStrings.noFailures}</p>
        )}
      </StatusCard>

      <p className="mt-6 font-sans-ar text-meta text-ink-muted">
        {backupStrings.retentionTitle}:{" "}
        {backupStrings.retention(
          payload.retention.localDays,
          payload.retention.offsiteDays,
        )}
      </p>
    </section>
  );
}

export default function BackupsRoute() {
  const payload = useLoaderData<typeof backupsLoader>();
  return <BackupView payload={payload} />;
}

export function BackupsRouteBoundary() {
  return (
    <section>
      <ErrorPanel />
    </section>
  );
}

export function BackupsHydrateFallback() {
  return (
    <div className="mx-auto w-full max-w-4xl px-4 py-6" aria-busy="true">
      <p role="status" className="sr-only">
        {backupStrings.loading}
      </p>
      <div className="h-8 w-48 bg-paper-tint" />
      <div className="mt-4 h-14 w-full bg-paper-tint" />
      <div className="mt-6 h-24 w-full border border-frame bg-paper-tint" />
    </div>
  );
}
