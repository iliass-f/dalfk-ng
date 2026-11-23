"""A small in-process sliding-window limiter for the public search API.

Story 1.9 asks for 60 requests/min/IP with graceful throttling — no CAPTCHA,
no crash. The API runs as one FastAPI process behind Caddy, so an in-memory
window is sufficient and avoids another dependency; the key is the real client
IP Caddy appends to ``X-Forwarded-For`` (the last hop), not a spoofable first
value.
"""

from __future__ import annotations

import time
from collections import deque
from threading import Lock

SEARCH_LIMIT = 60
SEARCH_WINDOW_SECONDS = 60.0


class SlidingWindowLimiter:
    def __init__(
        self, *, limit: int = SEARCH_LIMIT, window_seconds: float = SEARCH_WINDOW_SECONDS
    ) -> None:
        self.limit = limit
        self.window_seconds = window_seconds
        self._events: dict[str, deque[float]] = {}
        self._lock = Lock()

    def hit(self, key: str) -> tuple[bool, int]:
        """Record a request; return ``(allowed, retry_after_seconds)``."""
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            events = self._events.setdefault(key, deque())
            while events and events[0] <= cutoff:
                events.popleft()

            if len(events) >= self.limit:
                retry = int(events[0] + self.window_seconds - now) + 1
                return False, max(1, retry)

            events.append(now)
            # Keep the map from growing forever under a scan of unique IPs.
            if len(self._events) > 10_000:
                for stale_key in [
                    candidate
                    for candidate, queue in self._events.items()
                    if not queue or queue[-1] <= cutoff
                ]:
                    self._events.pop(stale_key, None)
            return True, 0


class UnlimitedLimiter:
    """The load-test stance: measure the search path, not the throttle.

    Only selected on the rehearsal stack via
    ``DALFK_SEARCH_RATE_LIMIT_ENABLED=false`` (Story 4.5). Production keeps the
    60 req/min/IP window; any 429 in a load report is a gate failure.
    """

    def hit(self, key: str) -> tuple[bool, int]:
        del key
        return True, 0


def client_ip(headers: dict[str, str], fallback: str | None) -> str:
    forwarded = headers.get("x-forwarded-for", "")
    if forwarded:
        # Caddy appends the address it actually saw; the last hop is the one
        # this application can trust.
        return forwarded.split(",")[-1].strip() or (fallback or "unknown")
    return fallback or "unknown"
