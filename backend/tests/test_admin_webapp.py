"""Admin panel inside Telegram: initData login, replay protection, pinned superadmins."""

from __future__ import annotations

import time
from collections.abc import AsyncIterator
from itertools import count
from typing import Any

import httpx
import pytest
from fastapi.responses import Response
from sqlalchemy import select

from app.admin.session import COOKIE, set_admin_cookie
from app.core.context import AppContext
from app.models import AdminUser, AuditLog
from app.models.enums import AdminRole
from app.services.admin import AdminService
from app.services.errors import Invalid
from tests.conftest import _csrf, init_data_for

_ids = count(72_000_001)
_ips = count(1)
UA = "Mozilla/5.0 TelegramTest/1.0"


def _headers() -> dict[str, str]:
    return {"x-forwarded-for": f"198.51.100.{next(_ips) % 250}", "user-agent": UA}


@pytest.fixture
async def web(app: Any) -> AsyncIterator[httpx.AsyncClient]:
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="https://test"
    ) as c:
        yield c


async def _make_admin(ctx: AppContext, role: AdminRole, *, active: bool = True) -> int:
    tg_id = next(_ids)
    async with ctx.db.session() as s:
        s.add(AdminUser(role=role, tg_id=tg_id, display_name=f"A{tg_id}", is_active=active))
        await s.commit()
    return tg_id


async def _audit(ctx: AppContext, action: str, tg_id: int) -> list[AuditLog]:
    async with ctx.db.session() as s:
        rows = await s.scalars(select(AuditLog).where(AuditLog.action == action))
        return [a for a in rows if a.data.get("telegram_id") == tg_id]


async def test_entry_page_loads_telegram_script(web: httpx.AsyncClient) -> None:
    r = await web.get("/admin/tg")
    assert r.status_code == 200
    assert "telegram.org/js/telegram-web-app.js" in r.text
    assert "/admin/static/js/tg-login.js" in r.text
    js = await web.get("/admin/static/js/tg-login.js")
    assert js.status_code == 200 and "/admin/tg/auth" in js.text
    assert "x-frame-options" not in r.headers  # web.telegram.org embeds WebApps in an iframe
    assert "https://web.telegram.org" in r.headers["content-security-policy"]


async def test_admin_logs_in_with_init_data(web: httpx.AsyncClient, ctx: AppContext) -> None:
    tg_id = await _make_admin(ctx, AdminRole.MODERATOR)
    headers = _headers()
    r = await web.post(
        "/admin/tg/auth?lang=uz",
        json={"init_data": init_data_for(ctx.settings, tg_id)},
        headers=headers,
    )
    assert r.status_code == 200, r.text
    assert r.json() == {"redirect": "/admin/"}
    set_cookie = r.headers.get_list("set-cookie")
    assert any(c.startswith(f"{COOKIE}=") and "HttpOnly" in c for c in set_cookie)
    assert any(c.startswith("fm_admin_tg=1") for c in set_cookie)

    page = await web.get("/admin/")
    assert page.status_code == 200
    assert 'class="tg"' in page.text and "telegram-web-app.js" in page.text
    assert "Boshqaruv paneli" in page.text  # language taken from Telegram
    # Role-based permissions apply exactly as before: a moderator cannot open settings.
    assert (await web.get("/admin/settings")).status_code == 403

    [entry] = await _audit(ctx, "admin.login_webapp", tg_id)
    assert entry.channel == "webapp"
    assert entry.ip == headers["x-forwarded-for"]
    assert entry.data["user_agent"] == UA


async def test_non_admin_is_rejected(web: httpx.AsyncClient, ctx: AppContext) -> None:
    tg_id = next(_ids)
    r = await web.post(
        "/admin/tg/auth", json={"init_data": init_data_for(ctx.settings, tg_id)}, headers=_headers()
    )
    assert r.status_code == 403 and r.json() == {"error": "denied"}
    assert COOKIE not in r.headers.get("set-cookie", "")
    assert (await web.get("/admin/")).status_code == 303
    [entry] = await _audit(ctx, "admin.login_webapp_denied", tg_id)
    assert entry.data["reason"] == "not_admin"


async def test_inactive_admin_is_rejected(web: httpx.AsyncClient, ctx: AppContext) -> None:
    tg_id = await _make_admin(ctx, AdminRole.ADMIN, active=False)
    r = await web.post(
        "/admin/tg/auth", json={"init_data": init_data_for(ctx.settings, tg_id)}, headers=_headers()
    )
    assert r.status_code == 403 and r.json() == {"error": "denied"}


async def test_replayed_init_data_is_rejected(app: Any, ctx: AppContext) -> None:
    tg_id = await _make_admin(ctx, AdminRole.ADMIN)
    init_data = init_data_for(ctx.settings, tg_id)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="https://test") as first:
        ok = await first.post("/admin/tg/auth", json={"init_data": init_data}, headers=_headers())
        assert ok.status_code == 200
        # A reload inside the same WebApp launch re-sends the same initData: still fine,
        # because this browser already holds that admin's session.
        again = await first.post(
            "/admin/tg/auth", json={"init_data": init_data}, headers=_headers()
        )
        assert again.status_code == 200
    async with httpx.AsyncClient(transport=transport, base_url="https://test") as attacker:
        r = await attacker.post("/admin/tg/auth", json={"init_data": init_data}, headers=_headers())
        assert r.status_code == 403 and r.json() == {"error": "expired"}
        assert (await attacker.get("/admin/")).status_code == 303
    [entry] = await _audit(ctx, "admin.login_webapp_denied", tg_id)
    assert entry.data["reason"] == "replay"


async def test_stale_or_forged_init_data_is_rejected(
    web: httpx.AsyncClient, ctx: AppContext
) -> None:
    tg_id = await _make_admin(ctx, AdminRole.SUPERADMIN)
    stale = init_data_for(ctx.settings, tg_id, auth_date=int(time.time()) - 3601)
    r = await web.post("/admin/tg/auth", json={"init_data": stale}, headers=_headers())
    assert r.status_code == 403 and r.json() == {"error": "expired"}  # admin limit is 1 hour

    forged = init_data_for(ctx.settings, tg_id).replace("hash=", "hash=0")
    r = await web.post("/admin/tg/auth", json={"init_data": forged}, headers=_headers())
    assert r.status_code == 403
    assert (await web.get("/admin/")).status_code == 303


async def test_session_expiry_inside_telegram_returns_to_entry(
    web: httpx.AsyncClient, ctx: AppContext
) -> None:
    tg_id = await _make_admin(ctx, AdminRole.ADMIN)
    await web.post(
        "/admin/tg/auth", json={"init_data": init_data_for(ctx.settings, tg_id)}, headers=_headers()
    )
    csrf = _csrf((await web.get("/admin/")).text)
    out = await web.post("/admin/logout", data={"csrf": csrf})
    assert out.headers["location"] == "/admin/tg?out=1"
    r = await web.get("/admin/payments")
    assert r.status_code == 303 and r.headers["location"] == "/admin/tg"


def test_webapp_cookie_is_cross_site_in_production() -> None:
    resp = Response()
    set_admin_cookie(resp, COOKIE, "tok", secure=True, webapp=True)
    cookie = resp.headers["set-cookie"].lower()
    for attr in ("samesite=none", "secure", "httponly", "partitioned", "path=/admin"):
        assert attr in cookie
    browser = Response()
    set_admin_cookie(browser, COOKIE, "tok", secure=True, webapp=False)
    assert "samesite=strict" in browser.headers["set-cookie"].lower()


# --- SUPERADMIN_IDS ----------------------------------------------------------------------------


async def test_superadmin_ids_sync_and_cannot_be_demoted(
    admin_client: httpx.AsyncClient, ctx: AppContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    pinned_new, pinned_demoted = next(_ids), await _make_admin(ctx, AdminRole.MODERATOR)
    async with ctx.db.session() as s:
        row = await s.scalar(select(AdminUser).where(AdminUser.tg_id == pinned_demoted))
        assert row is not None
        row.is_active = False
        await s.commit()
    settings = ctx.settings.model_copy(
        update={"superadmin_ids_raw": f"{pinned_new}, {pinned_demoted}"}
    )
    assert settings.superadmin_ids == [pinned_new, pinned_demoted]
    monkeypatch.setattr(ctx, "settings", settings)

    from app.main import sync_superadmins

    await sync_superadmins(ctx)
    await sync_superadmins(ctx)  # idempotent
    async with ctx.db.session() as s:
        rows = (
            await s.scalars(
                select(AdminUser).where(AdminUser.tg_id.in_([pinned_new, pinned_demoted]))
            )
        ).all()
        assert len(rows) == 2
        assert all(a.role is AdminRole.SUPERADMIN and a.is_active for a in rows)
        target_id = next(a.id for a in rows if a.tg_id == pinned_demoted)

    page = await admin_client.get("/admin/settings")
    csrf = _csrf(page.text)
    assert f"/admin/settings/admins/{target_id}/toggle" not in page.text  # no pause button
    r = await admin_client.post(f"/admin/settings/admins/{target_id}/toggle", data={"csrf": csrf})
    assert r.status_code == Invalid.status_code
    r = await admin_client.post(
        "/admin/settings/admins",
        data={"csrf": csrf, "tg_id": str(pinned_demoted), "role": "moderator"},
    )
    assert r.status_code == Invalid.status_code
    async with ctx.db.session() as s:
        row = await s.get(AdminUser, target_id)
        assert row is not None and row.role is AdminRole.SUPERADMIN and row.is_active

    # A pinned superadmin can log in through the WebApp right away.
    async with ctx.db.session() as s:
        assert (await AdminService(s, ctx.redis, settings).admin_for_tg(pinned_new)) is not None


def test_admin_templates_have_no_inline_javascript() -> None:
    """Production CSP is script-src 'self' https://telegram.org: inline code would be blocked."""
    import re
    from pathlib import Path

    import app.admin

    inline = re.compile(
        r'<script(?![^>]*\b(?:src=|type="application/json"))[^>]*>|\son[a-z]+=', re.I
    )
    root = Path(app.admin.__file__).parent / "templates"
    offenders = [
        f"{path.relative_to(root)}: {m.group(0)}"
        for path in root.rglob("*.html")
        for m in inline.finditer(path.read_text())
    ]
    assert offenders == []
