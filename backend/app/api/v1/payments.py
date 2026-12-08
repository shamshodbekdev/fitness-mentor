from __future__ import annotations

from fastapi import APIRouter, Response

from app.api.deps import Ctx, CurrentUser, Session
from app.models.enums import FunnelStep
from app.schemas.api import CheckoutOut, EventIn, PaymentStatusOut, PaywallOut
from app.services.payments import PaymentService
from app.services.users import UserService

router = APIRouter(tags=["payments"])


@router.get("/paywall", response_model=PaywallOut)
async def paywall(user: CurrentUser, ctx: Ctx, session: Session) -> PaywallOut:
    out = await PaymentService(session, ctx.redis, ctx.settings).paywall(user)
    if not out.has_access:
        await UserService(session).track(user.id, FunnelStep.PAYWALL)
        await session.commit()
    return out


@router.get("/payments/checkout", response_model=CheckoutOut)
async def checkout(user: CurrentUser, ctx: Ctx, session: Session) -> CheckoutOut:
    return await PaymentService(session, ctx.redis, ctx.settings).checkout(user, ctx.bot_username)


@router.get("/payments/status", response_model=PaymentStatusOut | None)
async def payment_status(user: CurrentUser, ctx: Ctx, session: Session) -> PaymentStatusOut | None:
    return await PaymentService(session, ctx.redis, ctx.settings).status(user)


@router.post("/events", status_code=204)
async def event(body: EventIn, user: CurrentUser, session: Session) -> Response:
    await UserService(session).track(user.id, FunnelStep(body.step))
    await session.commit()
    return Response(status_code=204)
