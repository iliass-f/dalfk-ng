# apps/admin — staff SPA

Vite + React + TypeScript, served at `/admin/`. Client-rendered by design: the
admin is auth-gated and has no SEO surface (Story 2.2 builds the RTL shell).

```bash
pnpm --filter admin dev      # http://localhost:5174/admin/, /api proxied to :8000
pnpm --filter admin build    # dist/
pnpm --filter admin test
```

The browser floor matches the public site via
`packages/ui/src/browser-target.ts`.
