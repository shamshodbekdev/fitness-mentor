"""Security headers and request-scoped logging context."""

from __future__ import annotations

import time
import uuid

import structlog
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.core.logging import get_logger

log = get_logger("http")

# Telegram WebApp script is loaded from telegram.org; the app is framed by Telegram clients.
CSP = (
    "default-src 'self'; "
    "script-src 'self' https://telegram.org; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob: https://t.me https://*.telegram.org; "
    "media-src 'self' blob:; "
    "font-src 'self'; "
    "connect-src 'self'; "
    "frame-ancestors https://web.telegram.org https://*.telegram.org https://telegram.org; "
    "base-uri 'self'; form-action 'self'"
)


# The admin panel opens as a Telegram WebApp too: web.telegram.org embeds it in an iframe.
ADMIN_FRAME_ANCESTORS = (
    "frame-ancestors 'self' https://web.telegram.org https://*.telegram.org https://telegram.org"
)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:16]
        structlog.contextvars.bind_contextvars(request_id=request_id)
        started = time.perf_counter()
        try:
            response = await call_next(request)
        finally:
            structlog.contextvars.unbind_contextvars("request_id")
        elapsed = (time.perf_counter() - started) * 1000
        h = response.headers
        h.setdefault("X-Request-ID", request_id)
        h.setdefault("X-Content-Type-Options", "nosniff")
        h.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        h.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        h.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if request.url.path.startswith("/admin"):
            h.setdefault("Content-Security-Policy", ADMIN_FRAME_ANCESTORS)
        if request.url.path.startswith("/api/"):
            h.setdefault("Cache-Control", "no-store")
        if elapsed > 1000:
            log.warning("slow_request", path=request.url.path, ms=round(elapsed))
        return response
