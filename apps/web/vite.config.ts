import { reactRouter } from "@react-router/dev/vite";
import tailwindcss from "@tailwindcss/vite";
import { BROWSER_TARGET } from "@dalfk/ui/browser-target";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [tailwindcss(), reactRouter()],
  resolve: {
    tsconfigPaths: true,
  },
  build: {
    // RRv7's documented floor, shared with the admin bundle.
    // Vite's default (chrome111/safari16.4) is deliberately overridden.
    target: [...BROWSER_TARGET],
  },
  server: {
    proxy: {
      "/api": "http://127.0.0.1:8000",
    },
  },
});
