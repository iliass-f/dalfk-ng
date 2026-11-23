# Cutover runbook — Dar Al Afak relaunch (Story 3.4 / Story 4.6)

One command sequence, nine checkpoints, evidence for the R1 gate. The script
halts at the first failed checkpoint, releases the admin freeze, and keeps the
state visible. Re-run any checkpoint without repeating the whole night.

## العربية

### قبل البدء
- خذ تصدير Search Console من الموقع القديم واحفظه (`baseline.csv`).
- انسخ قاعدة البيانات والوسائط احتياطيًا.
- أبلغ الفريق أن الإدارة ستكون مجمّدة أثناء الترحيل.

### التنفيذ
```bash
./deploy/scripts/cutover.sh run
./deploy/scripts/cutover.sh status
```

الخطوات: أساس Search Console ← تجميد الإدارة ← الترحيلات ← الاستيراد النهائي
← ترحيل الوسائط ← توليد خريطة 301 والتحقق منها وتفعيلها ← تأكيد تحويل DNS
← زحف ما بعد التحويل ← فك التجميد.

لإعادة خطوة واحدة:
```bash
./deploy/scripts/cutover.sh step import
```

### عند الفشل
يتوقف السكربت عند الخطوة الفاشلة، تُسجَّل `failed` في `status`، ويُفكّ تجميد
الإدارة تلقائيًا حتى يبقى المتجر قابلًا للعمل. أصلح السبب ثم أعد تشغيل الخطوة
نفسها؛ الخطوات السابقة لا تُعاد.

### الدليل
كل تشغيل يكتب حزمة في `deploy/cutover-evidence/<UTC>/`: تقرير الاستيراد،
تقرير الوسائط، تقرير 301، تقرير الزحف، وملخص الحالة. أرفقها ببوابة Epic 4.

## English

### Before starting
- Capture the Search Console export from the legacy site (`baseline.csv`).
- Back up the database and media volumes.
- Tell the team the admin will be frozen during the cutover.

### Run it
```bash
./deploy/scripts/cutover.sh run
./deploy/scripts/cutover.sh status
```

Sequence: Search Console baseline → admin freeze → migrations → final catalog
import → final media migration → 301 map generation/validation/activation →
DNS confirmation → post-cutover crawl → freeze release.

Re-run a single checkpoint with `./deploy/scripts/cutover.sh step <name>`; prior
steps are untouched.

### On failure
The script stops at the failed checkpoint, records it as `failed`, releases the
admin freeze, and leaves the evidence bundle. Fix the cause and re-run that one
step; a failure never continues silently.

### Evidence
Each run writes `deploy/cutover-evidence/<UTC>/` containing the import report,
media report, redirects report, crawl report and a `summary.json` for the Epic 4
launch checklist (reconciliation counts 3.1, media 3.2, 301 crawl 3.3).

### Rehearsal
Use `CUTOVER_MODE=host` with a rehearsal database/media directory and the same
dump; all steps including import, 301 activation and crawl run end-to-end. Only
the real DNS flip is deferred to Epic 4. See
`deploy/scripts/cutover-checklist.md` for the exact environment block.
