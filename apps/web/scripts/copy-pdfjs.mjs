#!/usr/bin/env node
/**
 * Copy the pinned pdf.js 2.16 assets into the public tree (Story 1.7).
 *
 * The summary reader runs pdf.js inside a sandboxed iframe, so the build and
 * worker files must be same-origin static assets. They are generated from the
 * exact `pdfjs-dist@2.16.105` dependency on every dev/build run and are not
 * committed (`public/pdfjs/` is git-ignored).
 */
import { copyFileSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const appRoot = fileURLToPath(new URL("../", import.meta.url));
const source = join(appRoot, "node_modules", "pdfjs-dist", "build");
const destination = join(appRoot, "public", "pdfjs");

mkdirSync(destination, { recursive: true });

for (const file of ["pdf.min.js", "pdf.worker.min.js", "pdf.worker.entry.js"]) {
  copyFileSync(join(source, file), join(destination, file));
}

console.log("pdfjs: copied the pinned 2.16.x viewer assets to public/pdfjs");
