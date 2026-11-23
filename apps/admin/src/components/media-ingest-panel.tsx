import { useCallback, useEffect, useState } from "react";
import type { ChangeEvent, DragEvent } from "react";
import { useNavigate } from "react-router";

import { cx } from "@dalfk/ui";

import { ApiError, apiFetch } from "../lib/api";
import type {
  EditionMediaPayload,
  IngestJob,
  IngestStatusKey,
  MediaKindKey,
} from "../lib/admin-types";
import { mediaStrings } from "../strings";

const KIND_LABELS: Record<MediaKindKey, string> = {
  cover_front: mediaStrings.jobFront,
  cover_back: mediaStrings.jobBack,
  summary: mediaStrings.jobSummary,
};

const STATUS_LABELS: Record<IngestStatusKey, string> = {
  pending: mediaStrings.processing,
  processing: mediaStrings.processing,
  done: mediaStrings.done,
  failed: mediaStrings.failed,
};

const STATUS_TONES: Record<IngestStatusKey, string> = {
  pending: "border-ink-faint text-ink-muted",
  processing: "border-brand-700 bg-brand-50 text-brand-900",
  done: "border-stock-available text-stock-available",
  failed: "border-stock-out text-stock-out",
};

const buttonClass =
  "inline-flex min-h-14 items-center justify-center border border-brand-700 bg-paper px-4 font-sans-ar text-label font-semibold text-brand-700 hover:bg-brand-50 disabled:opacity-60";
const captureClass =
  "inline-flex min-h-14 cursor-pointer items-center justify-center border border-brand-700 bg-brand-700 px-4 font-sans-ar text-label font-semibold text-paper hover:bg-brand-900 focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-focus aria-disabled:opacity-60";

function JobChip({ status }: { status: IngestStatusKey }) {
  return (
    <span
      role="status"
      className={cx(
        "inline-flex min-h-8 items-center border px-2 font-sans-ar text-label font-semibold",
        STATUS_TONES[status],
      )}
    >
      {STATUS_LABELS[status]}
    </span>
  );
}

function JobFailure({
  job,
  retrying,
  onRetry,
}: {
  job: IngestJob;
  retrying: number | null;
  onRetry: (jobId: number) => void;
}) {
  if (job.status !== "failed") return null;
  return (
    <div className="mt-2 border border-stock-out p-3" role="alert">
      {job.error ? (
        <>
          <p className="font-sans-ar text-meta text-stock-out">
            <strong>{mediaStrings.cause}</strong> {job.error.cause_ar}
          </p>
          <p className="mt-1 font-sans-ar text-meta text-stock-out">
            <strong>{mediaStrings.nextStep}</strong> {job.error.next_step_ar}
          </p>
        </>
      ) : (
        <p className="font-sans-ar text-meta text-stock-out">
          {mediaStrings.failed}
        </p>
      )}
      {job.can_retry ? (
        <button
          type="button"
          onClick={() => onRetry(job.id)}
          disabled={retrying !== null}
          aria-busy={retrying === job.id}
          className={cx(buttonClass, "mt-2 border-stock-out text-stock-out hover:bg-paper")}
        >
          {retrying === job.id ? mediaStrings.retrying : mediaStrings.retry}
        </button>
      ) : (
        <p className="mt-2 font-sans-ar text-meta text-ink-muted">
          {mediaStrings.retryExhausted}
        </p>
      )}
    </div>
  );
}

function WatermarkBadge({ verified }: { verified: boolean }) {
  if (!verified) return null;
  return (
    <span className="inline-flex min-h-8 items-center border border-stock-available px-2 font-sans-ar text-label font-semibold text-stock-available">
      {mediaStrings.watermarkVerified}
    </span>
  );
}

function JacketSlot({
  kind,
  label,
  captureLabel,
  replaceLabel,
  url,
  job,
  uploading,
  onPick,
}: {
  kind: MediaKindKey;
  label: string;
  captureLabel: string;
  replaceLabel: string;
  url: string | null;
  job?: IngestJob;
  uploading: MediaKindKey | null;
  onPick: (event: ChangeEvent<HTMLInputElement>) => void;
}) {
  return (
    <div className="flex flex-col gap-2 border border-frame p-3">
      <p className="font-sans-ar text-label font-semibold text-ink">{label}</p>
      <div className="aspect-[2/3] w-full max-w-40 overflow-hidden bg-paper-tint">
        {url ? (
          <img
            src={url}
            alt={label}
            className="size-full object-cover"
            loading="lazy"
            decoding="async"
          />
        ) : (
          <div className="flex size-full items-center justify-center px-2 text-center font-sans-ar text-meta text-ink-muted">
            {mediaStrings.noImage}
          </div>
        )}
      </div>

      <label
        aria-disabled={uploading !== null}
        className={cx(captureClass, uploading !== null && "opacity-60")}
      >
        {uploading === kind
          ? mediaStrings.uploading
          : url
            ? replaceLabel
            : captureLabel}
        <input
          type="file"
          accept="image/jpeg,image/png,image/webp"
          capture="environment"
          className="sr-only"
          disabled={uploading !== null}
          onChange={onPick}
        />
      </label>

      {job && (
        <div className="flex flex-wrap items-center gap-2">
          <JobChip status={job.status} />
          <WatermarkBadge verified={job.watermark_verified} />
        </div>
      )}
    </div>
  );
}

export interface MediaIngestPanelProps {
  editionId: number;
}

/**
 * The Scanner Bridge (Story 2.5): two phone-camera jacket slots and the
 * summary drop-zone. Uploads only enqueue an `ingest_jobs` row; the panel polls
 * while work is active and shows the already-watermarked asset before publish
 * (FR-10). Rejections render the pipeline's Arabic cause + next step.
 */
export function MediaIngestPanel({ editionId }: MediaIngestPanelProps) {
  const navigate = useNavigate();
  const [payload, setPayload] = useState<EditionMediaPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState<MediaKindKey | null>(null);
  const [retrying, setRetrying] = useState<number | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);

  const refresh = useCallback(async () => {
    try {
      const next = await apiFetch<EditionMediaPayload>(
        `/api/admin/editions/${editionId}/media`,
      );
      setPayload(next);
    } catch (caught) {
      if (caught instanceof ApiError && caught.status === 401) {
        navigate("/login");
        return;
      }
      setError(
        caught instanceof ApiError
          ? caught
          : new ApiError(mediaStrings.genericError, "unknown", 0),
      );
    } finally {
      setLoading(false);
    }
  }, [editionId, navigate]);

  useEffect(() => {
    // Initial load; a new edition remounts the panel (parent key), so state
    // starts clean without a synchronous reset inside the effect.
    void refresh();
  }, [refresh]);

  const active =
    payload?.jobs.some(
      (job) => job.status === "pending" || job.status === "processing",
    ) ?? false;

  // Poll only while the pipeline has work; idle screens make no requests.
  useEffect(() => {
    if (!active) return;
    const timer = window.setInterval(() => {
      void refresh();
    }, 2500);
    return () => window.clearInterval(timer);
  }, [active, refresh]);

  async function upload(kind: MediaKindKey, file: File) {
    setUploading(kind);
    setError(null);
    setNotice(null);
    const form = new FormData();
    form.append("file", file);
    try {
      await apiFetch(`/api/admin/editions/${editionId}/media/${kind}`, {
        method: "POST",
        body: form,
      });
      setNotice(mediaStrings.queued);
      await refresh();
    } catch (caught) {
      if (caught instanceof ApiError && caught.status === 401) {
        navigate("/login");
        return;
      }
      setError(
        caught instanceof ApiError
          ? caught
          : new ApiError(mediaStrings.genericError, "unknown", 0),
      );
    } finally {
      setUploading(null);
    }
  }

  async function retry(jobId: number) {
    setRetrying(jobId);
    setError(null);
    try {
      await apiFetch(`/api/admin/ingest/jobs/${jobId}/retry`, {
        method: "POST",
      });
      setNotice(mediaStrings.retryQueued);
      await refresh();
    } catch (caught) {
      if (caught instanceof ApiError && caught.status === 401) {
        navigate("/login");
        return;
      }
      setError(
        caught instanceof ApiError
          ? caught
          : new ApiError(mediaStrings.genericError, "unknown", 0),
      );
    } finally {
      setRetrying(null);
    }
  }

  function pickerFor(kind: MediaKindKey) {
    return (event: ChangeEvent<HTMLInputElement>) => {
      const file = event.target.files?.[0];
      // Reset so choosing the same file again after a rejection still fires.
      event.target.value = "";
      if (file) void upload(kind, file);
    };
  }

  function onDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragging(false);
    if (uploading !== null) return;
    const file = event.dataTransfer.files?.[0];
    if (file) void upload("summary", file);
  }

  const latest = (kind: MediaKindKey) =>
    payload?.jobs.find((job) => job.media_kind === kind);

  if (loading) {
    return (
      <section className="mt-8 border border-frame p-4 md:p-6" aria-busy="true">
        <h2 className="font-naskh text-h3 font-bold text-brand-900">
          {mediaStrings.section}
        </h2>
        <p role="status" className="mt-2 font-sans-ar text-body text-ink-muted">
          {mediaStrings.loading}
        </p>
      </section>
    );
  }

  return (
    <section className="mt-8 border border-frame p-4 md:p-6">
      <h2 className="font-naskh text-h3 font-bold text-brand-900">
        {mediaStrings.section}
      </h2>
      <p className="mt-1 font-sans-ar text-body text-ink-muted">
        {mediaStrings.intro}
      </p>

      {error && (
        <div
          role="alert"
          className="mt-4 border border-stock-out p-3 font-sans-ar text-meta text-stock-out"
        >
          <p>{error.message}</p>
          {error.causeAr && (
            <p className="mt-1">
              <strong>{mediaStrings.cause}</strong> {error.causeAr}
            </p>
          )}
          {error.nextStepAr && (
            <p className="mt-1">
              <strong>{mediaStrings.nextStep}</strong> {error.nextStepAr}
            </p>
          )}
          <button
            type="button"
            onClick={() => void refresh()}
            className={cx(buttonClass, "mt-2 border-stock-out text-stock-out")}
          >
            {mediaStrings.reload}
          </button>
        </div>
      )}

      {notice && !error && (
        <p
          role="status"
          aria-live="polite"
          className="mt-4 font-sans-ar text-meta text-stock-available"
        >
          {notice}
        </p>
      )}

      <div className="mt-4 grid gap-4 sm:grid-cols-2">
        <JacketSlot
          kind="cover_front"
          label={mediaStrings.front}
          captureLabel={mediaStrings.captureFront}
          replaceLabel={mediaStrings.replaceFront}
          url={payload?.media.coverFront ?? null}
          job={latest("cover_front")}
          uploading={uploading}
          onPick={pickerFor("cover_front")}
        />
        <JacketSlot
          kind="cover_back"
          label={mediaStrings.back}
          captureLabel={mediaStrings.captureBack}
          replaceLabel={mediaStrings.replaceBack}
          url={payload?.media.coverBack ?? null}
          job={latest("cover_back")}
          uploading={uploading}
          onPick={pickerFor("cover_back")}
        />
      </div>

      <div
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={cx(
          "mt-4 border-2 border-dashed p-4",
          dragging ? "border-brand-700 bg-brand-50" : "border-frame bg-paper",
        )}
      >
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="font-naskh text-h3 font-bold text-ink">
              {mediaStrings.dropTitle}
            </p>
            <p className="mt-1 font-sans-ar text-meta text-ink-muted">
              {mediaStrings.dropHint}
            </p>
          </div>
          <label className={buttonClass}>
            {payload?.media.summary
              ? mediaStrings.replacePdf
              : mediaStrings.choosePdf}
            <input
              type="file"
              accept="application/pdf"
              className="sr-only"
              disabled={uploading !== null}
              onChange={pickerFor("summary")}
            />
          </label>
        </div>

        {latest("summary") && (
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <JobChip status={latest("summary")!.status} />
            <WatermarkBadge
              verified={latest("summary")!.watermark_verified}
            />
          </div>
        )}
        {latest("summary") && latest("summary")!.status === "processing" && (
          <p className="mt-2 font-sans-ar text-meta text-ink-muted">
            {mediaStrings.watermarkPending}
          </p>
        )}
        {uploading === "summary" && (
          <p role="status" className="mt-2 font-sans-ar text-meta text-ink-muted">
            {mediaStrings.uploading}
          </p>
        )}

        {payload?.media.summary ? (
          <div className="mt-3">
            <iframe
              title={mediaStrings.previewSummary}
              src={payload.media.summary}
              className="h-96 w-full border border-frame bg-paper"
            />
            <a
              href={payload.media.summary}
              target="_blank"
              rel="noreferrer"
              className="mt-2 inline-flex min-h-14 items-center font-sans-ar text-label text-brand-700 underline underline-offset-2"
            >
              {mediaStrings.openPreview}
            </a>
          </div>
        ) : (
          <p className="mt-2 font-sans-ar text-meta text-ink-muted">
            {mediaStrings.noSummary}
          </p>
        )}
      </div>

      <section aria-labelledby="ingest-jobs-title" className="mt-6">
        <h3
          id="ingest-jobs-title"
          className="font-naskh text-h3 font-bold text-brand-900"
        >
          {mediaStrings.jobsTitle}
        </h3>
        {payload && payload.jobs.length > 0 ? (
          <ul className="mt-2">
            {payload.jobs.map((job) => (
              <li
                key={job.id}
                className="grid gap-1 border-b border-frame py-3 md:grid-cols-[9rem_8rem_10rem_minmax(0,1fr)] md:items-start md:gap-3"
              >
                <span className="font-sans-ar text-meta text-ink">
                  {KIND_LABELS[job.media_kind]}
                </span>
                <JobChip status={job.status} />
                <span className="font-sans-ar text-meta text-ink-muted">
                  {mediaStrings.attempts(job.attempts, job.max_attempts)}
                </span>
                <div>
                  {job.status === "done" && (
                    <WatermarkBadge verified={job.watermark_verified} />
                  )}
                  <JobFailure
                    job={job}
                    retrying={retrying}
                    onRetry={retry}
                  />
                </div>
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-2 font-sans-ar text-meta text-ink-muted">
            {mediaStrings.emptyJobs}
          </p>
        )}
      </section>
    </section>
  );
}
