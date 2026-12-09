"""Server-side admin sessions in Redis, CSRF protection and role guards."""

from __future__ import annotations

import hmac
import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Form, Request
from fastapi.responses import Response
from redis.asyncio import Redis

from app.admin.i18n import admin_lang
from app.api.deps import Ctx, Session
from app.core.security import random_token
from app.models import AdminUser
from app.models.enums import AdminRole
from app.repositories.admin import AdminRepository
from app.services.admin import has_role
from app.services.errors import DomainError

COOKIE = "fm_admin"
WEBAPP_COOKIE = "fm_admin_tg"  # non-secret marker: this browser is a Telegram WebApp
LANG_COOKIE = "fm_admin_lang"
SESSION_TTL = 60 * 60 * 12
PENDING_TOTP_TTL = 300


class AdminAuthRequired(DomainError):
    status_code = 303
    code = "admin_login_required"


class AdminForbidden(DomainError):
    status_code = 403
    code = "admin_forbidden"


class CsrfFailed(DomainError):
    status_code = 403
    code = "csrf_failed"


@dataclass(slots=True)
class AdminSession:
    token: str
    admin_id: int
    csrf: str


def _key(token: str) -> str:
    return f"fm:adm:sess:{token}"


async def create_session(redis: Redis, admin_id: int) -> AdminSession:
    s = AdminSession(token=random_token(32), admin_id=admin_id, csrf=random_token(24))
    await redis.set(_key(s.token), json.dumps({"a": s.admin_id, "c": s.csrf}), ex=SESSION_TTL)
    return s


async def load_session(redis: Redis, token: str | None) -> AdminSession | None:
    if not token or len(token) > 128:
        return None
    raw = await redis.get(_key(token))
    if not raw:
        return None
    data = json.loads(raw)
    await redis.expire(_key(token), SESSION_TTL)  # sliding expiry
    return AdminSession(token=token, admin_id=int(data["a"]), csrf=str(data["c"]))


async def destroy_session(redis: Redis, token: str) -> None:
    await redis.delete(_key(token))


def set_admin_cookie(
    resp: Response,
    name: str,
    value: str,
    *,
    secure: bool,
    webapp: bool,
    httponly: bool = True,
    max_age: int = SESSION_TTL,
) -> None:
    """Browser logins get SameSite=Strict; Telegram WebApp logins need SameSite=None
    (web.telegram.org frames the page) and a partitioned cookie for third-party contexts.
    CSRF tokens still protect every state-changing request."""
    cross_site = webapp and secure
    resp.set_cookie(
        name,
        value,
        max_age=max_age,
        httponly=httponly,
        samesite="none" if cross_site else ("lax" if webapp else "strict"),
        secure=secure,
        path="/admin",
    )
    if cross_site:
        # Starlette only emits "Partitioned" on Python 3.14+, so append it to our header.
        for i in range(len(resp.raw_headers) - 1, -1, -1):
            key, raw = resp.raw_headers[i]
            if key == b"set-cookie" and raw.startswith(f"{name}=".encode()):
                resp.raw_headers[i] = (key, raw + b"; Partitioned")
                break


def is_webapp(request: Request) -> bool:
    return request.cookies.get(WEBAPP_COOKIE) == "1"


@dataclass(slots=True)
class AdminCtx:
    admin: AdminUser
    session: AdminSession
    lang: str

    def can(self, role: AdminRole) -> bool:
        return has_role(self.admin, role)


async def current_admin(request: Request, ctx: Ctx, session: Session) -> AdminCtx:
    s = await load_session(ctx.redis, request.cookies.get(COOKIE))
    if s is None:
        raise AdminAuthRequired()
    admin = await AdminRepository(session).get(s.admin_id)
    if admin is None or not admin.is_active:
        await destroy_session(ctx.redis, s.token)
        raise AdminAuthRequired()
    a = AdminCtx(admin=admin, session=s, lang=admin_lang(request))
    request.state.admin = a
    return a


def require(
    role: AdminRole = AdminRole.MODERATOR,
) -> Callable[..., Awaitable[AdminCtx]]:
    async def _dep(
        request: Request, admin: Annotated[AdminCtx, Depends(current_admin)]
    ) -> AdminCtx:
        if not admin.can(role):
            raise AdminForbidden()
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            sent = request.headers.get("x-csrf-token")
            if sent is None:
                form = await request.form()
                value = form.get("csrf")
                sent = value if isinstance(value, str) else None
            if not sent or not hmac.compare_digest(sent, admin.session.csrf):
                raise CsrfFailed()
        return admin

    return _dep


Moderator = Annotated[AdminCtx, Depends(require(AdminRole.MODERATOR))]
Admin = Annotated[AdminCtx, Depends(require(AdminRole.ADMIN))]
Superadmin = Annotated[AdminCtx, Depends(require(AdminRole.SUPERADMIN))]
CsrfForm = Annotated[str, Form()]
