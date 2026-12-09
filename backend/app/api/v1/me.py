from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Ctx, CurrentUser, Session, rate_limit
from app.core.context import AppContext
from app.models import User
from app.schemas.api import (
    MeOut,
    MePatch,
    ProfileIn,
    ProfileOut,
    ReminderIO,
    StatsOut,
    WeightIn,
    WeightOut,
)
from app.services.access import AccessService
from app.services.avatar import AvatarService
from app.services.users import UserService

router = APIRouter(prefix="/me", tags=["me"])


async def build_me(ctx: AppContext, session: AsyncSession, user: User) -> MeOut:
    profile = await UserService(session).get_profile(user.id)
    return MeOut(
        id=user.id,
        tg_id=user.tg_id,
        first_name=user.first_name,
        username=user.username,
        avatar_url=AvatarService(ctx, session).url(user),
        lang=user.lang,
        theme=user.theme,
        has_access=await AccessService(session, ctx.redis).has_full_access(user.id),
        onboarded=bool(profile and profile.onboarded_at),
        profile=ProfileOut.model_validate(profile) if profile else None,
        app_name=ctx.settings.app_name,
        payment_mode=ctx.settings.payment_mode.value,
        bot_username=ctx.bot_username,
    )


@router.get("", response_model=MeOut)
async def me(user: CurrentUser, ctx: Ctx, session: Session) -> MeOut:
    return await build_me(ctx, session, user)


@router.patch("", response_model=MeOut)
async def update_me(body: MePatch, user: CurrentUser, ctx: Ctx, session: Session) -> MeOut:
    await UserService(session).update_prefs(user, lang=body.lang, theme=body.theme)
    await session.commit()
    return await build_me(ctx, session, user)


@router.put(
    "/profile",
    response_model=ProfileOut,
    dependencies=[Depends(rate_limit("profile", 20, 60))],
)
async def save_profile(body: ProfileIn, user: CurrentUser, session: Session) -> ProfileOut:
    profile = await UserService(session).save_profile(user, body)
    await session.commit()
    return ProfileOut.model_validate(profile)


@router.get("/stats", response_model=StatsOut)
async def stats(user: CurrentUser, ctx: Ctx, session: Session) -> StatsOut:
    paid = await AccessService(session, ctx.redis).has_full_access(user.id)
    return await UserService(session).stats(user, paid=paid)


@router.get("/weight-logs", response_model=list[WeightOut])
async def weight_logs(user: CurrentUser, session: Session) -> list[WeightOut]:
    return [WeightOut.model_validate(w) for w in await UserService(session).weight_logs(user.id)]


@router.post(
    "/weight-logs",
    response_model=WeightOut,
    status_code=201,
    dependencies=[Depends(rate_limit("weight", 30, 60))],
)
async def add_weight(body: WeightIn, user: CurrentUser, session: Session) -> WeightOut:
    log = await UserService(session).log_weight(user.id, body.weight_kg, body.logged_on)
    await session.commit()
    return WeightOut.model_validate(log)


@router.delete("/weight-logs/{log_id}", status_code=204)
async def delete_weight(log_id: int, user: CurrentUser, session: Session) -> Response:
    await UserService(session).delete_weight(user.id, log_id)
    await session.commit()
    return Response(status_code=204)


@router.get("/reminders", response_model=ReminderIO)
async def get_reminder(user: CurrentUser, session: Session) -> ReminderIO:
    return await UserService(session).get_reminder(user.id)


@router.put("/reminders", response_model=ReminderIO)
async def set_reminder(body: ReminderIO, user: CurrentUser, session: Session) -> ReminderIO:
    out = await UserService(session).set_reminder(user.id, body)
    await session.commit()
    return out
