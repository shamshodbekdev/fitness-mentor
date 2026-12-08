from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.admin.session import Admin
from app.admin.templating import templates
from app.api.deps import Ctx, Session, client_ip
from app.core.security import random_token
from app.models import Broadcast
from app.models.enums import BroadcastSegment, BroadcastStatus, MediaKind
from app.repositories.admin import AuditRepository, BroadcastRepository
from app.services.errors import Invalid, NotFound

router = APIRouter(prefix="/broadcasts")
TASHKENT = ZoneInfo("Asia/Tashkent")
MAX_PHOTO = 10 * 1024 * 1024


@router.get("", response_class=HTMLResponse)
async def broadcasts(request: Request, admin: Admin, session: Session) -> HTMLResponse:
    repo = BroadcastRepository(session)
    audience = {s.value: await repo.count_audience(s) for s in BroadcastSegment}
    return templates.TemplateResponse(
        request,
        "broadcasts.html",
        {"rows": await repo.recent(50), "audience": audience, "segments": list(BroadcastSegment)},
    )


@router.post("")
async def create_broadcast(
    request: Request,
    admin: Admin,
    ctx: Ctx,
    session: Session,
    text: Annotated[str, Form(min_length=1, max_length=4000)],
    segment: Annotated[BroadcastSegment, Form()],
    button_text: Annotated[str, Form(max_length=64)] = "",
    button_url: Annotated[str, Form(max_length=512)] = "",
    scheduled_at: Annotated[str, Form(max_length=32)] = "",
    photo: Annotated[UploadFile | None, File()] = None,
) -> Response:
    if button_url and not button_url.startswith(("https://", "http://")):
        raise Invalid("button_url")
    when = datetime.now(UTC)
    if scheduled_at:
        when = datetime.fromisoformat(scheduled_at).replace(tzinfo=TASHKENT).astimezone(UTC)
    media_kind, media_id = MediaKind.NONE, None
    if photo is not None and photo.filename:
        if photo.content_type not in {"image/jpeg", "image/png", "image/webp"}:
            raise Invalid("photo_type")
        data = await photo.read(MAX_PHOTO + 1)
        if len(data) > MAX_PHOTO:
            raise Invalid("photo_size")
        key = f"broadcasts/{random_token(10)}.{(photo.content_type or 'image/jpeg').split('/')[1]}"
        await ctx.storage.save_bytes(key, data)
        media_kind, media_id = MediaKind.PHOTO, f"local:{key}"
    b = await BroadcastRepository(session).add(
        Broadcast(
            created_by_admin_id=admin.admin.id,
            status=BroadcastStatus.SCHEDULED,
            segment=segment,
            text=text,
            media_kind=media_kind,
            media_file_id=media_id,
            button_text=button_text or None,
            button_url=button_url or None,
            scheduled_at=when,
        )
    )
    await AuditRepository(session).add(
        admin_id=admin.admin.id,
        action="broadcast.create",
        entity="broadcast",
        entity_id=b.id,
        data={"segment": segment.value, "scheduled_at": when.isoformat()},
        ip=client_ip(request),
    )
    await session.commit()
    if when <= datetime.now(UTC):
        await ctx.enqueue("run_broadcast", b.id, job_id=f"broadcast:{b.id}")
    return RedirectResponse("/admin/broadcasts", status_code=303)


@router.post("/{bid}/cancel")
async def cancel(bid: int, request: Request, admin: Admin, session: Session) -> Response:
    b = await BroadcastRepository(session).get(bid)
    if b is None:
        raise NotFound()
    if b.status in {BroadcastStatus.SCHEDULED, BroadcastStatus.RUNNING, BroadcastStatus.DRAFT}:
        b.status = BroadcastStatus.CANCELLED
        await AuditRepository(session).add(
            admin_id=admin.admin.id,
            action="broadcast.cancel",
            entity="broadcast",
            entity_id=b.id,
            ip=client_ip(request),
        )
        await session.commit()
    return RedirectResponse("/admin/broadcasts", status_code=303)
