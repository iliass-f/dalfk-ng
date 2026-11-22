# Accessibility & Device Release Checklist (NFR-15, Story 1.11)

This is the human-run half of Story 1.11. The automated gates in CI are
blocking; this checklist is the recorded evidence for release sign-off and must
be completed on the three reference devices before either launch gate (R1/R2).

## Automated gates (CI, blocking)

| Gate | Command | Evidence |
|---|---|---|
| axe-core WCAG 2.1 AA, every public route | `pnpm --filter web test:e2e` | zero critical violations |
| Fold contract at 360 / 400 / 640 / 1024 / 1280 | same suite (`fold.spec.ts`) | nine fields present, same DOM order, none covered |
| No-JS crawl of the seeded book URLs | same suite (`no-js.spec.ts`) | title, cover/placeholder, stock, edition, print date, price, authors, order path in initial HTML |
| Reflow at 320 px + forced colors | same suite (`reflow.spec.ts`) | no horizontal scroll; stock/edition/price remain textual |
| Hydration smoke | same suite (`hydration.spec.ts`) | client loader and route modules come alive after paint |
| Lighthouse mobile ≥ 90, LCP ≤ 2.5 s, ≤ 1 MB | `pnpm --filter web test:lighthouse` | home, catalog, ten book pages |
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

### Latest automated run (2026-11-22, local Chromium)

- axe-core: 95 public routes, zero critical violations.
- Fold: 62 book fixtures × 5 viewports, all nine fields clear of the action bar.
- No-JS: 62 book pages, complete title/cover/stock/edition/print/price/authors
  and a `tel:` order path in the initial HTML.
- Reflow/forced colors: home, catalog, book, author at 320 px; stock text
  survives forced colors.
- Hydration: route modules and the search client loader come alive after paint.
- Lighthouse mobile: home, catalog and ten book pages — performance 100, LCP
  1.05–1.35 s, 501–552 kB compressed first view.

## Reference devices (manual pass)

Run each row on a throttled-3G profile. Record the device/OS/browser build,
date, and initials.

| Reference device | Browser | Sign-off |
|---|---|---|
| 2016-era Android (low-end) | Chrome stable | ☐ |
| Modern Android | Chrome stable | ☐ |
| Recent iPhone | Safari (latest) | ☐ |
| iOS 12 reference device | Safari 12 | ☐ hydration smoke only |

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
| VoiceOver (iOS Safari) | | | ☐ |
| TalkBack (Android Chrome) | | | ☐ |

## Reflow, zoom and forced colors

- 320 px width: home, catalog, book and author pages have no horizontal scroll.
- 200% text zoom (browser zoom): facts wrap, no mid-word truncation of French
  strings, and the order bar remains reachable.
- Windows High Contrast / forced colors: stock state, edition badge and links
  carry labels/icons independently of hue.

| Check | Tester | Date | Result |
|---|---|---|---|
| 320 px reflow | | | ☐ |
| 200% zoom | | | ☐ |
| Windows High Contrast | | | ☐ |

## Release sign-off

- [ ] All automated gates green on the release commit.
- [ ] Device matrix complete on all reference devices.
- [ ] VoiceOver and TalkBack passes complete.
- [ ] Reflow/zoom/forced-colors complete.
- [ ] Evidence attached to the R1/R2 launch checklist.

Owner: ____________________  Date: ____________
