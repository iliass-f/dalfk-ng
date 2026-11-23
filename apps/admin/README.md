# apps/admin — staff SPA

Vite + React + TypeScript, served at `/admin/`. Client-rendered by design: the
admin is auth-gated and has no SEO surface. Story 2.1 added TOTP sign-in;
Story 2.2 added the react-router shell and the catalog list.

```bash
pnpm --filter admin dev      # http://localhost:5174/admin/, /api proxied to :8000
pnpm --filter admin build    # dist/ — mount with DALFK_ADMIN_ROOT=apps/admin/dist
pnpm --filter admin test
```

### Structure

| Path | Role |
|------|------|
| `src/router.tsx` | react-router declarative router, `basename: "/admin"` |
| `src/routes/root.tsx` | session gate + RTL shell route, Arabic error boundary |
| `src/routes/login.tsx` | staff (name + 6-digit code) and owner (password) sign-in |
| `src/routes/books.tsx` | catalog list: search, pagination, shared-geometry skeletons |
| `src/routes/accounts.tsx` | manager-only roster: create/deactivate/re-issue QR |
| `src/routes/recover.tsx` | magic-link landing: consumes the one-time token |
| `src/routes/book-editor.tsx` | lazy-loaded editor route (book + latest edition) |
| `src/components/book-editor.tsx` | Arabic-first RTL form (React Aria + react-hook-form) |
| `src/components/media-ingest-panel.tsx` | Scanner Bridge: jacket capture, summary drop, job polling |
| `src/lib/editor-form.ts` | pure form ⇄ API conversion, server-field mapping |
| `src/lib/api.ts` | the one HTTP door; normalizes Arabic error envelopes |
| `src/shell.tsx` | header/nav/main landmarks, 56px targets |
| `src/strings.ts` | Arabic copy + `ADMIN_NAV_ITEMS` (shipped surfaces only) |

Server state flows through router loaders — never into Zustand. `apiFetch`
turns both API error envelopes into an `ApiError` whose message is the Arabic
sentence staff see; the UI never renders a raw code or stack trace.

The owner can recover access from the login screen («نسيت رمز المالك؟»): a
single-use magic link is emailed and the `/admin/recover` landing page exchanges
it for a session. Staff recover through a manager re-issuing their QR.

A published edition can be cloned into the next draft with «نسخة جديدة»
(Story 2.4): the clone carries the book, price and dimensions, starts with
neutral stock, and stores the predecessor relation for publish-time
activation.

The browser floor matches the public site via
`packages/ui/src/browser-target.ts`; the Arabic fonts are self-hosted under
`public/fonts/` and served from `/admin/fonts/`.
