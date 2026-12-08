from __future__ import annotations

from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Form, Query, Request
from fastapi.responses import FileResponse, HTMLResponse, Response

from app.admin.i18n import gettext
from app.admin.session import Moderator
from app.admin.templating import templates
from app.api.deps import Ctx, Session
from app.models import PaymentReceipt
from app.models.enums import PaymentStatus
from app.repositories.payments import PaymentRepository
from app.services.access import AccessService
from app.services.errors import NotFound
from app.services.payments import PaymentService

router = APIRouter(prefix="/payments")
PAGE = 30


@router.get("", response_class=HTMLResponse)
async def payments(
    request: Request,
    admin: Moderator,
    session: Session,
    status: Annotated[str | None, Query()] = "pending",
    page: Annotated[int, Query(ge=1)] = 1,
) -> HTMLResponse:
    st = PaymentStatus(status) if status in {s.value for s in PaymentStatus} else None
    rows, total = await PaymentRepository(session).page(
        status=st, limit=PAGE, offset=(page - 1) * PAGE
    )
    return templates.TemplateResponse(
        request,
        "payments.html",
        {
            "rows": rows,
            "total": total,
            "status": status or "",
            "page": page,
            "pages": max(1, -(-total // PAGE)),
        },
    )


@router.get("/receipt/{receipt_id}")
async def receipt_file(receipt_id: int, admin: Moderator, ctx: Ctx, session: Session) -> Response:
    r = await session.get(PaymentReceipt, receipt_id)
    if r is None or not r.storage_key or not ctx.storage.exists(r.storage_key):
        raise NotFound()
    return FileResponse(
        ctx.storage.local_path(r.storage_key),
        media_type=r.mime,
        headers={"Cache-Control": "private, max-age=600", "X-Content-Type-Options": "nosniff"},
    )


@router.post("/{payment_id}/decide", response_class=HTMLResponse)
async def decide(
    payment_id: int,
    request: Request,
    admin: Moderator,
    ctx: Ctx,
    session: Session,
    action: Annotated[str, Form(pattern="^(approve|reject)$")],
    reason: Annotated[str, Form(max_length=500)] = "",
) -> HTMLResponse:
    service = PaymentService(session, ctx.redis, ctx.settings)
    if action == "approve":
        decision = await service.approve(payment_id, admin_id=admin.admin.id, channel="web")
    else:
        decision = await service.reject(
            payment_id, admin_id=admin.admin.id, reason=reason or "—", channel="web"
        )
    await session.commit()
    await AccessService(session, ctx.redis).invalidate(decision.user.id)
    if decision.changed:
        if decision.payment.status is PaymentStatus.APPROVED:
            await ctx.notifier.payment_approved(decision.user)
        else:
            await ctx.notifier.payment_rejected(
                decision.user, decision.payment.reject_reason or "—"
            )
        await ctx.notifier.payment_decided(
            decision.payment,
            decision.user,
            admin.admin.display_name or admin.admin.username or "admin",
        )
    await session.refresh(decision.payment, ["receipts"])
    resp = templates.TemplateResponse(
        request, "partials/payment_row.html", {"p": decision.payment, "u": decision.user}
    )
    resp.headers["X-Toast"] = quote(gettext(admin.lang, "common.saved"))
    return resp
