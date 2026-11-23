import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import type { BackupStatusPayload } from "./lib/admin-types";
import { BackupView } from "./routes/backups";

/**
 * Story 4.3 — the owner's backup status screen.
 *
 * Four plain Arabic answers: last successful backup, next run, last restore
 * test, and failures. No developer vocabulary, no raw status codes.
 */

const payload: BackupStatusPayload = {
  generatedAt: "2026-11-23T10:00:00+00:00",
  nextScheduledAt: "2026-11-24T01:30:00+00:00",
  backupCount: 7,
  totalBytes: 52_428_800,
  retention: { localDays: 7, offsiteDays: 30 },
  lastBackup: {
    at: "2026-11-23T01:30:00+00:00",
    ok: true,
    artifact: "backup-20261123T013000Z.tar.gz",
    sizeBytes: 7_340_032,
    counts: { books: 50, authors: 14, categories: 12, editions: 61 },
  },
  lastFailure: null,
  lastRestoreTest: {
    at: "2026-11-22T02:00:00+00:00",
    ok: true,
    counts: { books: 50, authors: 14, categories: 12, editions: 61 },
    sampleSize: 5,
    readable: 5,
    messageAr: null,
  },
  lastOffsiteSync: {
    at: "2026-11-23T01:32:00+00:00",
    ok: true,
    messageAr: null,
  },
};

describe("admin backup status surface", () => {
  it("answers the owner's four questions in Arabic", () => {
    const html = renderToStaticMarkup(<BackupView payload={payload} />);

    expect(html).toContain("النسخ الاحتياطي");
    expect(html).toContain("آخر نسخة ناجحة");
    expect(html).toContain("التشغيل القادم");
    expect(html).toContain("آخر اختبار استعادة");
    expect(html).toContain("نجح اختبار الاستعادة");
    expect(html).toContain("50");
    expect(html).toContain("7");
  });

  it("shows an honest empty state before the first backup", () => {
    const html = renderToStaticMarkup(
      <BackupView
        payload={{
          ...payload,
          backupCount: 0,
          totalBytes: 0,
          lastBackup: null,
          lastRestoreTest: null,
          lastOffsiteSync: null,
        }}
      />,
    );

    expect(html).toContain("لا نسخة احتياطية بعد");
    expect(html).toContain("لم يُجرَّ اختبار الاستعادة بعد");
  });

  it("surfaces a failure in plain Arabic, never a status code", () => {
    const html = renderToStaticMarkup(
      <BackupView
        payload={{
          ...payload,
          lastFailure: {
            at: "2026-11-23T01:30:00+00:00",
            code: "backup_failed",
            messageAr:
              "تعذّر إنشاء النسخة الاحتياطية. تحقّق من مساحة القرص ثم أعد المحاولة.",
          },
        }}
      />,
    );

    expect(html).toContain("تعذّر إنشاء النسخة الاحتياطية");
    expect(html).not.toContain("backup_failed");
  });

  it("reports a failed restore test distinctly from a failed backup", () => {
    const html = renderToStaticMarkup(
      <BackupView
        payload={{
          ...payload,
          lastRestoreTest: {
            ...payload.lastRestoreTest!,
            ok: false,
            readable: 3,
            messageAr: "فشل اختبار الاستعادة. النسخة الأخيرة غير سليمة.",
          },
        }}
      />,
    );

    expect(html).toContain("فشل اختبار الاستعادة");
    expect(html).toContain("3");
  });
});
