import type { Config } from "@react-router/dev/config";

/**
 * Public site: a prerendered static build.
 *
 * `ssr: false` means no request-time Node runtime; `prerender: true` emits
 * plain HTML + `.data` payloads for every route at build time. Caddy serves
 * the resulting `build/client` volume directly (architecture decision #1).
 */
export default {
  ssr: false,
  prerender: true,
} satisfies Config;
