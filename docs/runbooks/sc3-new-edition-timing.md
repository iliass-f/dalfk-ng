# SC-3 — New-edition timing protocol (Story 2.5 / NFR-12)

SC-3 requires a complete new edition — clone, capture, ingest, review, publish —
in **under 5 minutes** for every trial, with **zero developer steps**, measured
on the shop's own devices. This page is the blank evidence record for R1
sign-off. It is completed by hand during the acceptance pass; the automated
tests prove the machinery, a human proves the time.

## Protocol

- **Participants:** every staff member who publishes editions (Chafika and
  Mohcine at minimum).
- **Trials:** 3 real editions per participant, in sequence, using the office
  phone for jacket capture and the counter tablet/desktop for the rest.
- **Start:** the moment the participant opens the admin and begins from an
  existing published book.
- **Stop:** the moment the public book page confirms the new edition after its
  rebuild (or the admin shows the publish confirmation and the rebuild note).
- **No developer steps:** no shell command, database query, file copy, or code
  edit. If one is needed, the trial fails and the gap is written down.

## Trial checklist

| # | Step | Where | Done |
|---|------|-------|------|
| 1 | «نسخة جديدة» on a published edition | Book editor → Publication | ☐ |
| 2 | Confirm the draft carries authors, category, price, dimensions | Book editor | ☐ |
| 3 | «صوّر الغلاف الأمامي» — point, confirm | Phone camera | ☐ |
| 4 | «صوّر الغلاف الخلفي» — point, confirm | Phone camera | ☐ |
| 5 | Drop the summary scan into «أسقط مسح الملخّص هنا» | Scanner Bridge | ☐ |
| 6 | «جارٍ المعالجة…» appears, then the watermarked preview | Scanner Bridge | ☐ |
| 7 | Confirm the watermark is visible in the preview before publish | Scanner Bridge | ☐ |
| 8 | Set the honest stock state (not «غير محدّث») | Edition form | ☐ |
| 9 | Save, then «انشر الطبعة» | Book editor | ☐ |
| 10 | Public page shows the new current edition; the old page shows «غير محدّثة» + successor link (after rebuild) | Public site | ☐ |

## Evidence

Elapsed seconds are recorded from start to stop. **Pass: every row < 300 s.**

| Participant | Trial | Book / edition | Elapsed (s) | Under 5:00 | Developer steps (must be 0) | Notes |
|---|---|---|---|---|---|---|
| Chafika | 1 |  |  | ☐ | 0 |  |
| Chafika | 2 |  |  | ☐ | 0 |  |
| Chafika | 3 |  |  | ☐ | 0 |  |
| Mohcine | 1 |  |  | ☐ | 0 |  |
| Mohcine | 2 |  |  | ☐ | 0 |  |
| Mohcine | 3 |  |  | ☐ | 0 |  |

**Result:** ☐ PASS ☐ FAIL  
**Recorded by / date:**  
**Attach to:** R1 launch-checklist evidence (Story 4.6).

## Why the clock includes watermarking

The pipeline runs off the request path but the staff member is waiting for the
preview during the trial. The trial therefore measures the wait they actually
experience, not a theoretical server-side number. Story 4.1/4.5 own the
production-shape performance proof; this protocol owns the human workflow.
