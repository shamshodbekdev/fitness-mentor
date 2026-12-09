from __future__ import annotations

import csv
import io
from collections.abc import AsyncIterator
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Form, Query, Request
from fastapi.responses import FileResponse, HTMLResponse, Response, StreamingResponse
from sqlalchemy import select

from app.admin.i18n import gettext
from app.admin.session import Admin, Moderator
from app.admin.templating import templates
from app.api.deps import Ctx, Session, client_ip
from app.api.v1.avatar import CACHE_HEADERS
from app.models import Payment, User
from app.repositories.progress import ProgressRepository
from app.repositories.users import ProfileRepository, UserRepository, WeightRepository
from app.services.access import AccessService
from app.services.admin import AdminService
from app.services.avatar import AvatarService
from app.services.errors import NotFound

router = APIRouter(prefix="/users")
PAGE = 40


def _filter(v: str | None) -> bool | None:
    return {"1": True, "0": False}.get(v or "")


@router.get("", response_class=HTMLResponse)
async def users(
    request: Request,
    admin: Moderator,
    ctx: Ctx,
    session: Session,
    q: Annotated[str | None, Query(max_length=64)] = None,
    paid: Annotated[str | None, Query()] = None,
    banned: Annotated[str | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
) -> HTMLResponse:
    rows, total = await UserRepository(session).search(
        q, paid=_filter(paid), banned=_filter(banned), limit=PAGE, offset=(page - 1) * PAGE
    )
    access = AccessService(session, ctx.redis)
    paid_map = {u.id: await access.has_full_access(u.id) for u in rows}
    return templates.TemplateResponse(
        request,
        "users.html",
        {
            "rows": rows,
            "paid_map": paid_map,
            "total": total,
            "q": q or "",
            "paid": paid or "",
            "banned": banned or "",
            "page": page,
            "pages": max(1, -(-total // PAGE)),
        },
    )


@router.get("/export.csv")
async def export_csv(admin: Admin, ctx: Ctx, session: Session) -> StreamingResponse:
    async def rows() -> AsyncIterator[str]:
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(
            [
                "id",
                "tg_id",
                "username",
                "first_name",
                "lang",
                "paid",
                "banned",
                "created_at",
                "last_seen_at",
            ]
        )
        yield buf.getvalue()
        access = AccessService(session, ctx.redis)
        result = await session.stream_scalars(select(User).order_by(User.id))
        async for u in result:
            buf.seek(0)
            buf.truncate()
            w.writerow(
                [
                    u.id,
                    u.tg_id,
                    u.username or "",
                    u.first_name,
                    u.lang.value,
                    int(await access.has_full_access(u.id)),
                    int(u.is_banned),
                    u.created_at.isoformat(),
                    u.last_seen_at.isoformat() if u.last_seen_at else "",
                ]
            )
            yield buf.getvalue()

    return StreamingResponse(
        rows(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="users.csv"'},
    )


async def _detail_ctx(ctx: Ctx, session: Session, user_id: int) -> dict[str, object]:
    user = await UserRepository(session).get(user_id)
    if user is None:
        raise NotFound()
    payments = (
        await session.scalars(
            select(Payment).where(Payment.user_id == user.id).order_by(Payment.id.desc())
        )
    ).all()
    return {
        "u": user,
        "profile": await ProfileRepository(session).get(user.id),
        "paid": await AccessService(session, ctx.redis).has_full_access(user.id),
        "done": await ProgressRepository(session).completed_count(user.id),
        "weights": list(reversed(await WeightRepository(session).recent(user.id, 10))),
        "payments": payments,
    }


@router.get("/{user_id}", response_class=HTMLResponse)
async def user_detail(
    user_id: int, request: Request, admin: Moderator, ctx: Ctx, session: Session
) -> HTMLResponse:
    user = await session.get(User, user_id)
    if user is not None and await AvatarService(ctx, session).ensure_fresh(user):
        await session.commit()
    return templates.TemplateResponse(
        request, "user_detail.html", await _detail_ctx(ctx, session, user_id)
    )


@router.get("/{user_id}/avatar")
async def user_avatar(user_id: int, admin: Moderator, ctx: Ctx, session: Session) -> Response:
    """Any user's cached Telegram photo, for staff. Only serves the cache (no Telegram calls)."""
    user = await session.get(User, user_id)
    key = AvatarService(ctx, session).path_for(user) if user else None
    if key is None:
        raise NotFound("no_avatar")
    path = ctx.storage.local_path(key)
    return FileResponse(path, media_type="image/jpeg", headers=CACHE_HEADERS)


@router.post("/{user_id}/action", response_class=HTMLResponse)
async def user_action(
    user_id: int,
    request: Request,
    admin: Admin,
    ctx: Ctx,
    session: Session,
    action: Annotated[str, Form(pattern="^(grant|revoke|ban|unban)$")],
) -> HTMLResponse:
    service = AdminService(session, ctx.redis, ctx.settings)
    ip = client_ip(request)
    if action in {"grant", "revoke"}:
        target = await service.set_access(admin.admin, user_id, action == "grant", "web", ip)
    else:
        target = await service.set_banned(admin.admin, user_id, action == "ban", "web", ip)
    await session.commit()
    await AccessService(session, ctx.redis).invalidate(target.id)
    if action == "grant":
        await ctx.notifier.access_granted(target)
    resp = templates.TemplateResponse(
        request, "partials/user_actions.html", await _detail_ctx(ctx, session, user_id)
    )
    resp.headers["X-Toast"] = quote(gettext(admin.lang, "common.saved"))
    return resp
