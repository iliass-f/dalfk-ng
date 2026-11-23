"""The watermarking media pipeline — the only writer of the served media volume.

Entry points:

* :func:`app.services.media.jobs.submit_ingest_job` — validate + stage + queue
* :func:`app.services.media.jobs.run_pending_jobs` — runner-owned batch
* :func:`app.services.media.jobs.ingest_media` — synchronous (migration/tests)
* :func:`app.services.media.audit.run_audit` — monthly 5% verification
* :func:`app.services.media.audit.latest_audit` — admin status surface

Images: magic-byte validation → Pillow (metadata stripped) → UX breakpoints
360/640/1024 → seal watermark → WebP + JPEG variants → hash-versioned store.
PDFs: pikepdf parse-verification → Ghostscript downsampling → per-page vector
seal → linearize → hash-versioned store. Every stored book asset is re-checked
for the watermark before ``ingest_jobs`` reports ``done`` (NFR-8).

Two kinds skip the seal by design and are verified by reopening instead:
``author_photo`` (portraits) and ``brand_photo`` (site-owned About-page media).
"""

from app.services.media.errors import MediaError
from app.services.media.jobs import (
    BatchOutcome,
    ingest_media,
    job_status,
    recover_interrupted_jobs,
    retry_job,
    run_pending_jobs,
    submit_ingest_job,
)
from app.services.media.pipeline import MediaJobSpec, MediaResult, process_media

__all__ = [
    "BatchOutcome",
    "MediaError",
    "MediaJobSpec",
    "MediaResult",
    "ingest_media",
    "job_status",
    "process_media",
    "recover_interrupted_jobs",
    "retry_job",
    "run_pending_jobs",
    "submit_ingest_job",
]
