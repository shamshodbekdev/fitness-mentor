from __future__ import annotations

import hmac
from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.admin.i18n import admin_lang, gettext
from app.admin.session import COOKIE, SESSION_TTL, create_session, destroy_session, load_session
from app.admin.templating import templates
from app.api.deps import Ctx, Session, client_ip
from app.core.security import random_token
from app.services.admin import AdminService
from app.services.errors import RateLimited

router = APIRouter()
LOGIN_CSRF = "fm_login_csrf"


def _login_page(
    request: Request, *, error: str | None = None, username: str = "", need_totp: bool = False
) -> HTMLResponse:
    token = random_token(16)
    resp = templates.TemplateResponse(
        request,
        "login.html",
        {"error": error, "username": username, "need_totp": need_totp, "login_csrf": token},
        status_code=401 if error else 200,
    )
    resp.set_cookie(
        LOGIN_CSRF,
        token,
        httponly=True,
        samesite="strict",
        secure=request.url.scheme == "https",
        path="/admin",
    )
    return resp


@router.get("/login", response_class=HTMLResponse)
async def login_form(request: Request, ctx: Ctx) -> Response:
    if await load_session(ctx.redis, request.cookies.get(COOKIE)):
        return RedirectResponse("/admin/", status_code=303)
    return _login_page(request)


@router.post("/login")
async def login(
    request: Request,
    ctx: Ctx,
    session: Session,
    username: Annotated[str, Form(max_length=64)],
    password: Annotated[str, Form(max_length=256)],
    login_csrf: Annotated[str, Form(max_length=64)],
    totp: Annotated[str | None, Form(max_length=8)] = None,
) -> Response:
    lang = admin_lang(request)
    cookie = request.cookies.get(LOGIN_CSRF, "")
    if not cookie or not hmac.compare_digest(cookie, login_csrf):
        return _login_page(request, error=gettext(lang, "err.csrf"), username=username)
    try:
        result = await AdminService(session, ctx.redis, ctx.settings).login(
            username.strip(), password, totp, client_ip(request)
        )
    except RateLimited:
        await session.commit()
        return _login_page(request, error=gettext(lang, "login.rate_limited"), username=username)
    await session.commit()
    if result.admin is None:
        if result.needs_totp:
            msg = gettext(lang, "login.totp_required")
            return _login_page(
                request, error=msg if totp else None, username=username, need_totp=True
            )
        return _login_page(request, error=gettext(lang, "login.failed"), username=username)
    s = await create_session(ctx.redis, result.admin.id)
    resp = RedirectResponse("/admin/", status_code=303)
    resp.set_cookie(
        COOKIE,
        s.token,
        max_age=SESSION_TTL,
        httponly=True,
        samesite="strict",
        secure=ctx.settings.is_prod,
        path="/admin",
    )
    resp.delete_cookie(LOGIN_CSRF, path="/admin")
    return resp


@router.post("/logout")
async def logout(request: Request, ctx: Ctx) -> Response:
    s = await load_session(ctx.redis, request.cookies.get(COOKIE))
    form = await request.form()
    if s and hmac.compare_digest(str(form.get("csrf", "")), s.csrf):
        await destroy_session(ctx.redis, s.token)
    resp = RedirectResponse("/admin/login", status_code=303)
    resp.delete_cookie(COOKIE, path="/admin")
    return resp


@router.get("/lang/{lang}")
async def set_lang(lang: str, request: Request) -> Response:
    back = request.headers.get("referer") or "/admin/"
    if not back.startswith(str(request.base_url)):
        back = "/admin/"
    resp = RedirectResponse(back, status_code=303)
    if lang in {"uz", "ru"}:
        resp.set_cookie(
            "fm_admin_lang", lang, max_age=3600 * 24 * 365, samesite="strict", path="/admin"
        )
    return resp
