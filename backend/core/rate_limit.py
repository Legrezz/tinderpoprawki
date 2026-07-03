"""Tiny in-memory rate-limiter (sliding window) for /api/auth/login.

Per-IP. Resets on process restart. Good enough for a single-instance preview deploy;
swap for Redis/upstash if you scale horizontally.
"""
import time
from collections import defaultdict, deque
from threading import Lock
from typing import Deque, Dict

from fastapi import HTTPException, Request

from .config import LOGIN_RATE_LIMIT_MAX, LOGIN_RATE_LIMIT_WINDOW_SEC

_hits: Dict[str, Deque[float]] = defaultdict(deque)
_lock = Lock()


def _client_ip(request: Request) -> str:
    # honour X-Forwarded-For (kubernetes ingress sets it)
    xff = request.headers.get("x-forwarded-for", "")
    if xff:
        return xff.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def check_login_rate_limit(request: Request) -> str:
    """Raise 429 if too many login attempts from this IP. Returns IP on success."""
    ip = _client_ip(request)
    now = time.time()
    window = LOGIN_RATE_LIMIT_WINDOW_SEC
    with _lock:
        bucket = _hits[ip]
        # drop entries older than window
        while bucket and (now - bucket[0]) > window:
            bucket.popleft()
        if len(bucket) >= LOGIN_RATE_LIMIT_MAX:
            retry_after = int(window - (now - bucket[0])) + 1
            raise HTTPException(
                status_code=429,
                detail=f"Too many login attempts. Retry in {retry_after}s.",
                headers={"Retry-After": str(retry_after)},
            )
        bucket.append(now)
    return ip


def reset_login_rate_limit(ip: str) -> None:
    """Call on successful login to clear counter."""
    with _lock:
        _hits.pop(ip, None)
