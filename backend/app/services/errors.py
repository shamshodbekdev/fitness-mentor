"""Domain errors raised by services and translated by the API/bot layers."""

from __future__ import annotations


class DomainError(Exception):
    status_code = 400
    code = "error"

    def __init__(self, code: str | None = None, message: str = "") -> None:
        self.code = code or self.code
        super().__init__(message or self.code)


class NotFound(DomainError):
    status_code = 404
    code = "not_found"


class Forbidden(DomainError):
    status_code = 403
    code = "forbidden"


class Locked(DomainError):
    """Content exists but the user may not open it yet (paywall or sequence)."""

    status_code = 403
    code = "locked"


class Conflict(DomainError):
    status_code = 409
    code = "conflict"


class Invalid(DomainError):
    status_code = 422
    code = "invalid"


class RateLimited(DomainError):
    status_code = 429
    code = "rate_limited"
