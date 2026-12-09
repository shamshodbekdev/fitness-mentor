"""Jinja2 environment for the admin panel."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from fastapi import Request
from fastapi.templating import Jinja2Templates

from app.admin.i18n import admin_lang, gettext
from app.admin.session import is_webapp
from app.core.names import initials, short

TEMPLATES = Path(__file__).parent / "templates"
TASHKENT = ZoneInfo("Asia/Tashkent")


def _money(value: int | None) -> str:
    return f"{value or 0:,}".replace(",", " ")


def _dt(value: datetime | None, fmt: str = "%d.%m.%Y %H:%M") -> str:
    return value.astimezone(TASHKENT).strftime(fmt) if value else "—"


def _context(request: Request) -> dict[str, Any]:
    admin = getattr(request.state, "admin", None)
    lang = admin.lang if admin else admin_lang(request)
    return {
        "_": lambda key: gettext(lang, key),
        "_t": gettext,
        "lang": lang,
        "admin": admin,
        "csrf": admin.session.csrf if admin else "",
        "app_name": request.app.state.ctx.settings.app_name,
        "path": request.url.path,
        "in_tg": is_webapp(request) or request.url.path == "/admin/tg",
    }


templates = Jinja2Templates(directory=str(TEMPLATES), context_processors=[_context])
templates.env.filters["money"] = _money
templates.env.filters["dt"] = _dt
templates.env.filters["initials"] = initials
templates.env.filters["short"] = short
templates.env.autoescape = True
