# apps/web — public site

React Router v7 framework mode, prerendered: `react-router.config.ts` sets
`ssr: false` + `prerender: true`, so `pnpm build` emits static HTML into
`build/client/`. Caddy serves that directory in production.

```bash
pnpm --filter web dev        # http://localhost:5173, /api proxied to :8000
pnpm --filter web build
pnpm --filter web test
```

The browser floor is pinned to RRv7's documented target (Chrome 71 / Safari
12.1 / iOS 12.2) from `packages/ui/src/browser-target.ts`.
