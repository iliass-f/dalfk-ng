# دورة حياة بيانات العميل — Customer Data Lifecycle Runbook

Story 5.9 / NFR-17 / Law 09-08 / DR-3. **بالعربية:** تحتفظ الدار بالحد الأدنى:
اسم، هاتف، مدينة، ملاحظة — لا حساب ولا بطاقة ولا تاريخ ميلاد. كل بيانات
شخصية قابلة للحذف بفعل واحد من بطاقة الطلب، وتُختزل تلقائيًا إلى إحصاءات بيع
مجهولة بعد 24 شهرًا من إتمام الطلب. النسخ الاحتياطية لا تُستعلم أبدًا كسجلات
عملاء؛ الحذف ينتشر مع تقادم كل نسخة حتى تخرج من نافذة الاحتفاظ.

**English:** minimal by construction; one staff action deletes; a daily job
anonymizes completed orders older than 24 months; backups propagate deletions
as they rotate out and are never queried as customer records.

## What is stored (ما يُحفظ)

| Field | Purpose | Deleted on request | After 24 months |
| --- | --- | --- | --- |
| `name` | who to call / label the parcel | cleared | cleared |
| `phone` | recognition + callback (the only identity) | cleared | cleared |
| `city` | delivery / packing | cleared | cleared |
| `note` | preparation detail | cleared | cleared |
| `line_items`, `total_centimes` | the sale | kept | kept (anonymous) |
| `state`, timestamps, `source` | operations history | kept | kept (anonymous) |

No payment data, no account, no email address is stored on an order.

## 1. Deletion on request — one action (طلب الحذف)

On `/admin/orders`, open the customer's card and use **«احذف بيانات العميل»** →
**«احذف البيانات نهائيًا»**. This is the NFR-17 one-action path:

- the live row's `name`, `phone`, `city`, `note` become empty and
  `anonymized_at` is stamped, immediately and in one transaction;
- a `customer_data_deleted` history row names the acting staff member — never
  the customer;
- the order, its lines, total and state remain as anonymous sales history;
- the card renders «بيانات العميل محذوفة» with no call/WhatsApp links.

Verify by database inspection (the NFR-17 test does exactly this):

```bash
docker compose -f /srv/dalfk/compose.yaml exec -T app \
  python -c "from app.db import session_scope_for; from app.models.order import Order; \
from app.config import get_settings; s=session_scope_for(get_settings()); \
o=s.get(Order, 123); print(o.name, o.phone, o.city, o.note, o.anonymized_at)"
```

## 2. Access & rectification — the same card (الاطلاع والتصحيح)

- **Access:** the card shows the four fields; use **«انسخ بيانات العميل»** to
  copy them for a written reply. No developer, no SQL, no export.
- **Rectification:** **«صحّح بيانات العميل»** edits name, phone, city and note
  and saves with the acting account recorded in `change_log`
  (`customer_data_corrected`). A reachable Moroccan/GCC phone is required.
  Correcting a previously deleted order re-enters the identity the customer
  provided and clears the anonymization mark.

## 3. The automatic schedule (الجدولة التلقائية)

A daily APScheduler job runs at **03:15 Africa/Casablanca** (after the 02:30
backup). It anonymizes orders whose state is **تم / ملغى** and whose last
update is older than **24 months** (calendar arithmetic, not 730 days). Open
orders are never touched — the shop still needs them.

- Each run writes one `order_anonymized` history row per order
  (`reason: retention`); a re-run is a no-op.
- Settings (`DALFK_*`): `ORDER_ANONYMIZATION_ENABLED=true`,
  `ORDER_ANONYMIZATION_AFTER_MONTHS=24`, `ORDER_ANONYMIZATION_HOUR=3`,
  `ORDER_ANONYMIZATION_MINUTE=15`.
- The app logs `anonymized N order(s) past the retention window` when it acts.

## 4. Backups: deletion propagates by rotation (النسخ الاحتياطية)

Backups are **never queried as customer records** (DR-3) and are never edited
in place. The archive rotation is the propagation mechanism:

| Copy | Retention window | Deletion propagation |
| --- | --- | --- |
| Local archives (`/srv/dalfk/backups`) | **7 days** (`DALFK_BACKUP_LOCAL_RETENTION_DAYS`) | each daily run rotates the oldest archive out after 7 days |
| OneDrive off-site copy | **30 days** (`DALFK_BACKUP_OFFSITE_RETENTION_DAYS`) | `rclone delete --min-age 30d` ages each copy out within 30 days |

So a deletion made on day 0 disappears from every backup within 30 days at
most; the 24-month anonymization is already reflected in every backup taken
after the job runs. Restore treats the archive as a database, never as a way to
look a customer up.

## 5. The retention schedule at a glance (الجدول الكامل)

| Data | Where | Kept for | Then |
| --- | --- | --- | --- |
| Customer identifiers (name, phone, city, note) | live `orders` row | until fulfilled **and 24 months**, or until a deletion request | cleared; `anonymized_at` stamped |
| Order lines, totals, states, sources | live `orders` row | indefinitely | anonymous sales history |
| Local backups | droplet disk | 7 days | rotated out and deleted |
| Off-site backups | OneDrive | 30 days | `rclone delete --min-age 30d` |
| Analytics events | `analytics_events` | append-only, no PII (event names, paths, channel) | — |
| Catalog change log | `change_log` | append-only, order ids only, no customer fields | — |

## 6. When something looks wrong (عند الشك)

| Symptom | First move |
| --- | --- |
| A card still shows a name after deletion | reload `/admin/orders`; if it persists, inspect the row with the command above and check `change_log` for `customer_data_deleted` |
| The nightly job did not run | check the app logs at 03:15; confirm `DALFK_ORDER_ANONYMIZATION_ENABLED=true` and the scheduler started |
| An old completed order still has identifiers | confirm its state is تم/ملغى and its last update is past 24 months; open orders are deliberately skipped |
| A deleted customer wants their order honoured | re-enter the identifiers via «صحّح بيانات العميل» when they contact you — that is their rectification |
| A backup contains a deleted customer | it will age out within 7 days locally / 30 days off-site; do not query backups as records |

## 7. Evidence (الدليل)

- `server/tests/test_customer_data.py` inspects the live row after deletion,
  proves the 24-month boundary, the scheduler wiring and the runbook contract.
- `docs/runbooks/r2-launch-checklist.md` carries the data-lifecycle gate for R2.
