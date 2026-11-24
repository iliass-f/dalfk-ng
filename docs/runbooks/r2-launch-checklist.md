# قائمة إطلاق R2 — R2 Launch Checklist

Epic 5 / R2 gates. **بالعربية:** لا يُطلق الإصدار الثاني إلا بعد إتمام هذه
القائمة. بوابة CNDP ليست بندًا شكليًا: هي أول لحظة تجمع فيها الدار بيانات
شخصية (اسم، هاتف، مدينة، ملاحظة)، ولا تُفتح السلة للعامة قبل التصريح المسبق.

**English:** R2 ships only when every row below is checked. The CNDP prior
declaration is a **hard gate before the flip** — checkout is the point
personal-data collection begins (DR-3). The parrot measurement and the
accessibility/device evidence attach beside it (Story 5.10 compiles the
evidence bundle).

## Gates (البوابات)

| # | Gate | Owner | Evidence | Done |
| --- | --- | --- | --- | --- |
| 1 | **CNDP prior declaration** filed and confirmed **before the flip** — the legal basis for collecting name/phone/city/note at checkout | Owner | declaration reference + date | ☐ |
| 2 | Checkout web order lands in the Ledger with `source=web` and the server-computed total; the customer sees the DR-4 promise | Dev / owner | one real test order (screenshot + ledger row) | ☐ |
| 3 | WhatsApp prefilled path opens with the cart and its computed total; the staff-entered order appears as `source=WhatsApp` | Staff | one phone screenshot | ☐ |
| 4 | Honeypot discards a filled field; the 10-orders/min/IP window answers a graceful Arabic 429 | Dev | automated suites (`tests/test_public_orders.py`) + a manual curl | ☐ |
| 5 | Parrot: ten consecutive test orders reach sound, push and email within **60 seconds** (NFR-11) | Staff | the ten-row table in `docs/runbooks/order-notifications.md` | ☐ |
| 6 | a11y gate: axe-core zero critical violations on `/checkout` and `/admin/orders`; the manual Arabic screen-reader pass recorded (NFR-14) | Dev / owner | Story 5.10 evidence bundle | ☐ |
| 7 | Three reference devices on throttle-3G complete the checkout journey (2016-era Android, modern Android, recent iPhone) (NFR-15) | Owner | device notes + screenshots | ☐ |
| 8 | Reflow / 200% zoom / forced-colors hold on the checkout form and the Ledger (UX-DR19) | Dev | Story 5.10 evidence | ☐ |
| 9 | **Tap-to-act verified on the shop's Android tablet (FR-22):** the Order Card's phone link opens the dialer (`tel:`); the WhatsApp link opens `wa.me` with the customer number preloaded | Staff | tablet screenshots (both intents) | ☐ |
| 10 | **Packing slip on the shop's actual printer (FR-24):** a mixed-quantity order prints legibly — lines, quantities, city/note, computed total and shop contact, with page chrome dropped | Staff | printed sheet + photo | ☐ |
| 11 | **Customer data lifecycle (NFR-17):** on-request deletion clears the live row's identifiers; the 24-month anonymization job is scheduled; the lifecycle runbook (retention + backup propagation) is attached | Dev / owner | `tests/test_customer_data.py` + `docs/runbooks/customer-data-lifecycle.md` | ☐ |
| 12 | **R2 accessibility & device gates (NFR-14/NFR-15, Story 5.10):** axe-core zero criticals on checkout, the Gulf page and the Ledger; the Arabic VoiceOver/TalkBack passes on checkout and the Ledger; the keyboard/focus/first-error pass; the three reference devices on throttled 3G; 320px/200%/forced-colors — attach the evidence bundle beside the CNDP declaration and the 10/60 parrot table | Dev / owner | `docs/accessibility-release-checklist.md` + the Playwright run | ☐ |

## Hard stops (توقّفات إلزامية)

- **No CNDP declaration → no R2 flip.** The cart and checkout stay behind the
  gate; the R1 catalog (phone/WhatsApp only) keeps serving.
- A failed parrot measurement, a critical axe violation, or a broken checkout on
  any reference device blocks the flip until fixed and re-measured.

## The flip (التبديل)

1. Confirm gates 1–12 and attach the evidence bundle to the R1→R2 decision record.
   R2 does not ship without this bundle.
2. Deploy the release; verify `/checkout` is prerendered, carries
   `robots: noindex`, and never appears in `sitemap.xml`.
3. Place one order from the shop phone (web) and one from WhatsApp; confirm the
   Ledger, the parrot (sound/push/email), and the confirmation promise.
4. Record the date, the deploy SHA and the tester names below.

| Date | Deploy SHA | CNDP ref. | Parrot 10/60 | axe/a11y bundle | Devices | Signed by |
| --- | --- | --- | --- | --- | --- | --- |
| _YYYY-MM-DD_ | _sha_ | _reference_ | ✅ / ❌ | ✅ / ❌ | ✅ / ❌ | _names_ |
