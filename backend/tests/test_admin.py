import re
from typing import Any

import httpx
import pyotp
import pytest

from app.core.context import AppContext
from app.models import AdminUser, User
from app.models.enums import AdminRole, PaymentStatus
from app.services.admin import AdminService
from app.services.payments import PaymentService, ReceiptIn

PASSWORD = "unit-test-only-password-1"


@pytest.fixture
async def admin_client(app: Any, ctx: AppContext) -> Any:
    await ctx.redis.flushall()  # isolate login rate limits between tests
    async with ctx.db.session() as s:
        await AdminService(s, None, ctx.settings).create_or_reset_web_admin(
            "root", PASSWORD, AdminRole.SUPERADMIN
        )
        await s.commit()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="https://test") as c:
        await _login(c, "root", PASSWORD)
        yield c


async def _login(
    c: httpx.AsyncClient, username: str, password: str, totp: str | None = None
) -> httpx.Response:
    page = await c.get("/admin/login")
    token = re.search(r'name="login_csrf" value="([^"]+)"', page.text).group(1)  # type: ignore[union-attr]
    data = {"username": username, "password": password, "login_csrf": token}
    if totp:
        data["totp"] = totp
    return await c.post("/admin/login", data=data)


def _csrf(html: str) -> str:
    return re.search(r'"X-CSRF-Token": "([^"]+)"', html).group(1)  # type: ignore[union-attr]


async def test_login_required_and_failed_login(app: Any, ctx: AppContext) -> None:
    await ctx.redis.flushall()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="https://test"
    ) as c:
        r = await c.get("/admin/")
        assert r.status_code == 303 and r.headers["location"] == "/admin/login"
        r = await c.get("/admin/", headers={"HX-Request": "true"})
        assert r.headers["hx-redirect"] == "/admin/login"
        r = await _login(c, "root", "wrong-password")
        assert r.status_code == 401
        r = await c.post(
            "/admin/login", data={"username": "x", "password": "y", "login_csrf": "forged"}
        )
        assert r.status_code == 401


@pytest.mark.parametrize(
    "path",
    [
        "/admin/",
        "/admin/payments",
        "/admin/payments?status=",
        "/admin/users",
        "/admin/users?q=1&paid=0",
        "/admin/content",
        "/admin/content/goals/mass",
        "/admin/nutrition",
        "/admin/supplements",
        "/admin/farma",
        "/admin/broadcasts",
        "/admin/settings",
        "/admin/audit",
        "/admin/security",
        "/admin/users/export.csv",
    ],
)
async def test_pages_render(admin_client: httpx.AsyncClient, path: str) -> None:
    r = await admin_client.get(path)
    assert r.status_code == 200, r.text[:500]
    assert r.headers.get("x-frame-options") == "DENY"


async def test_csrf_enforced(admin_client: httpx.AsyncClient) -> None:
    r = await admin_client.post("/admin/settings", data={"price_uzs": "1000"})
    assert r.status_code == 403


async def test_content_editing_and_reorder(admin_client: httpx.AsyncClient) -> None:
    html = (await admin_client.get("/admin/content/goals/mass")).text
    csrf = _csrf(html)
    day_id = re.search(r"/admin/content/days/(\d+)", html).group(1)  # type: ignore[union-attr]
    day = (await admin_client.get(f"/admin/content/days/{day_id}")).text
    ids = [int(x) for x in re.findall(r'data-id="(\d+)"', day)]
    r = await admin_client.post(
        f"/admin/content/days/{day_id}/reorder",
        json={"ids": ids[::-1]},
        headers={"X-CSRF-Token": csrf},
    )
    assert r.status_code == 200
    r = await admin_client.post(
        f"/admin/content/days/{day_id}/reorder",
        json={"ids": ids[:-1]},
        headers={"X-CSRF-Token": csrf},
    )
    assert r.status_code == 422
    ex = ids[-1]  # a paid exercise: leave the free trial exercise untouched
    assert (await admin_client.get(f"/admin/content/exercises/{ex}")).status_code == 200
    r = await admin_client.post(
        f"/admin/content/exercises/{ex}",
        data={
            "csrf": csrf,
            "title_uz": "Yangi",
            "title_ru": "Новое",
            "sets": "5",
            "reps": "5",
            "rest_seconds": "90",
            "description_uz": "",
            "description_ru": "d",
        },
    )
    assert r.status_code == 303
    assert "Новое" in (await admin_client.get(f"/admin/content/exercises/{ex}")).text
    r = await admin_client.post(
        f"/admin/content/days/{day_id}/reorder", json={"ids": ids}, headers={"X-CSRF-Token": csrf}
    )
    assert r.status_code == 200


async def test_settings_update_changes_price(
    admin_client: httpx.AsyncClient, client: httpx.AsyncClient, auth: dict[str, Any]
) -> None:
    csrf = _csrf((await admin_client.get("/admin/settings")).text)
    r = await admin_client.post(
        "/admin/settings",
        data={
            "csrf": csrf,
            "price_uzs": "199000",
            "card_brand_0": "Humo",
            "card_number_0": "9860 1111 2222 3333",
            "card_holder_0": "TRAINER",
        },
    )
    assert r.status_code == 303
    pw = (await client.get("/api/v1/paywall", headers=auth["headers"])).json()
    assert pw["price"] == 199000
    co = (await client.get("/api/v1/payments/checkout", headers=auth["headers"])).json()
    assert co["cards"] == [{"brand": "Humo", "number": "9860 1111 2222 3333", "holder": "TRAINER"}]
    await admin_client.post(
        "/admin/settings",
        data={
            "csrf": csrf,
            "price_uzs": "220000",
            "card_brand_0": "Uzcard",
            "card_number_0": "8600 0000 0000 0000",
            "card_holder_0": "DEMO CARDHOLDER",
        },
    )


async def test_web_payment_decision_notifies_and_syncs(
    admin_client: httpx.AsyncClient, ctx: AppContext, auth: dict[str, Any]
) -> None:
    async with ctx.db.session() as s:
        user = await s.get(User, auth["user_id"])
        assert user is not None
        p = await PaymentService(s, ctx.redis, ctx.settings).submit_receipt(
            user,
            ReceiptIn(
                kind="photo", file_id="web1", file_unique_id="web-u1", mime="image/jpeg", size=10
            ),
        )
        await s.commit()
    page = await admin_client.get("/admin/payments")
    assert f'id="pay-{p.id}"' in page.text
    csrf = _csrf(page.text)
    ctx.notifier.calls.clear()  # type: ignore[attr-defined]
    r = await admin_client.post(
        f"/admin/payments/{p.id}/decide",
        data={"action": "approve"},
        headers={"X-CSRF-Token": csrf, "HX-Request": "true"},
    )
    assert r.status_code == 200 and "pay.status" not in r.text
    assert ("approved", auth["user_id"]) in ctx.notifier.calls  # type: ignore[attr-defined]
    assert ("decided", p.id) in ctx.notifier.calls  # type: ignore[attr-defined]
    async with ctx.db.session() as s:
        assert (
            await PaymentService(s, ctx.redis, ctx.settings).repo.get(p.id)
        ).status is PaymentStatus.APPROVED  # type: ignore[union-attr]
    audit = (await admin_client.get("/admin/audit")).text
    assert "payment.approved" in audit


async def test_user_actions(
    admin_client: httpx.AsyncClient, auth: dict[str, Any], client: httpx.AsyncClient
) -> None:
    page = await admin_client.get(f"/admin/users/{auth['user_id']}")
    csrf = _csrf(page.text)
    r = await admin_client.post(
        f"/admin/users/{auth['user_id']}/action",
        data={"action": "grant"},
        headers={"X-CSRF-Token": csrf},
    )
    assert r.status_code == 200
    assert (await client.get("/api/v1/me", headers=auth["headers"])).json()["has_access"] is True
    await admin_client.post(
        f"/admin/users/{auth['user_id']}/action",
        data={"action": "revoke"},
        headers={"X-CSRF-Token": csrf},
    )
    assert (await client.get("/api/v1/me", headers=auth["headers"])).json()["has_access"] is False
    await admin_client.post(
        f"/admin/users/{auth['user_id']}/action",
        data={"action": "ban"},
        headers={"X-CSRF-Token": csrf},
    )
    assert (await client.get("/api/v1/me", headers=auth["headers"])).status_code == 403
    csv = await admin_client.get("/admin/users/export.csv")
    assert csv.text.startswith("id,tg_id")


async def test_broadcast_create_enqueues_job(
    admin_client: httpx.AsyncClient, ctx: AppContext
) -> None:
    csrf = _csrf((await admin_client.get("/admin/broadcasts")).text)
    ctx.enqueued.clear()  # type: ignore[attr-defined]
    r = await admin_client.post(
        "/admin/broadcasts", data={"csrf": csrf, "text": "<b>Hi</b>", "segment": "all"}
    )
    assert r.status_code == 303
    assert ctx.enqueued and ctx.enqueued[0][0] == "run_broadcast"  # type: ignore[attr-defined]


async def test_totp_flow_and_role_guard(app: Any, ctx: AppContext) -> None:
    await ctx.redis.flushall()
    async with ctx.db.session() as s:
        await AdminService(s, None, ctx.settings).create_or_reset_web_admin(
            "mod", PASSWORD, AdminRole.MODERATOR
        )
        await s.commit()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="https://test"
    ) as c:
        assert (await _login(c, "mod", PASSWORD)).status_code == 303
        assert (
            await c.get("/admin/settings")
        ).status_code == 403  # moderators cannot change settings
        assert (await c.get("/admin/payments")).status_code == 200
        csrf = _csrf((await c.get("/admin/security")).text)
        await c.post("/admin/security/totp/start", data={"csrf": csrf})
        secret = re.search(
            r"break-all\">([A-Z2-7]{16,})<", (await c.get("/admin/security")).text
        ).group(1)  # type: ignore[union-attr]
        assert (
            await c.post(
                "/admin/security/totp/confirm",
                data={"csrf": csrf, "code": pyotp.TOTP(secret).now()},
            )
        ).status_code == 303
        await c.post("/admin/logout", data={"csrf": csrf})
        assert (await c.get("/admin/")).status_code == 303
        r = await _login(c, "mod", PASSWORD)
        assert r.status_code == 200 and 'name="totp"' in r.text  # second factor requested
        assert (await _login(c, "mod", PASSWORD, pyotp.TOTP(secret).now())).status_code == 303


async def test_bootstrap_code_is_single_use(ctx: AppContext) -> None:
    from app.services.errors import Forbidden

    async with ctx.db.session() as s:
        svc = AdminService(s, ctx.redis, ctx.settings)
        with pytest.raises(Forbidden):
            await svc.redeem_bootstrap(111, "A", "wrong")
        admin = await svc.redeem_bootstrap(111, "A", "bootstrap-test-code")
        await s.commit()
        assert (
            isinstance(admin, AdminUser)
            and admin.role is AdminRole.SUPERADMIN
            and admin.tg_id == 111
        )
        with pytest.raises(Forbidden):
            await svc.redeem_bootstrap(222, "B", "bootstrap-test-code")
        assert await svc.error_chat_id() == 111
