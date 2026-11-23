"""Admin freeze for the migration cutover (Story 3.4).

A single sentinel file on the data volume freezes every mutating admin route
while the final import and redirect activation run. Reads and sign-in stay
available, so the shop can look at the catalog but cannot write into the
database mid-cutover. The file survives restarts, and releasing it is one
explicit, auditable step.

The runbook creates it through ``python -m app.admin_freeze on``; a failed
cutover releases it so the shop is never left locked by an aborted procedure.
"""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.config import Settings


def _now() -> str:
    return datetime.now(UTC).isoformat()


def status(settings: Settings) -> dict[str, Any]:
    path = Path(settings.admin_freeze_file)
    if not path.is_file():
        return {"frozen": False, "frozenAt": None, "reason": None}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        payload = {}
    return {
        "frozen": True,
        "frozenAt": payload.get("frozenAt"),
        "reason": payload.get("reason"),
    }


def freeze(settings: Settings, *, reason: str = "cutover") -> dict[str, Any]:
    path = Path(settings.admin_freeze_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"frozenAt": _now(), "reason": reason}
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    os.replace(temporary, path)
    return {"frozen": True, **payload}


def unfreeze(settings: Settings) -> dict[str, Any]:
    path = Path(settings.admin_freeze_file)
    path.unlink(missing_ok=True)
    return {"frozen": False, "frozenAt": None, "reason": None}
