"""Bot flows against aiogram's fake Telegram world (aiogram.test)."""

from __future__ import annotations

import io
from typing import Any

import pytest
from aiogram import Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.test import Blueprint, BotTestEnvironment, detach_router
from aiogram.types import BotCommandScopeChat, BotCommandScopeDefault
from PIL import Image, ImageDraw
from sqlalchemy import select, update

from app.bot.commands import sync_admin_scopes
from app.bot.factory import build_dispatcher, setup_bot_profile
from app.bot.handlers import admin as admin_handlers
from app.bot.handlers import user as user_handlers
from app.bot.notifier import BotNotifier
from app.core.context import AppContext
from app.models import AdminUser, Payment, User
from app.models.enums import AdminRole, PaymentStatus
from app.repositories.users import UserRepository

CUSTOMER_ID = 61_000_001
ADMIN_ID = 61_000_900
RECEIPT_FILE = "receipt-file-1"
RECEIPT_FILE_2 = "receipt-file-2"


def _jpeg(color: tuple[int, int, int]) -> bytes:
    """A structured image: perceptual hashes of flat colours would all be equal."""
    img = Image.new("RGB", (128, 128), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    offset = color[0] % 64
    for i in range(0, 128, 16):
        draw.rectangle((i, (i * 3 + offset) % 128, i + 12, 127), fill=color)
    buf = io.BytesIO()
    img.save(buf, "JPEG")
    return buf.getvalue()


@pytest.fixture
def bot_blueprint() -> Blueprint:
    bp = Blueprint()
    customer = bp.add_user("Ali", username="ali", language_code="ru", id=CUSTOMER_ID)
    admin = bp.add_user("Coach", username="coach", language_code="uz", id=ADMIN_ID)
    bp.add_private_chat(customer)
    bp.add_private_chat(admin)
    bp.add_file(RECEIPT_FILE, _jpeg((10, 200, 30)))
    bp.add_file(RECEIPT_FILE_2, _jpeg((240, 20, 200)))
    return bp


@pytest.fixture
async def bot_ctx(ctx: AppContext) -> AppContext:
    c = AppContext(
        settings=ctx.settings, db=ctx.db, redis=ctx.redis, storage=ctx.storage, media=ctx.media
    )
    c.bot_disabled = True
    c.bot_username = "test_bot"
    async with ctx.db.session() as s:
        existing = await s.scalar(select(AdminUser).where(AdminUser.tg_id == ADMIN_ID))
        if existing is None:
            s.add(AdminUser(role=AdminRole.SUPERADMIN, tg_id=ADMIN_ID, display_name="Coach"))
        # Other tests create bot admins whose chats do not exist in this fake world.
        await s.execute(
            update(AdminUser)
            .where(AdminUser.tg_id.is_not(None), AdminUser.tg_id != ADMIN_ID)
            .values(is_active=False)
        )
        await s.commit()
    await ctx.redis.flushall()
    return c


@pytest.fixture
def bot_dispatcher(bot_ctx: AppContext) -> Dispatcher:
    detach_router(admin_handlers.router)
    detach_router(user_handlers.router)
    return build_dispatcher(bot_ctx, storage=MemoryStorage())


@pytest.fixture
def env(bot_env: BotTestEnvironment, bot_ctx: AppContext) -> BotTestEnvironment:
    bot_ctx.bot = bot_env.bot
    bot_ctx.notifier = BotNotifier(bot_env.bot, bot_ctx.db, bot_ctx.redis, bot_ctx.settings)
    return bot_env


def _texts(chat: Any) -> list[str]:
    return [m.text or m.caption or "" for m in chat.messages if m.from_user and m.from_user.is_bot]


async def _db_user(ctx: AppContext, tg_id: int) -> User:
    async with ctx.db.session() as s:
        u = await UserRepository(s).get_by_tg_id(tg_id)
        assert u is not None
        return u


async def test_start_asks_language_then_greets(
    env: BotTestEnvironment, bot_ctx: AppContext
) -> None:
    user = env.user(CUSTOMER_ID).in_(CUSTOMER_ID)
    await user.send("/start")
    assert "Выберите язык" in _texts(user.chat)[-1]
    await user.click("lang:ru")
    greeting = [m for m in user.chat.messages if m.text and "Привет" in m.text][-1]
    button = greeting.reply_markup.inline_keyboard[0][0]  # type: ignore[union-attr]
    assert button.web_app is not None
    assert button.web_app.url == bot_ctx.settings.public_url
    assert (await _db_user(bot_ctx, CUSTOMER_ID)).lang.value == "ru"
    await user.send("/help")
    assert "Как это работает" in _texts(user.chat)[-1]


async def test_receipt_approve_flow(env: BotTestEnvironment, bot_ctx: AppContext) -> None:
    customer = env.user(CUSTOMER_ID).in_(CUSTOMER_ID)
    coach = env.user(ADMIN_ID).in_(ADMIN_ID)
    await customer.send("/language")
    await customer.click("lang:ru")
    await customer.send("/start receipt")
    assert "Отправьте чек" in _texts(customer.chat)[-1]
    await customer.send(
        fields={
            "photo": [
                {
                    "file_id": RECEIPT_FILE,
                    "file_unique_id": "uniq-1",
                    "width": 64,
                    "height": 64,
                    "file_size": 900,
                }
            ]
        }
    )
    assert "Чек получен" in _texts(customer.chat)[-1]

    admin_msg = coach.chat.messages[-1]
    assert admin_msg.photo and "#" in (admin_msg.caption or "")
    pay_id = int(admin_msg.reply_markup.inline_keyboard[0][0].callback_data.split(":")[2])  # type: ignore[union-attr]
    await coach.click(f"pay:ok:{pay_id}", message=admin_msg)
    assert "Оплата подтверждена" in _texts(customer.chat)[-1]
    edited = (
        coach.chat.messages[-1]
        if coach.chat.messages[-1].message_id == admin_msg.message_id
        else next(m for m in coach.chat.messages if m.message_id == admin_msg.message_id)
    )
    assert "✅" in (edited.caption or "")
    assert edited.reply_markup is None or not edited.reply_markup.inline_keyboard

    async with bot_ctx.db.session() as s:
        p = await s.get(Payment, pay_id)
        assert p is not None and p.status is PaymentStatus.APPROVED

    await customer.send("/start receipt")
    assert "уже есть полный доступ" in _texts(customer.chat)[-1]


async def test_receipt_validation_and_duplicates(
    env: BotTestEnvironment, bot_ctx: AppContext
) -> None:
    async with bot_ctx.db.session() as s:
        u = await UserRepository(s).get_by_tg_id(CUSTOMER_ID)
        if u is not None:
            from app.services.access import AccessService

            await AccessService(s, bot_ctx.redis).revoke(u.id, "test reset")
            await s.commit()
    customer = env.user(CUSTOMER_ID).in_(CUSTOMER_ID)
    await customer.send("/start receipt")
    await customer.send(
        fields={
            "document": {
                "file_id": RECEIPT_FILE,
                "file_unique_id": "uniq-2",
                "file_name": "chek.zip",
                "mime_type": "application/zip",
                "file_size": 900,
            }
        }
    )
    assert "Принимаются только" in _texts(customer.chat)[-1]
    await customer.send(
        fields={
            "photo": [
                {
                    "file_id": RECEIPT_FILE,
                    "file_unique_id": "uniq-3",
                    "width": 64,
                    "height": 64,
                    "file_size": 900,
                }
            ]
        }
    )
    # same picture as the approved receipt → perceptual hash duplicate
    assert "уже отправлялся" in _texts(customer.chat)[-1]


async def test_support_round_trip(env: BotTestEnvironment, bot_ctx: AppContext) -> None:
    customer = env.user(CUSTOMER_ID).in_(CUSTOMER_ID)
    coach = env.user(ADMIN_ID).in_(ADMIN_ID)
    await customer.send("/support")
    await customer.send("Когда будут новые видео?")
    assert "Сообщение отправлено" in _texts(customer.chat)[-1]
    forwarded = coach.chat.messages[-1]
    assert "Когда будут новые видео?" in (forwarded.text or "")
    await coach.send("На следующей неделе!", reply_to=forwarded)
    assert "На следующей неделе!" in _texts(customer.chat)[-1]


async def test_admin_menu_and_stats(env: BotTestEnvironment) -> None:
    coach = env.user(ADMIN_ID).in_(ADMIN_ID)
    await coach.send("/admin")
    menu = coach.chat.messages[-1]
    assert "Admin panel" in (menu.text or "") or "Админ" in (menu.text or "")
    await coach.click("adm:stats", message=menu)
    assert "👥" in _texts(coach.chat)[-1]
    customer = env.user(CUSTOMER_ID).in_(CUSTOMER_ID)
    await customer.send("/admin")
    assert "только" in _texts(customer.chat)[-1] or "faqat" in _texts(customer.chat)[-1]


async def test_reject_with_selected_reason(env: BotTestEnvironment, bot_ctx: AppContext) -> None:
    customer = env.user(CUSTOMER_ID).in_(CUSTOMER_ID)
    coach = env.user(ADMIN_ID).in_(ADMIN_ID)
    await customer.send("/start receipt")
    await customer.send(
        fields={
            "photo": [
                {
                    "file_id": RECEIPT_FILE_2,
                    "file_unique_id": "uniq-9",
                    "width": 64,
                    "height": 64,
                    "file_size": 900,
                }
            ]
        }
    )
    assert "Чек получен" in _texts(customer.chat)[-1]
    admin_msg = coach.chat.messages[-1]
    pay_id = int(admin_msg.reply_markup.inline_keyboard[0][1].callback_data.split(":")[2])  # type: ignore[union-attr]
    await coach.click(f"pay:no:{pay_id}", message=admin_msg)
    await coach.click(f"pay:rj:{pay_id}:1", message=admin_msg)
    last = _texts(customer.chat)[-1]
    assert "Оплата не подтверждена" in last
    assert "Неверная сумма" in last  # reason in the customer's language
    async with bot_ctx.db.session() as s:
        p = await s.get(Payment, pay_id)
        assert p is not None and p.status is PaymentStatus.REJECTED


async def test_admin_broadcast_wizard_enqueues_job(
    env: BotTestEnvironment, bot_ctx: AppContext
) -> None:
    jobs: list[tuple[str, tuple[object, ...], str | None]] = []

    async def fake_enqueue(job: str, *args: object, job_id: str | None = None) -> None:
        jobs.append((job, args, job_id))

    bot_ctx.enqueue = fake_enqueue  # type: ignore[method-assign]
    coach = env.user(ADMIN_ID).in_(ADMIN_ID)
    await coach.send("/admin")
    await coach.click("adm:bc", message=coach.chat.messages[-1])
    await coach.send("<b>Yangi dastur!</b>")
    await coach.send("bad button format")
    await coach.send("Ochish | https://example.com/app")
    await coach.click("bc:seg:all", message=coach.chat.messages[-1])
    preview = [
        m
        for m in coach.chat.messages
        if "Yangi dastur" in (m.text or m.caption or "") and m.from_user and m.from_user.is_bot
    ]
    assert preview, "preview message was sent"
    await coach.click("bc:send", message=coach.chat.messages[-1])
    assert jobs and jobs[0][0] == "run_broadcast"
    assert jobs[0][2] == f"broadcast:{jobs[0][1][0]}"


async def test_admin_find_user_grant_and_ban(env: BotTestEnvironment, bot_ctx: AppContext) -> None:
    customer = env.user(CUSTOMER_ID).in_(CUSTOMER_ID)
    await customer.send("/help")  # make sure the customer exists
    coach = env.user(ADMIN_ID).in_(ADMIN_ID)
    await coach.send("/admin")
    menu = coach.chat.messages[-1]
    await coach.click("adm:find", message=menu)
    await coach.send("@nobody_here")
    assert "topilmadi" in _texts(coach.chat)[-1] or "не найден" in _texts(coach.chat)[-1]
    await coach.click("adm:find", message=menu)
    await coach.send(str(CUSTOMER_ID))
    card = coach.chat.messages[-1]
    assert str(CUSTOMER_ID) in (card.text or "")
    user = await _db_user(bot_ctx, CUSTOMER_ID)
    from app.services.access import AccessService

    async with bot_ctx.db.session() as s:
        paid = await AccessService(s, bot_ctx.redis).has_full_access(user.id)
    action = "revoke" if paid else "grant"
    await coach.click(f"usr:{action}:{user.id}", message=card)
    async with bot_ctx.db.session() as s:
        await AccessService(s, bot_ctx.redis).invalidate(user.id)
        assert await AccessService(s, bot_ctx.redis).has_full_access(user.id) is (not paid)
    card = next(m for m in coach.chat.messages if m.message_id == card.message_id)
    await coach.click(f"usr:ban:{user.id}", message=card)
    assert (await _db_user(bot_ctx, CUSTOMER_ID)).is_banned
    await customer.send("/start")
    assert "заблокирован" in _texts(customer.chat)[-1] or "bloklangan" in _texts(customer.chat)[-1]
    card = next(m for m in coach.chat.messages if m.message_id == card.message_id)
    await coach.click(f"usr:unban:{user.id}", message=card)
    assert not (await _db_user(bot_ctx, CUSTOMER_ID)).is_banned


async def test_panel_command_only_for_admins(env: BotTestEnvironment, bot_ctx: AppContext) -> None:
    customer = env.user(CUSTOMER_ID).in_(CUSTOMER_ID)
    coach = env.user(ADMIN_ID).in_(ADMIN_ID)
    await customer.send("/language")
    await customer.click("lang:ru")
    before = len(_texts(customer.chat))
    await customer.send("/panel")
    assert len(_texts(customer.chat)) == before  # unknown command: no reply, no hint

    await coach.send("/panel")
    reply = [m for m in coach.chat.messages if m.text and "Admin panel" in m.text][-1]
    button = reply.reply_markup.inline_keyboard[0][0]  # type: ignore[union-attr]
    assert button.web_app is not None
    assert button.web_app.url == f"{bot_ctx.settings.public_url}/admin/tg"
    scoped = await env.bot.get_my_commands(
        scope=BotCommandScopeChat(chat_id=ADMIN_ID), language_code="uz"
    )
    assert "panel" in [c.command for c in scoped]


async def test_panel_visible_only_in_admin_chat_scopes(
    env: BotTestEnvironment, bot_ctx: AppContext
) -> None:
    bot = env.bot
    await setup_bot_profile(bot, bot_ctx.settings)
    active = AdminUser(role=AdminRole.MODERATOR, tg_id=ADMIN_ID, is_active=True)
    revoked = AdminUser(role=AdminRole.ADMIN, tg_id=CUSTOMER_ID, is_active=True)
    await sync_admin_scopes(bot, [active, revoked])
    revoked.is_active = False
    await sync_admin_scopes(bot, [revoked])

    async def names(scope: Any = None, lang: str | None = None) -> list[str]:
        return [c.command for c in await bot.get_my_commands(scope=scope, language_code=lang)]

    for lang in ("uz", "ru", None):
        public = await names(BotCommandScopeDefault(), lang)
        assert public == ["start", "help", "language", "support"]
        assert "panel" in await names(BotCommandScopeChat(chat_id=ADMIN_ID), lang)
        # Removed admins lose their chat scope and fall back to the public list.
        assert await names(BotCommandScopeChat(chat_id=CUSTOMER_ID), lang) == []
    ru = await bot.get_my_commands(scope=BotCommandScopeChat(chat_id=ADMIN_ID), language_code="ru")
    assert next(c.description for c in ru if c.command == "panel").startswith("Админ")
