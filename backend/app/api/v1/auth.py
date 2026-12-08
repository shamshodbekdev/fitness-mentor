from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import Ctx, CurrentUser, Session, Unauthorized, rate_limit
from app.api.v1.me import build_me
from app.core.security import InitDataError, create_access_token, validate_init_data
from app.models.enums import FunnelStep
from app.schemas.api import AuthIn, AuthOut
from app.services.errors import Forbidden
from app.services.users import UserService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/telegram",
    response_model=AuthOut,
    dependencies=[Depends(rate_limit("auth", 30, 60, per_user=False))],
)
async def auth_telegram(body: AuthIn, ctx: Ctx, session: Session) -> AuthOut:
    """Exchange Telegram ``initData`` (validated via HMAC, max age 24 h) for a short-lived JWT."""
    try:
        data = validate_init_data(
            body.init_data,
            ctx.settings.bot_token.get_secret_value(),
            max_age_seconds=ctx.settings.init_data_max_age_seconds,
        )
    except InitDataError as exc:
        raise Unauthorized("init_data_invalid") from exc
    service = UserService(session, ctx.redis)
    user, _ = await service.register(data.user, data.start_param)
    if user.is_banned:
        raise Forbidden("banned")
    await service.track(user.id, FunnelStep.APP_OPEN)
    await session.commit()
    token = create_access_token(
        user.id,
        user.tg_id,
        ctx.settings.jwt_secret.get_secret_value(),
        ctx.settings.jwt_ttl_seconds,
    )
    return AuthOut(
        token=token, expires_in=ctx.settings.jwt_ttl_seconds, me=await build_me(ctx, session, user)
    )


@router.post("/refresh", response_model=AuthOut)
async def refresh(user: CurrentUser, ctx: Ctx, session: Session) -> AuthOut:
    token = create_access_token(
        user.id,
        user.tg_id,
        ctx.settings.jwt_secret.get_secret_value(),
        ctx.settings.jwt_ttl_seconds,
    )
    return AuthOut(
        token=token, expires_in=ctx.settings.jwt_ttl_seconds, me=await build_me(ctx, session, user)
    )
