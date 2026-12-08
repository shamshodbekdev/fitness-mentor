"""FastAPI dependencies: context, DB session, authenticated user, rate limiting."""

from __future__ import annotations

import hashlib
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Annotated

import jwt
from fastapi import Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.context import AppContext
from app.core.security import decode_access_token
from app.models import User
from app.repositories.users import UserRepository
from app.services.errors import DomainError, Forbidden, RateLimited
from app.services.rate_limit import RateLimiter


class Unauthorized(DomainError):
    status_code = 401
    code = "unauthorized"


def get_ctx(request: Request) -> AppContext:
    ctx: AppContext = request.app.state.ctx
    return ctx


Ctx = Annotated[AppContext, Depends(get_ctx)]


async def get_session(ctx: Ctx) -> AsyncIterator[AsyncSession]:
    async with ctx.db.session() as session:
        yield session


Session = Annotated[AsyncSession, Depends(get_session)]


def client_ip(request: Request) -> str:
    # OpenLiteSpeed sits in front on localhost and sets X-Forwarded-For.
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


async def get_current_user(
    ctx: Ctx,
    session: Session,
    authorization: Annotated[str | None, Header()] = None,
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise Unauthorized()
    try:
        payload = decode_access_token(
            authorization[7:].strip(), ctx.settings.jwt_secret.get_secret_value()
        )
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise Unauthorized("token_invalid") from exc
    user = await UserRepository(session).get(user_id)
    if user is None:
        raise Unauthorized("user_not_found")
    if user.is_banned:
        raise Forbidden("banned")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def rate_limit(
    name: str, limit: int, window: int, *, per_user: bool = True
) -> Callable[..., Awaitable[None]]:
    async def _dep(request: Request, ctx: Ctx) -> None:
        ident = client_ip(request)
        auth = request.headers.get("authorization", "")
        if per_user and auth:
            ident = "t:" + hashlib.sha256(auth.encode()).hexdigest()[:20]
        if not await RateLimiter(ctx.redis).hit(f"{name}:{ident}", limit, window):
            raise RateLimited()

    return _dep
