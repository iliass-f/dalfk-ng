"""Liveness/readiness endpoint.

Kept deliberately dependency-free: the health check must answer even when the
database or media volume is degraded, so an orchestrator can tell "process is
up" from "process can serve traffic".
"""

from fastapi import APIRouter, Request

router = APIRouter(tags=["health"])


@router.get("/health")
def health(request: Request) -> dict[str, str]:
    settings = request.app.state.settings
    return {
        "status": "ok",
        "service": "dalfk-ng",
        "environment": settings.environment,
    }
