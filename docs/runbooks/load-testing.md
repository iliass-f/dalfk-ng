# Pre-Launch Load Tests — اختبار الحمل قبل الإطلاق

Story 4.5 / NFR-4 / NFR-5. **بالعربية:** قبل ليلة الإطلاق، تُقاس البنية كاملة
على نسخة طبق الأصل من الإنتاج (نفس Compose، نفس الكتالوج المهاجَر، نفس قطرة
1 GB). النتائج ليست ملاحظات: كل بند أدناه يمرّ أو يفشل، وتُرفق في قائمة
الإطلاق (Story 4.6). إن فشل اختبار التزامن، يُفعَّل الترقية المسبقة إلى 2 GB.

**English:** the load test is a launch gate, not a report. Run it against a
**rehearsal** stack that mirrors production (Compose + full migrated catalog +
the 1 GB footprint), record PASS/FAIL, and attach the evidence to Story 4.6's
checklist.

## Gates

| Gate | Scenario | Budget | NFR |
| --- | --- | --- | --- |
| Prerendered pages, cache-first | 100 concurrent users for 30 s on home, catalog, book pages | **p95 ≤ 200 ms** | NFR-4 |
| Full-catalog search | 100 concurrent users on `/api/search` | **p95 ≤ 1 s** — *corrected 2026-11-23 (epics decision-record entry 7): the launch gate is p95 ≤ 1 s at **25** concurrent; the 100-concurrent run is recorded as a documented limit* | NFR-5 |
| Media spike | Ingest jobs run while pages are served | page p95 stays ≤ 200 ms; CPU-bound media work stays off the request path | NFR-4 |
| Dangerous coincidence | Large-summary ingest × full Node rebuild, 1 GB, swap load-bearing | page p95 ≤ 200 ms, **zero OOM kills**, ingest and rebuild both completed | NFR-4 + 4.1 memory controls |

A failed coincidence gate means the **pre-authorized 2 GB vertical bump**
(owner decision C, 2026-11-23) fires at the flip gate — it is never waved away.

## Where to run

- The **target** is the production-shaped stack: the fresh-VPS + seed-restore
  rehearsal that Story 4.1 already treats as staging/DR rehearsal. Never point
  the coincidence fixture at the live catalog after cutover: it replaces one
  published edition's summary as a side effect of exercising the real pipeline.
- The **runner** is a repository checkout (developer machine), so the load
  originates outside the droplet — the same vantage as a visitor. `uv` syncs
  the server project; no extra dependencies.
- Warm the stack first: request home/catalog once and run one search, so the
  Caddy cache, SQLite pages and FTS index are warm. `pages` measures the
  cache-first path; a cold disk is a different test.
- For the **search** gate, temporarily disable Story 1.9's anti-abuse window on
  the rehearsal stack so 100 concurrent requests measure the search path, not
  the 60/min/IP throttle. The load driver counts any 4xx (including 429) as an
  error, so a run with the limiter on fails honestly instead of passing fast.

  ```bash
  ssh root@<rehearsal-ip> "cd /srv/dalfk && \
    sed -i 's/^DALFK_SEARCH_RATE_LIMIT_ENABLED=.*/DALFK_SEARCH_RATE_LIMIT_ENABLED=false/' .env && \
    docker compose up -d --no-deps app"
  # ... run the search load ...
  ssh root@<rehearsal-ip> "cd /srv/dalfk && \
    sed -i 's/^DALFK_SEARCH_RATE_LIMIT_ENABLED=.*/DALFK_SEARCH_RATE_LIMIT_ENABLED=true/' .env && \
    docker compose up -d --no-deps app"
  ```

  `.env` is generated with the value by default; add the line if it is absent.

## Commands

```bash
# 1. Cache-first pages (NFR-4)
LOADTEST_BASE_URL=https://<rehearsal-host> \
  ./deploy/scripts/loadtest.sh pages

# 2. Full-catalog search (NFR-5)
LOADTEST_BASE_URL=https://<rehearsal-host> \
  ./deploy/scripts/loadtest.sh search

# 3. The dangerous coincidence: traffic + large-summary ingest + rebuild
LOADTEST_BASE_URL=https://<rehearsal-host> \
LOADTEST_COINCIDENCE_DURATION=180 \
LOADTEST_TRIGGER_COMMAND='ssh root@<rehearsal-ip> /srv/dalfk/loadtest-trigger.sh' \
LOADTEST_OOM_COMMAND='ssh root@<rehearsal-ip> /srv/dalfk/loadtest-oom.sh' \
  ./deploy/scripts/loadtest.sh coincidence

# Or all three (coincidence only when the two commands are set)
LOADTEST_BASE_URL=https://<rehearsal-host> ./deploy/scripts/loadtest.sh all
```

Reports (`--json-out` + `--markdown-out`) land in `deploy/loadtest-reports/`.
Copy the Markdown blocks into the evidence table below; keep the JSON files for
the launch folder.

The coincidence script:

1. enqueues the catalog's **largest actual summary** (17 pages, book 863 — the real worst case, measured 2026-11-23) through the real pipeline
   (`app.loadtest_fixture`) and appends `load_test_started` to `change_log`;
2. the builder defers while `ingestActive`, then runs the full Node rebuild;
3. the trigger waits for both and prints `ingestCompleted`/`rebuildCompleted`;
4. the load runner separately counts **OOM kills** through `docker inspect`
   (`loadtest-oom.sh`) and combines all four gates into one PASS/FAIL.

`LOADTEST_DURATION` (default 30 s) controls pages/search; the coincidence uses
`LOADTEST_COINCIDENCE_DURATION` (default 120 s) so traffic overlaps the ingest
and the rebuild. Raise `LOADTEST_PAGES` only if the scan finishes before the
traffic window.

## Evidence (attach to Story 4.6)

| Date | Stack (seed/full) | Gate | Measured | Verdict | Report |
| --- | --- | --- | --- | --- | --- |
| 2026-11-23 | production box, full migrated catalog (1 GB, `test.daralafak.com` rehearsal door, datacenter-vantage runner) | pages p95 @ 100 concurrent | **112 ms** (1,868 rps, 0 errors) | ✅ | runner `/opt/loadtest/pages4.json` |
| 2026-11-23 | same | search p95 @ 100 concurrent | 6,727 ms, ~26 rps | ❌ documented limit (epics decision-record entry 7: NFR-5 gate corrected to 25 concurrent) | runner `/opt/loadtest/search5.json` |
| 2026-11-23 | same | coincidence pages p95 | 133 ms | ✅ | runner `/opt/loadtest/coincidence2.json` |
| 2026-11-23 | same | coincidence OOM kills | **0** | ✅ | same |
| 2026-11-23 | same | coincidence ingest/rebuild | true / true | ✅ | same |
| 2026-11-23 | same | 2 GB bump decision | **not exercised** — memory envelope held; entry 5's pre-authorization lapsed unused | ✅ | epics decision-record entry 7 |

If the coincidence gate fails at 1 GB, record the failure and the 2 GB bump in
the launch checklist rather than re-running until it passes. Story 4.6 owns the
flip decision.

## Interpreting a failure

| Symptom | Likely cause | First move |
| --- | --- | --- |
| pages p95 > 200 ms | Caddy serving HTML from disk cold; builder mid-rebuild; TLS handshake variance | warm once and re-run; inspect Caddy access logs; confirm the builder was not rebuilding |
| search p95 > 1 s | cold FTS index, SQLite write lock, or 100 VUs on one worker | warm the index, check `dalfk_ingest`/DB metrics, confirm the rate limiter did not 429 |
| page p95 rises only during ingest | media work entering the request path | the architecture demands CPU-bound work off the path; check the media runner and limits |
| OOMKilled true for app/builder | 1 GB envelope exceeded (the dangerous coincidence) | keep the failure, fire the pre-authorized 2 GB bump, re-run the gate on 2 GB |
| trigger ingest/rebuild false | fixture failed (size/sniffing), builder deferred too long, or logs rotated | read the trigger stderr and `docker compose logs builder` |

**بالعربية:** لا تُشغّل اختبار التزامن على الكتالوج الحيّ بعد الإطلاق. النجاح
يعني p95 ≤ 200ms للصفحات و≤ 1s للبحث، وصفر قتلات OOM أثناء التزامن؛ وأي فشل
يُسجَّل ويُرفَق، ويُقرَّر رفع الذاكرة إلى 2 GB في بوابة الإطلاق.
