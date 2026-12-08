from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.admin.session import Moderator
from app.admin.templating import templates
from app.api.deps import Session
from app.services.stats import StatsService

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, admin: Moderator, session: Session) -> HTMLResponse:
    stats = StatsService(session)
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {
            "s": await stats.summary(),
            "daily": await stats.daily(30),
            "funnel": await stats.funnel(),
        },
    )
