/**
 * Event-triggered catalog builder (Story 1.5).
 *
 * The public site is a static volume served by Caddy. This process owns that
 * volume: it polls the app's read-only `/api/internal/rebuild-state`, waits
 * for a quiet debounce window after the last catalog event, defers while the
 * media pipeline is ingesting (the 2 GB droplet's memory budget), then runs
 * `react-router build` against the live database through `/api/internal/*`
 * and syncs the result into `/srv/web-static`.
 *
 * The initial build at container start is also the deployment's first
 * prerender. Failures never stop the loop: the previous static files keep
 * serving until a later build succeeds (stale-until-regenerated, by design).
 */

import { spawn } from "node:child_process";
import {
  cp,
  mkdir,
  readFile,
  readdir,
  rm,
  stat,
  writeFile,
} from "node:fs/promises";
import { dirname, join, relative } from "node:path";
import { gzip as gzipCallback } from "node:zlib";
import { promisify } from "node:util";

const gzip = promisify(gzipCallback);

const config = {
  apiUrl: process.env.DALFK_INTERNAL_API_URL || "http://app:8000",
  token: process.env.DALFK_INTERNAL_API_TOKEN || "",
  outputRoot: process.env.DALFK_WEB_STATIC_ROOT || "/srv/web-static",
  repoRoot: process.env.DALFK_BUILDER_REPO_ROOT || "/repo",
  pollMs: seconds("DALFK_BUILDER_POLL_SECONDS", 10),
  debounceMs: seconds("DALFK_BUILDER_DEBOUNCE_SECONDS", 20),
  maxWaitMs: seconds("DALFK_BUILDER_MAX_WAIT_SECONDS", 120),
  ingestDeferMs: seconds("DALFK_BUILDER_INGEST_DEFER_SECONDS", 15 * 60),
  buildTimeoutMs: seconds("DALFK_BUILDER_BUILD_TIMEOUT_SECONDS", 15 * 60),
};

function seconds(name, fallback) {
  const raw = process.env[name];
  if (!raw) {
    return fallback * 1000;
  }
  const value = Number(raw);
  if (!Number.isFinite(value) || value <= 0) {
    return fallback * 1000;
  }
  return Math.round(value * 1000);
}

function log(event, fields = {}) {
  process.stdout.write(
    `${JSON.stringify({ ts: new Date().toISOString(), service: "builder", event, ...fields })}\n`,
  );
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function fetchRebuildState() {
  const url = new URL("/api/internal/rebuild-state", config.apiUrl);
  const headers = { Accept: "application/json" };
  if (config.token) {
    headers["X-Internal-Token"] = config.token;
  }
  const response = await fetch(url, { headers });
  if (!response.ok) {
    throw new Error(`rebuild-state answered ${response.status}`);
  }
  return response.json();
}

/** Every file under `root`, as POSIX-style relative paths (sorted). */
export async function listFiles(root, prefix = "") {
  const entries = await readdir(join(root, prefix), { withFileTypes: true });
  const files = [];
  for (const entry of entries) {
    const rel = prefix ? `${prefix}/${entry.name}` : entry.name;
    if (entry.isDirectory()) {
      files.push(...(await listFiles(root, rel)));
    } else if (entry.isFile()) {
      files.push(rel);
    }
  }
  return files.sort();
}

/**
 * Replace the served volume with the fresh build, then delete files that no
 * longer exist. Writes are per-file (Caddy may serve during the swap); hashed
 * assets are content-addressed, so an in-flight page never references a
 * deleted name after its own HTML was replaced.
 */
export async function syncDirectory(source, target) {
  const files = await listFiles(source);
  await mkdir(target, { recursive: true });

  for (const rel of files) {
    const destination = join(target, rel);
    await mkdir(dirname(destination), { recursive: true });
    await cp(join(source, rel), destination, { force: true });
  }

  const wanted = new Set(files);
  const existing = await listFiles(target);
  for (const rel of existing) {
    if (wanted.has(rel) || rel.startsWith(".build-")) {
      continue;
    }
    await rm(join(target, rel), { force: true });
  }

  return { written: files.length, removed: existing.length - files.length };
}

const COMPRESSIBLE_EXTENSIONS = new Set([
  ".html",
  ".data",
  ".js",
  ".css",
  ".svg",
  ".json",
  ".xml",
  ".txt",
  ".webmanifest",
]);

/**
 * Write a gzip companion beside every compressible build artifact
 * (`page.html` → `page.html.gz`). Caddy serves the companion with
 * `precompressed gzip` when the client accepts it, so the edge never
 * compresses a prerendered page on the fly — measured on the 1 GB
 * droplet, on-the-fly encoding put Caddy at ~94% CPU under 100
 * concurrent readers; serving prebuilt companions drops it to ~23%.
 * Originals stay in place for clients without Accept-Encoding.
 */
export async function precompressDirectory(root) {
  const files = await listFiles(root);
  let compressed = 0;
  let bytesSaved = 0;
  for (const rel of files) {
    if (COMPRESSIBLE_EXTENSIONS.has(extname(rel))) {
      const source = join(root, rel);
      const target = `${source}.gz`;
      const raw = await readFile(source);
      const packed = await gzip(raw, { level: 9 });
      if (packed.length < raw.length) {
        await writeFile(target, packed);
        compressed += 1;
        bytesSaved += raw.length - packed.length;
      }
    }
  }
  return { files: files.length, compressed, bytesSaved };
}

function extname(path) {
  const base = path.slice(path.lastIndexOf("/") + 1);
  const dot = base.lastIndexOf(".");
  return dot === -1 ? "" : base.slice(dot);
}

function runBuild() {
  return new Promise((resolve) => {
    const child = spawn("pnpm", ["--filter", "web", "build"], {
      cwd: config.repoRoot,
      env: process.env,
      stdio: "inherit",
    });

    const timeout = setTimeout(() => {
      log("build:timeout");
      child.kill("SIGKILL");
    }, config.buildTimeoutMs);

    child.on("error", (error) => {
      clearTimeout(timeout);
      resolve({ ok: false, error: error.message });
    });
    child.on("close", (code) => {
      clearTimeout(timeout);
      resolve({ ok: code === 0, code });
    });
  });
}

async function buildOnce(reason, revision) {
  const startedAt = Date.now();
  log("build:start", { reason, revision });
  const result = await runBuild();
  if (!result.ok) {
    log("build:failed", { reason, revision, ...result });
    return false;
  }

  const source = join(config.repoRoot, "apps", "web", "build", "client");
  try {
    await stat(source);
  } catch {
    log("build:missing-output", { source });
    return false;
  }

  const precompressed = await precompressDirectory(source);
  log("build:precompressed", precompressed);

  const sync = await syncDirectory(source, config.outputRoot);
  await writeFile(
    join(config.outputRoot, ".build-info.json"),
    `${JSON.stringify(
      {
        revision,
        reason,
        builtAt: new Date().toISOString(),
        durationMs: Date.now() - startedAt,
      },
      null,
      2,
    )}\n`,
    "utf8",
  );
  log("build:done", {
    revision,
    durationMs: Date.now() - startedAt,
    ...sync,
    output: config.outputRoot,
  });
  return true;
}

/**
 * Poll → debounce → build. `pending` remembers the first event of a burst;
 * the quiet window is measured from the last poll that saw no newer
 * revision, and `maxWaitMs` stops a steady event stream from starving the
 * rebuild forever.
 */
async function main() {
  log("builder:starting", {
    apiUrl: config.apiUrl,
    output: config.outputRoot,
    pollMs: config.pollMs,
    debounceMs: config.debounceMs,
  });

  let lastRevision = null;
  let pendingRevision = null;
  let firstPendingAt = 0;
  let lastEventAt = 0;

  // First prerender: retry until the API answers (compose already gates on
  // app health, but a transient 500 must not leave the volume empty).
  while (lastRevision === null) {
    try {
      const state = await fetchRebuildState();
      if (await buildOnce("initial", state.revision)) {
        lastRevision = state.revision;
      } else {
        await sleep(30_000);
      }
    } catch (error) {
      log("builder:api-unreachable", { message: String(error) });
      await sleep(10_000);
    }
  }

  for (;;) {
    await sleep(config.pollMs);

    let state;
    try {
      state = await fetchRebuildState();
    } catch (error) {
      log("builder:api-error", { message: String(error) });
      continue;
    }

    if (state.revision === lastRevision) {
      if (pendingRevision !== null) {
        log("build:deferred", {
          revision: pendingRevision,
          ingestActive: state.ingestActive,
        });
      }
      pendingRevision = null;
      firstPendingAt = 0;
      continue;
    }

    const now = Date.now();
    if (pendingRevision === null) {
      firstPendingAt = now;
    }
    if (pendingRevision !== state.revision) {
      // A newer catalog event reset the quiet window (debounce).
      pendingRevision = state.revision;
      lastEventAt = now;
    }

    if (state.ingestActive && now - firstPendingAt < config.ingestDeferMs) {
      continue;
    }
    if (state.ingestActive) {
      log("builder:ingest-defer-expired", { deferredFor: now - firstPendingAt });
    }

    const quietFor = now - lastEventAt;
    const waitedFor = now - firstPendingAt;
    if (quietFor < config.debounceMs && waitedFor < config.maxWaitMs) {
      continue;
    }

    if (await buildOnce("catalog-event", pendingRevision)) {
      lastRevision = pendingRevision;
      pendingRevision = null;
      firstPendingAt = 0;
    } else {
      // Back off slightly; the next poll retries the same pending revision.
      await sleep(Math.min(config.pollMs * 6, 60_000));
    }
  }
}

if (process.argv[1] && relative(process.argv[1], import.meta.filename) === "") {
  main().catch((error) => {
    log("builder:fatal", { message: String(error), stack: error.stack });
    process.exit(1);
  });
}
