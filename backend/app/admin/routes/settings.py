from __future__ import annotations

from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from pydantic import ValidationError

from app.admin.i18n import gettext
from app.admin.session import AdminCtx, Moderator, Superadmin
from app.admin.templating import templates
from app.api.deps import Ctx, Session, client_ip
from app.bot.commands import set_admin_scope
from app.core.context import AppContext
from app.core.security import hash_password, new_totp_secret, totp_uri, verify_password, verify_totp
from app.models import AdminUser
from app.models.enums import AdminRole
from app.repositories.admin import AdminRepository, AuditRepository
from app.services.admin import AdminService
from app.services.app_settings import AppSettingsService
from app.services.errors import Invalid

router = APIRouter()


@router.get("/settings", response_class=HTMLResponse)
async def settings_page(
    request: Request, admin: Superadmin, ctx: Ctx, session: Session
) -> HTMLResponse:
    s = await AppSettingsService(session, ctx.redis).get()
    admins = await AdminRepository(session).all_admins()
    return templates.TemplateResponse(
        request,
        "settings.html",
        {
            "s": s,
            "admins": admins,
            "pinned": set(ctx.settings.superadmin_ids),
            "mode": ctx.settings.payment_mode.value,
        },
    )


async def _sync_scope(ctx: AppContext, tg_id: int | None, *, enabled: bool) -> None:
    """Show/hide /panel in that admin's chat; failures (bot not started yet) are harmless."""
    if tg_id is not None and ctx.bot is not None:
        await set_admin_scope(ctx.bot, tg_id, enabled=enabled)


@router.post("/settings")
async def save_settings(
    request: Request, admin: Superadmin, ctx: Ctx, session: Session
) -> Response:
    form = await request.form()
    cards = []
    for i in range(4):
        number = str(form.get(f"card_number_{i}", "")).strip()
        if number:
            cards.append(
                {
                    "brand": str(form.get(f"card_brand_{i}", "")).strip()[:16],
                    "number": number[:32],
                    "holder": str(form.get(f"card_holder_{i}", "")).strip()[:64],
                }
            )
    old_price = str(form.get("old_price_uzs", "")).strip()
    changes = {
        "price_uzs": int(str(form.get("price_uzs", "0")) or 0),
        "old_price_uzs": int(old_price) if old_price else None,
        "cards": cards,
        "support_username": str(form.get("support_username", "")).strip().lstrip("@")[:64],
        "welcome_uz": str(form.get("welcome_uz", ""))[:2000],
        "welcome_ru": str(form.get("welcome_ru", ""))[:2000],
        "payment_note_uz": str(form.get("payment_note_uz", ""))[:1000],
        "payment_note_ru": str(form.get("payment_note_ru", ""))[:1000],
    }
    try:
        await AppSettingsService(session, ctx.redis).update(changes)
    except (ValidationError, ValueError) as exc:
        raise Invalid("settings_invalid") from exc
    await AuditRepository(session).add(
        admin_id=admin.admin.id,
        action="settings.update",
        entity="settings",
        data={k: v for k, v in changes.items() if k != "cards"} | {"cards": len(cards)},
        ip=client_ip(request),
    )
    await session.commit()
    await AppSettingsService(session, ctx.redis).invalidate()
    return RedirectResponse(
        "/admin/settings",
        status_code=303,
        headers={"X-Toast": quote(gettext(admin.lang, "common.saved"))},
    )


@router.post("/settings/admins")
async def add_admin(
    request: Request,
    admin: Superadmin,
    ctx: Ctx,
    session: Session,
    role: Annotated[AdminRole, Form()],
    username: Annotated[str, Form(max_length=64)] = "",
    password: Annotated[str, Form(max_length=256)] = "",
    tg_id: Annotated[str, Form(max_length=20)] = "",
) -> Response:
    repo = AdminRepository(session)
    username = username.strip()
    if username and len(password) < 12:
        raise Invalid("weak_password")
    tid = int(tg_id) if tg_id.strip().isdigit() else None
    existing = (await repo.by_tg_id(tid, include_inactive=True) if tid else None) or (
        await repo.by_username(username) if username else None
    )
    if existing is not None:
        AdminService(session, None, ctx.settings).check_change(existing, role=role, active=True)
    elif tid in ctx.settings.superadmin_ids and role is not AdminRole.SUPERADMIN:
        raise Invalid("superadmin_pinned")
    target = existing or await repo.add(
        AdminUser(role=role, display_name=username or str(tid or ""))
    )
    old_tid = target.tg_id
    target.role = role
    target.is_active = True
    if username:
        target.username = username
        target.password_hash = hash_password(password) if password else target.password_hash
    if tid:
        target.tg_id = tid
    await AuditRepository(session).add(
        admin_id=admin.admin.id,
        action="admin.upsert",
        entity="admin",
        entity_id=target.id,
        data={"role": role.value, "username": username, "tg_id": tid},
        ip=client_ip(request),
    )
    await session.commit()
    if old_tid and old_tid != target.tg_id:
        await _sync_scope(ctx, old_tid, enabled=False)
    await _sync_scope(ctx, target.tg_id, enabled=True)
    return RedirectResponse("/admin/settings#admins", status_code=303)


@router.post("/settings/admins/{admin_id}/toggle")
async def toggle_admin(
    admin_id: int, request: Request, admin: Superadmin, ctx: Ctx, session: Session
) -> Response:
    target = await AdminRepository(session).get(admin_id)
    if target is None or target.id == admin.admin.id:
        raise Invalid("cannot_toggle_self")
    AdminService(session, None, ctx.settings).check_change(
        target, role=target.role, active=not target.is_active
    )
    target.is_active = not target.is_active
    await AuditRepository(session).add(
        admin_id=admin.admin.id,
        action="admin.toggle",
        entity="admin",
        entity_id=target.id,
        data={"active": target.is_active},
        ip=client_ip(request),
    )
    await session.commit()
    await _sync_scope(ctx, target.tg_id, enabled=target.is_active)
    return RedirectResponse("/admin/settings#admins", status_code=303)


# --- security (any admin, own account) ------------------------------------------------------


def _pending_key(admin: AdminCtx) -> str:
    return f"fm:adm:totp:{admin.admin.id}"


@router.get("/security", response_class=HTMLResponse)
async def security(request: Request, admin: Moderator, ctx: Ctx) -> HTMLResponse:
    secret = await ctx.redis.get(_pending_key(admin))
    uri = (
        totp_uri(secret, admin.admin.username or str(admin.admin.id), ctx.settings.app_name)
        if secret
        else None
    )
    return templates.TemplateResponse(
        request,
        "security.html",
        {"pending": secret, "uri": uri, "error": request.query_params.get("e")},
    )


@router.post("/security/totp/start")
async def totp_start(request: Request, admin: Moderator, ctx: Ctx) -> Response:
    await ctx.redis.set(_pending_key(admin), new_totp_secret(), ex=600)
    return RedirectResponse("/admin/security", status_code=303)


@router.post("/security/totp/confirm")
async def totp_confirm(
    request: Request,
    admin: Moderator,
    ctx: Ctx,
    session: Session,
    code: Annotated[str, Form(max_length=8)],
) -> Response:
    secret = await ctx.redis.get(_pending_key(admin))
    if not secret or not verify_totp(secret, code):
        return RedirectResponse("/admin/security?e=1", status_code=303)
    target = await AdminRepository(session).get(admin.admin.id)
    assert target is not None
    target.totp_secret = secret
    await ctx.redis.delete(_pending_key(admin))
    await AuditRepository(session).add(
        admin_id=target.id,
        action="admin.totp_enabled",
        entity="admin",
        entity_id=target.id,
        ip=client_ip(request),
    )
    await session.commit()
    return RedirectResponse("/admin/security", status_code=303)


@router.post("/security/totp/disable")
async def totp_disable(
    request: Request, admin: Moderator, session: Session, code: Annotated[str, Form(max_length=8)]
) -> Response:
    target = await AdminRepository(session).get(admin.admin.id)
    assert target is not None
    if not target.totp_secret or not verify_totp(target.totp_secret, code):
        return RedirectResponse("/admin/security?e=1", status_code=303)
    target.totp_secret = None
    await AuditRepository(session).add(
        admin_id=target.id,
        action="admin.totp_disabled",
        entity="admin",
        entity_id=target.id,
        ip=client_ip(request),
    )
    await session.commit()
    return RedirectResponse("/admin/security", status_code=303)


@router.post("/security/password")
async def change_password(
    request: Request,
    admin: Moderator,
    session: Session,
    current: Annotated[str, Form(max_length=256)],
    new: Annotated[str, Form(min_length=12, max_length=256)],
) -> Response:
    target = await AdminRepository(session).get(admin.admin.id)
    assert target is not None
    if not target.password_hash or not verify_password(current, target.password_hash):
        return RedirectResponse("/admin/security?e=1", status_code=303)
    target.password_hash = hash_password(new)
    await AuditRepository(session).add(
        admin_id=target.id,
        action="admin.password_changed",
        entity="admin",
        entity_id=target.id,
        ip=client_ip(request),
    )
    await session.commit()
    return RedirectResponse(
        "/admin/security",
        status_code=303,
        headers={"X-Toast": quote(gettext(admin.lang, "common.saved"))},
    )
