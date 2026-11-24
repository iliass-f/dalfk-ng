# Accessibility & Device Release Checklist (NFR-15, Stories 1.11 and 5.10)

This is the human-run half of the accessibility gates. The automated gates in
CI are blocking; this checklist is the recorded evidence for release sign-off
and must be completed on the three reference devices before either launch gate
(R1/R2).

**R2 (Story 5.10):** the same blocking gates now cover **checkout** and the
**Order Ledger**, plus the Gulf welcome mat. The five-page screen-reader letter
is home, book, author, **checkout** and the **Ledger**.

## Automated gates (CI, blocking)

| Gate | Command | Evidence |
|---|---|---|
| axe-core WCAG 2.1 AA, every public route | `pnpm --filter web test:e2e` | zero critical violations |
| axe-core `/checkout` empty and filled trays | same suite (`a11y.spec.ts`) | zero critical violations in both states |
| Fold contract at 360 / 400 / 640 / 1024 / 1280 | same suite (`fold.spec.ts`) | nine fields present, same DOM order, none covered |
| No-JS crawl of the seeded book URLs | same suite (`no-js.spec.ts`) | title, cover/placeholder, stock, edition, print date, price, authors, order path in initial HTML |
| Reflow at 320 px + forced colors (incl. `/pages/gulf` and checkout) | same suite (`reflow.spec.ts`) | no horizontal scroll; stock/edition/price remain textual; checkout labels survive forced colors |
| Keyboard pass, checkout (`checkout-keyboard.spec.ts`) | same suite | RTL tab order, visible focus ring, first-error focus |
| Cart-sheet focus restoration | same suite (`cart.spec.ts`) | Escape returns focus to the header trigger |
| Hydration smoke | same suite (`hydration.spec.ts`) | client loader and route modules come alive after paint |
| Lighthouse mobile ≥ 90, LCP ≤ 2.5 s, ≤ 1 MB | `pnpm --filter web test:lighthouse` | home, catalog, Gulf page, ten book pages |
| Fold + DOM contract in unit tests | `uv run --directory server pytest` + `pnpm --filter web test` | seed data and markup |

The Playwright suite serves `apps/web/build/client` itself. Build it first with
a seeded API (see `@AGENT.md`), then:

```bash
PLAYWRIGHT_CHROMIUM_EXECUTABLE="/Applications/Brave Browser.app/Contents/MacOS/Brave Browser" \
  pnpm --filter web test:e2e
CHROME_PATH="/Applications/Brave Browser.app/Contents/MacOS/Brave Browser" \
  pnpm --filter web test:lighthouse
```

On CI, Playwright installs Chromium and `CHROME_PATH` points Lighthouse at that
same binary.

### Latest automated run (2026-11-24, local Chromium)

- axe-core: 99 routes — the sitemap set (incl. `/pages/gulf`) plus `/checkout`
  in its empty and filled states — zero critical violations.
- Fold: 62 book fixtures × 5 viewports, all nine fields clear of the action bar.
- No-JS: 62 book pages, complete title/cover/stock/edition/print/price/authors
  and a `tel:` order path in the initial HTML.
- Reflow/forced colors: home, catalog, Gulf page, checkout (seeded tray), book,
  author at 320 px; checkout labels and the primary action survive forced
  colors; stock text survives forced colors.
- Keyboard: checkout tab order is summary link → name → phone → city → note →
  submit; the focus ring is 2px; a failed submit focuses the first invalid
  field; the cart sheet returns focus to its trigger.
- Hydration: route modules and the search client loader come alive after paint.
- Lighthouse mobile: home, catalog, Gulf page and ten book pages —
  performance 100, LCP 1.05–1.35 s, 500–560 kB compressed first view.

## Reference devices (manual pass)

Run each row on a throttled-3G profile. Record the device/OS/browser build,
date, and initials.

| Reference device | Browser | R1 sign-off | R2 checkout + Ledger |
|---|---|---|---|
| 2016-era Android (low-end) | Chrome stable | ☐ | ☐ |
| Modern Android | Chrome stable | ☐ | ☐ |
| Recent iPhone | Safari (latest) | ☐ | ☐ |
| iOS 12 reference device | Safari 12 | ☐ hydration smoke only | n/a |

### Per-device script

1. Open `/` on throttled 3G. Confirm the what's-new shelf, nav and search entry
   render before interaction; the page is complete without waiting on JS.
2. Open the ten most-visited book pages. Confirm the nine FR-2 fields are above
   the fold without scrolling.
3. Add a book to the (R2) cart, open the cart sheet, adjust quantity, reload,
   and confirm the persisted cart — hydration smoke.
4. Open the jacket viewer from the cover; swipe, pinch, close with Escape, and
   confirm focus returns to the cover and the scroll position is unchanged.
5. Open «انظر داخله» where a summary exists; confirm page 1 renders, close, and
   confirm focus/scroll restoration.
6. Submit the header search on the on-screen keyboard; confirm it expands
   full-width, the query is in the URL, and results group by legal structure.
7. Rotate to landscape and back; confirm no horizontal scrolling and no
   clipped Arabic diacritics or French words.
8. **(R2) Checkout:** with JavaScript on, add two different titles, open the
   tray, go to checkout. The summary and total sit above the four fields; the
   phone hint «06X XX XX XX» is visible; submit with an invalid phone → the
   Arabic error is beneath the field and the values remain; submit a valid
   order → «طلبك أُرسل. سنتصل بك اليوم على الرقم …» appears.
9. **(R2) Ledger:** on the shop tablet, open `/admin/orders`; register a phone
   order in ≤ 30 seconds, tap the state row through contacted → prepared →
   done, and print one packing slip.
10. **(R2) Gulf welcome mat:** open `/pages/gulf`, tap WhatsApp and email; the
    app opens with the number/mailbox ready, and `/admin/stats` shows
    `contact_tap` incrementing.

## Arabic screen-reader pass (NFR-14)

VoiceOver on iOS Safari and TalkBack on Android Chrome, at least home, book and
author pages:

- Skip link is the first stop and announces «تخطَّ إلى المحتوى».
- Book page: title, authors, edition, print date, price and attribution read in
  RTL reading order.
- StockChip announces its full state, e.g.
  «نفدت — طبعة 2024 متوفرة» — never colour alone.
- Edition Passport reads as one coherent lineage string, including the
  successor link and the dated archive line.
- Order actions announce as requests («اطلب هذا الكتاب»), never as payment.
- Header search summary announces «افتح البحث»; the field has a visible label
  (screen-reader-only on screen).
- Dialog overlays: opening moves focus inside, background is inert, Escape
  closes, and focus returns to the trigger.

| Pass | Tester | Date | Result |
|---|---|---|---|
| VoiceOver (iOS Safari) — R1 pages | | | ☐ |
| TalkBack (Android Chrome) — R1 pages | | | ☐ |
| VoiceOver — **checkout + Ledger (R2)** | | | ☐ |
| TalkBack — **checkout + Ledger (R2)** | | | ☐ |

### R2 screen-reader script (checkout and the Ledger)

**Checkout** — VoiceOver (iOS Safari) and TalkBack (Android Chrome), Arabic:

- Every field announces its visible Arabic label («الاسم الكامل», «رقم الهاتف»,
  «المدينة», «ملاحظة (اختياري)»); the phone field's live hint is announced as a
  description, not as a value.
- The running total is announced **politely and atomically** as one sentence
  («المجموع … درهم»), never read as loose numbers.
- The submit button is never announced as disabled; while sending it reads
  «جارٍ الإرسال…».
- On success, the confirmation is one `aria-atomic` promise: «طلبك أُرسل.
  سنتصل بك اليوم على الرقم …» — no payment word, no instant-fulfilment claim.
- A failed field announces its Arabic message and returns focus to the field.

**Ledger** — the same two screen readers on `/admin/orders`:

- The state row reads as a **radiogroup** with the current state pressed
  («جديد / تم التواصل / تم التجهيز / تم»), each announced with `aria-pressed`.
- The **stale flag is announced**, not merely coloured: «متأخر — طلب متأخر …
  لم يُتواصل معه منذ أكثر من أربع ساعات عمل».
- The customer's number and WhatsApp announce the action and the number
  («اتصل بالعميل على الرقم …» / «راسل العميل على واتساب على الرقم …»).
- «طباعة وصل الإرسال» names the book it prints; the customer-data tools
  announce their outcomes («احذف «…»», «صحّح بيانات العميل»).
- The cancelled state requires the reason field and announces «اذكر سبب
  الإلغاء أولًا» when missing.

## R2 keyboard pass (checkout and the Ledger)

No pointer for the whole traverse:

- **Checkout:** tab follows the RTL reading order — summary link → name →
  phone → city → note → submit; the focus ring is visible (2px ink, 2px
  offset); a failed submit scrolls to and focuses the first invalid field;
  closing the CartSheet restores focus to the header trigger; the honeypot is
  never reachable.
- **Ledger:** tab order is quick-add row → order cards → state row → customer
  tools → cancellation disclosure; the state row is a native-button
  radiogroup (no positive `tabindex`); `<details>/<summary>` disclosures open
  with Enter/Space; the packing-slip link is reachable and its route can be
  printed with the keyboard alone.

| Pass | Tester | Date | Result |
|---|---|---|---|
| Keyboard — checkout | | | ☐ |
| Keyboard — Ledger | | | ☐ |

## Reflow, zoom and forced colors

- 320 px width: home, catalog, Gulf page, book, author and **checkout** have
  no horizontal scroll.
- 200% text zoom (browser zoom): facts wrap, no mid-word truncation of French
  strings, the checkout fields and the Ledger state row remain reachable.
- Windows High Contrast / forced colors: stock state, edition badge and links
  carry labels/icons independently of hue; the checkout labels, running total
  and primary action remain textual.

| Check | Tester | Date | Result |
|---|---|---|---|
| 320 px reflow (R1 pages) | | | ☐ |
| 200% zoom (R1 + R2) | | | ☐ |
| Windows High Contrast (R1 + R2) | | | ☐ |
| 320 px reflow — checkout (R2) | | | ☐ |

## Release sign-off

- [ ] All automated gates green on the release commit.
- [ ] Device matrix complete on all reference devices (R1 and, for checkout +
      Ledger, R2).
- [ ] VoiceOver and TalkBack passes complete (R1 pages; R2 checkout + Ledger).
- [ ] Keyboard pass complete (R2 checkout + Ledger).
- [ ] Reflow/zoom/forced-colors complete.
- [ ] Evidence attached to the R1/R2 launch checklist.

### R2 evidence bundle (Story 5.10)

R2 does not ship without this bundle attached beside the CNDP prior
declaration and the ten-order parrot measurement (10/60):

- the Playwright run summary (axe routes including `/checkout` empty + filled
  and `/pages/gulf`; reflow; keyboard; cart focus restoration);
- this checklist's completed R2 rows (screen readers, keyboard, devices,
  zoom/forced colors);
- the Lighthouse capture for `/pages/gulf` and checkout.

| R2 item | Tester | Date | Result |
|---|---|---|---|
| axe automated (checkout + Gulf + Ledger markup) | | | ☐ |
| VoiceOver — checkout + Ledger | | | ☐ |
| TalkBack — checkout + Ledger | | | ☐ |
| Keyboard — checkout + Ledger | | | ☐ |
| Three reference devices on throttled 3G | | | ☐ |
| 320 px / 200% / Windows High Contrast | | | ☐ |

Owner: ____________________  Date: ____________
