from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query, Request
from fastapi.responses import HTMLResponse

from app.admin.session import Admin
from app.admin.templating import templates
from app.api.deps import Session
from app.repositories.admin import AuditRepository

router = APIRouter()
PAGE = 50


@router.get("/audit", response_class=HTMLResponse)
async def audit(
    request: Request, admin: Admin, session: Session, page: Annotated[int, Query(ge=1)] = 1
) -> HTMLResponse:
    rows, total = await AuditRepository(session).page(limit=PAGE, offset=(page - 1) * PAGE)
    return templates.TemplateResponse(
        request, "audit.html", {"rows": rows, "page": page, "pages": max(1, -(-total // PAGE))}
    )
