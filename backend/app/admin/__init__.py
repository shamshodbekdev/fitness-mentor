"""Web admin panel (FastAPI + Jinja2 + HTMX), mounted at /admin."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from app.admin.i18n import admin_lang, gettext
from app.admin.routes import (
    audit,
    auth,
    broadcasts,
    catalog,
    content,
    dashboard,
    payments,
    settings,
    uploads,
    users,
    webapp,
)
from app.admin.session import AdminAuthRequired, AdminForbidden, CsrfFailed, is_webapp
from app.admin.templating import templates
from app.services.errors import DomainError

STATIC = Path(__file__).parent / "static"


def build_router() -> APIRouter:
    router = APIRouter(prefix="/admin", include_in_schema=False)
    for module in (
        auth,
        webapp,
        dashboard,
        payments,
        users,
        content,
        uploads,
        catalog,
        settings,
        broadcasts,
        audit,
    ):
        router.include_router(module.router)
    return router


def install_admin(app: FastAPI) -> None:
    app.mount("/admin/static", StaticFiles(directory=STATIC), name="admin-static")
    app.include_router(build_router())

    @app.exception_handler(AdminAuthRequired)
    async def _login_required(request: Request, exc: AdminAuthRequired) -> Response:
        target = "/admin/tg" if is_webapp(request) else "/admin/login"
        if request.headers.get("hx-request"):
            return Response(status_code=204, headers={"HX-Redirect": target})
        return RedirectResponse(target, status_code=303)

    async def _error(request: Request, key: str, status: int) -> Response:
        message = gettext(admin_lang(request), key)
        # The DB session was rolled back by the failing request: never touch its objects here.
        request.state.admin = None
        if request.headers.get("hx-request") or request.url.path.startswith("/admin/uploads"):
            return JSONResponse(
                {"error": key}, status_code=status, headers={"X-Toast": "%E2%9C%97"}
            )
        resp: HTMLResponse = templates.TemplateResponse(
            request, "error.html", {"message": message}, status_code=status
        )
        return resp

    @app.exception_handler(AdminForbidden)
    async def _forbidden(request: Request, exc: AdminForbidden) -> Response:
        return await _error(request, "err.forbidden", 403)

    @app.exception_handler(CsrfFailed)
    async def _csrf(request: Request, exc: CsrfFailed) -> Response:
        return await _error(request, "err.csrf", 403)

    _ = DomainError  # admin routes reuse the API DomainError → JSON handler for other errors
