import asyncio
from typing import Any

import httpx
import pytest

from app.core.context import AppContext
from app.models import User
from app.models.enums import PaymentStatus
from app.services.access import AccessService
from app.services.errors import Conflict, Invalid, NotFound
from app.services.payments import PaymentService, ReceiptIn

_n = iter(range(1, 10_000))


def receipt(**over: Any) -> ReceiptIn:
    i = next(_n)
    base = {
        "kind": "photo",
        "file_id": f"f{i}",
        "file_unique_id": f"u{i}",
        "mime": "image/jpeg",
        "size": 1000,
        "phash": f"{i:016x}",
    }
    base.update(over)
    return ReceiptIn(**base)


async def _user(ctx: AppContext, auth: dict[str, Any]) -> User:
    async with ctx.db.session() as s:
        u = await s.get(User, auth["user_id"])
        assert u is not None
        return u


async def test_full_payment_flow(
    ctx: AppContext, auth: dict[str, Any], client: httpx.AsyncClient
) -> None:
    user = await _user(ctx, auth)
    async with ctx.db.session() as s:
        svc = PaymentService(s, ctx.redis, ctx.settings)
        payment = await svc.submit_receipt(user, receipt())
        await s.commit()
        assert (
            payment.status is PaymentStatus.PENDING
            and payment.amount == 220000
            and payment.mode == "demo"
        )
        with pytest.raises(Conflict, match="already_pending"):
            await svc.submit_receipt(user, receipt())
    status = (await client.get("/api/v1/payments/status", headers=auth["headers"])).json()
    assert status["status"] == "pending"

    async with ctx.db.session() as s:
        decision = await PaymentService(s, ctx.redis, ctx.settings).approve(
            payment.id, admin_id=None, channel="bot"
        )
        await s.commit()
        assert decision.changed and decision.payment.status is PaymentStatus.APPROVED
        again = await PaymentService(s, ctx.redis, ctx.settings).approve(
            payment.id, admin_id=None, channel="web"
        )
        assert not again.changed
        rejected_late = await PaymentService(s, ctx.redis, ctx.settings).reject(
            payment.id, admin_id=None, reason="x", channel="web"
        )
        assert not rejected_late.changed and rejected_late.payment.status is PaymentStatus.APPROVED
        await AccessService(s, ctx.redis).invalidate(user.id)
        assert await AccessService(s, ctx.redis).has_full_access(user.id)

    h = auth["headers"]
    assert (await client.get("/api/v1/me", headers=h)).json()["has_access"] is True
    prog = (await client.get("/api/v1/programs/mass", headers=h)).json()
    assert prog["has_access"] and prog["weeks"][0]["open"] and not prog["weeks"][1]["open"]
    day = (await client.get("/api/v1/programs/mass/weeks/1/days/1", headers=h)).json()
    assert [e["state"] for e in day["exercises"][:3]] == ["current", "locked", "locked"]
    assert day["exercises"][1]["lock"] == "sequence"
    assert len((await client.get("/api/v1/nutrition/mass", headers=h)).json()["days"]) == 7
    assert (await client.get("/api/v1/nutrition/mass/shopping-list", headers=h)).json()["items"]
    assert (await client.get("/api/v1/farma", headers=h)).json()["locked"] is False

    async with ctx.db.session() as s:
        with pytest.raises(Conflict, match="already_paid"):
            await PaymentService(s, ctx.redis, ctx.settings).submit_receipt(user, receipt())


async def test_reject_then_resubmit_and_duplicates(ctx: AppContext, auth: dict[str, Any]) -> None:
    user = await _user(ctx, auth)
    first = receipt()
    async with ctx.db.session() as s:
        svc = PaymentService(s, ctx.redis, ctx.settings)
        p = await svc.submit_receipt(user, first)
        await s.commit()
        d = await svc.reject(p.id, admin_id=None, reason="Unreadable", channel="web")
        await s.commit()
        assert d.changed and d.payment.reject_reason == "Unreadable"
        # a rejected receipt may be re-sent, a pending/approved one may not
        other = receipt()
        p2 = await svc.submit_receipt(user, other)
        await s.commit()
    async with ctx.db.session() as s:
        intruder = await _user(ctx, auth)
        with pytest.raises(Conflict):
            await PaymentService(s, ctx.redis, ctx.settings).submit_receipt(
                intruder, receipt(phash=other.phash)
            )
    assert p2.status is PaymentStatus.PENDING


async def test_duplicate_image_detected_across_users(
    ctx: AppContext, client: httpx.AsyncClient, settings: Any
) -> None:
    from tests.conftest import init_data_for

    users = []
    for tg in (88_000_001, 88_000_002):
        r = await client.post(
            "/api/v1/auth/telegram", json={"init_data": init_data_for(settings, tg)}
        )
        users.append(r.json()["me"]["id"])
    shared = receipt()
    async with ctx.db.session() as s:
        u1 = await s.get(User, users[0])
        u2 = await s.get(User, users[1])
        svc = PaymentService(s, ctx.redis, ctx.settings)
        await svc.submit_receipt(u1, shared)
        await s.commit()
        with pytest.raises(Conflict, match="duplicate_receipt"):
            await svc.submit_receipt(u2, receipt(phash=shared.phash))


async def test_receipt_validation(ctx: AppContext, auth: dict[str, Any]) -> None:
    user = await _user(ctx, auth)
    async with ctx.db.session() as s:
        svc = PaymentService(s, ctx.redis, ctx.settings)
        with pytest.raises(Invalid, match="receipt_type"):
            await svc.submit_receipt(user, receipt(mime="application/zip"))
        with pytest.raises(Invalid, match="receipt_size"):
            await svc.submit_receipt(user, receipt(size=50 * 1024 * 1024))
        with pytest.raises(NotFound):
            await svc.approve(999_999, admin_id=None, channel="web")


async def test_concurrent_decisions_are_idempotent(ctx: AppContext, auth: dict[str, Any]) -> None:
    user = await _user(ctx, auth)
    async with ctx.db.session() as s:
        p = await PaymentService(s, ctx.redis, ctx.settings).submit_receipt(user, receipt())
        await s.commit()

    async def decide(approve: bool) -> bool:
        async with ctx.db.session() as s:
            svc = PaymentService(s, ctx.redis, ctx.settings)
            d = await (
                svc.approve(p.id, admin_id=None, channel="bot")
                if approve
                else svc.reject(p.id, admin_id=None, reason="r", channel="web")
            )
            await s.commit()
            return d.changed

    results = await asyncio.gather(decide(True), decide(False), decide(True))
    assert sum(results) == 1  # exactly one decision wins thanks to SELECT … FOR UPDATE
