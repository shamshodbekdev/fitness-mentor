"""Test fixtures: an isolated Postgres schema per run, fakeredis, recording notifier, ASGI client."""

from __future__ import annotations

import json
import os
import re
import time
import uuid
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from fakeredis import FakeAsyncRedis

SCHEMA = os.environ.setdefault("FM_TEST_SCHEMA", f"test_{uuid.uuid4().hex[:10]}")
os.environ.setdefault("BOT_TOKEN", "123456:TEST-token-not-real-aaaaaaaaaaaaaaaaaaaaa")
os.environ["DB_SCHEMA"] = SCHEMA
os.environ["ENVIRONMENT"] = "test"
os.environ["PAYMENT_MODE"] = "demo"
os.environ["PUBLIC_URL"] = "https://app.example.test"
os.environ.setdefault("JWT_SECRET", "test-jwt-secret-test-jwt-secret-000000000001")
os.environ.setdefault("MEDIA_SIGNING_KEY", "test-media-key-test-media-key-0000000000001")
os.environ.setdefault("ADMIN_SESSION_SECRET", "test-session-test-session-0000000000000001")
os.environ["ADMIN_BOOTSTRAP_CODE"] = "bootstrap-test-code"
os.environ["ADMIN_IDS"] = ""
os.environ["SUPERADMIN_IDS"] = ""

import httpx  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine  # noqa: E402

from app.core.config import Settings, get_settings  # noqa: E402
from app.core.context import AppContext  # noqa: E402
from app.core.security import sign_init_data  # noqa: E402
from app.models import Base, Payment, User  # noqa: E402
from app.models.enums import AdminRole  # noqa: E402
from app.services.admin import AdminService  # noqa: E402


class RecordingNotifier:
    def __init__(self) -> None:
        self.calls: list[tuple[str, Any]] = []

    async def payment_approved(self, user: User) -> None:
        self.calls.append(("approved", user.id))

    async def payment_rejected(self, user: User, reason: str) -> None:
        self.calls.append(("rejected", (user.id, reason)))

    async def access_granted(self, user: User) -> None:
        self.calls.append(("granted", user.id))

    async def payment_decided(self, payment: Payment, user: User, admin_name: str) -> None:
        self.calls.append(("decided", payment.id))

    async def new_receipt(self, payment: Payment, user: User) -> None:
        self.calls.append(("receipt", payment.id))


@pytest.fixture(scope="session")
def settings(tmp_path_factory: pytest.TempPathFactory) -> Settings:
    get_settings.cache_clear()
    os.environ["MEDIA_ROOT"] = str(tmp_path_factory.mktemp("media"))
    return get_settings()


@pytest.fixture(scope="session", autouse=True)
async def schema(settings: Settings) -> AsyncIterator[str]:
    admin_engine = create_async_engine(settings.database_url)
    async with admin_engine.begin() as conn:
        await conn.execute(text(f'CREATE SCHEMA "{SCHEMA}"'))
    from app.core.db import build_engine

    engine = build_engine(settings)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await engine.dispose()
    try:
        yield SCHEMA
    finally:
        async with admin_engine.begin() as conn:
            await conn.execute(text(f'DROP SCHEMA "{SCHEMA}" CASCADE'))
        await admin_engine.dispose()


@pytest.fixture(scope="session")
async def ctx(settings: Settings, schema: str) -> AsyncIterator[AppContext]:
    context = AppContext.build(settings, FakeAsyncRedis(decode_responses=True))
    context.bot_disabled = True
    context.bot_username = "test_bot"
    context.notifier = RecordingNotifier()

    async def _enqueue(job: str, *args: object, job_id: str | None = None) -> None:
        context.enqueued.append((job, args))  # type: ignore[attr-defined]

    context.enqueued = []  # type: ignore[attr-defined]
    context.enqueue = _enqueue  # type: ignore[method-assign]
    yield context
    await context.db.dispose()


@pytest.fixture(scope="session", autouse=True)
async def seeded(ctx: AppContext) -> None:
    """Load the real demo content once (exercises, nutrition, supplements, farma)."""
    from scripts import seed as seed_module

    async with ctx.db.session() as s:
        from app.services.app_settings import AppSettingsService

        await AppSettingsService(s).ensure_defaults()
        goals: dict[str, Any] = {}
        from app.models import FarmaCourse, Goal, SupplementGuide
        from app.models.enums import FarmaSection, FarmaTier

        for order, (slug, kind, t_uz, t_ru, s_uz, s_ru) in enumerate(seed_module.GOALS, start=1):
            g = Goal(
                slug=slug,
                kind=kind,
                title_uz=t_uz,
                title_ru=t_ru,
                subtitle_uz=s_uz,
                subtitle_ru=s_ru,
                order=order,
            )
            s.add(g)
            goals[slug] = g
        await s.flush()
        for tpl in seed_module.PROGRAMS:
            await seed_module._seed_program(s, goals[tpl.goal_slug], tpl)
        await seed_module._seed_nutrition(s, goals)
        for order, sup in enumerate(seed_module.SUPPLEMENTS, start=1):
            s.add(SupplementGuide(order=order, **sup._asdict()))
        for section in FarmaSection:
            for tier in FarmaTier:
                s.add(
                    FarmaCourse(
                        section=section,
                        tier=tier,
                        title_uz="t",
                        title_ru="t",
                        body_uz="b",
                        body_ru="b",
                    )
                )
        await s.commit()


@pytest.fixture
async def session(ctx: AppContext) -> AsyncIterator[AsyncSession]:
    async with ctx.db.session() as s:
        yield s


@pytest.fixture
async def app(ctx: AppContext) -> Any:
    from app.main import create_app

    application = create_app(ctx.settings, ctx)
    application.state.ctx = ctx
    return application


@pytest.fixture
async def client(app: Any) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


_counter = iter(range(10_000_000, 99_000_000))


def init_data_for(
    settings: Settings, tg_id: int, *, lang: str = "uz", auth_date: int | None = None
) -> str:
    user = {"id": tg_id, "first_name": "Test", "username": f"u{tg_id}", "language_code": lang}
    return sign_init_data(
        {
            "auth_date": str(auth_date or int(time.time())),
            "query_id": "q",
            "user": json.dumps(user),
        },
        settings.bot_token.get_secret_value(),
    )


@pytest.fixture
async def auth(client: httpx.AsyncClient, settings: Settings) -> dict[str, Any]:
    """A fresh Mini App user: returns headers, user id and tg id."""
    tg_id = next(_counter)
    r = await client.post(
        "/api/v1/auth/telegram", json={"init_data": init_data_for(settings, tg_id)}
    )
    assert r.status_code == 200, r.text
    body = r.json()
    return {
        "headers": {"Authorization": f"Bearer {body['token']}"},
        "user_id": body["me"]["id"],
        "tg_id": tg_id,
    }


def media_root() -> Path:
    return Path(os.environ["MEDIA_ROOT"])


PASSWORD = "unit-test-only-password-1"


@pytest.fixture
async def admin_client(app: Any, ctx: AppContext) -> AsyncIterator[httpx.AsyncClient]:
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
