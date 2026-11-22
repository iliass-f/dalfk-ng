import { BROWSER_TARGET } from "@dalfk/ui/browser-target";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The admin is served under /admin/ by Caddy and the FastAPI static mount.
export default defineConfig({
  base: "/admin/",
  plugins: [react(), tailwindcss()],
  build: {
    // The same floor as the public site — admin devices are older too.
    target: [...BROWSER_TARGET],
  },
  server: {
    proxy: {
      "/api": "http://127.0.0.1:8000",
    },
  },
});
