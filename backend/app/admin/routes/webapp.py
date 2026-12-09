"""Admin panel inside a Telegram WebApp: the signed ``initData`` replaces password and 2FA."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Body, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response

from app.admin.session import (
    COOKIE,
    LANG_COOKIE,
    WEBAPP_COOKIE,
    create_session,
    load_session,
    set_admin_cookie,
)
from app.admin.templating import templates
from app.api.deps import Ctx, Session, client_ip
from app.core.security import InitDataError, validate_init_data
from app.repositories.admin import AdminRepository
from app.services.admin import AdminService, WebAppLoginDenied
from app.services.errors import RateLimited

router = APIRouter()
DASHBOARD = "/admin/"


@router.get("/tg", response_class=HTMLResponse)
async def webapp_entry(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request, "tg.html", {"logged_out": request.query_params.get("out") == "1"}
    )


async def _same_admin_session(request: Request, ctx: Ctx, session: Session, raw: str) -> bool:
    """A reload inside the same WebApp launch re-sends the same (already used) initData.
    Accept it only when this browser already holds a live session of that same admin."""
    s = await load_session(ctx.redis, request.cookies.get(COOKIE))
    if s is None:
        return False
    admin = await AdminRepository(session).get(s.admin_id)
    if admin is None or not admin.is_active or admin.tg_id is None:
        return False
    try:
        data = validate_init_data(
            raw,
            ctx.settings.bot_token.get_secret_value(),
            max_age_seconds=ctx.settings.admin_init_data_max_age_seconds,
        )
    except InitDataError:
        return False
    return data.user.id == admin.tg_id


@router.post("/tg/auth")
async def webapp_auth(
    request: Request,
    ctx: Ctx,
    session: Session,
    init_data: Annotated[str, Body(embed=True, max_length=4096)],
) -> Response:
    if await _same_admin_session(request, ctx, session, init_data):
        return JSONResponse({"redirect": DASHBOARD})
    service = AdminService(session, ctx.redis, ctx.settings)
    try:
        admin = await service.webapp_login(
            init_data, client_ip(request), request.headers.get("user-agent", "")
        )
    except RateLimited:
        return JSONResponse({"error": "rate_limited"}, status_code=429)
    except WebAppLoginDenied as exc:
        await session.commit()  # keep the audit row of the refusal
        # "expired" tells the page to ask for a fresh launch; nothing else is revealed.
        error = "denied" if exc.reason == "not_admin" else "expired"
        return JSONResponse({"error": error}, status_code=403)
    await session.commit()
    s = await create_session(ctx.redis, admin.id)
    resp = JSONResponse({"redirect": DASHBOARD})
    secure = ctx.settings.is_prod
    set_admin_cookie(resp, COOKIE, s.token, secure=secure, webapp=True)
    set_admin_cookie(resp, WEBAPP_COOKIE, "1", secure=secure, webapp=True, httponly=False)
    lang = request.query_params.get("lang")
    if lang in {"uz", "ru"}:
        set_admin_cookie(
            resp, LANG_COOKIE, lang, secure=secure, webapp=True, httponly=False,
            max_age=3600 * 24 * 365,
        )  # fmt: skip
    return resp
