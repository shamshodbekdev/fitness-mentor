"""User-facing bot handlers: start, language, help, support and payment receipts."""

from __future__ import annotations

import asyncio
import html
import io
from typing import Any

import imagehash
from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove
from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.common import CANCEL_TEXTS, cancel_kb, lang_kb, webapp_kb
from app.bot.states import ReceiptStates, SupportStates
from app.core.context import AppContext
from app.core.logging import get_logger
from app.core.names import greeting_name
from app.i18n import t
from app.models import AdminUser, SupportMessage, User
from app.models.enums import FunnelStep, Lang
from app.repositories.admin import AdminRepository, SupportRepository
from app.repositories.users import UserRepository
from app.services.app_settings import AppSettingsService
from app.services.avatar import AvatarService
from app.services.errors import Conflict, Invalid
from app.services.payments import MAX_RECEIPT_BYTES, PaymentService, ReceiptIn
from app.services.rate_limit import RateLimiter
from app.services.users import UserService

router = Router(name="user")
log = get_logger("bot.user")

PDF_MIME = "application/pdf"
IMAGE_MIME = {"image/jpeg", "image/png", "image/webp"}


def fmt_money(amount: int) -> str:
    return f"{amount:,}".replace(",", " ")


async def send_home(message: Message, ctx: AppContext, user: User, session: AsyncSession) -> None:
    s = await AppSettingsService(session, ctx.redis).get()
    custom = s.welcome_ru if user.lang is Lang.RU else s.welcome_uz
    name = greeting_name(user.first_name)
    text = (
        custom.format(name=name)
        if custom
        else t(
            user.lang.value,
            "start.greeting",
            name=name or "👋",
            app=ctx.settings.app_name,
        )
    )
    await message.answer(text, reply_markup=webapp_kb(user.lang.value, ctx.settings.public_url))


# --- /start ------------------------------------------------------------------------------------


@router.message(CommandStart())
async def cmd_start(
    message: Message,
    command: CommandObject,
    state: FSMContext,
    ctx: AppContext,
    session: AsyncSession,
    user: User,
) -> None:
    try:
        await _start(message, command, state, ctx, session, user)
    finally:
        await refresh_avatar_on_start(ctx, session, user)


async def refresh_avatar_on_start(ctx: AppContext, session: AsyncSession, user: User) -> None:
    """/start re-reads the Telegram photo (after the reply, at most once a minute per user)."""
    if ctx.bot is None:
        return
    if not await ctx.redis.set(f"fm:avatar:start:{user.id}", "1", nx=True, ex=60):
        return
    if await AvatarService(ctx, session).ensure_fresh(user, force=True):
        await session.commit()


async def _start(
    message: Message,
    command: CommandObject,
    state: FSMContext,
    ctx: AppContext,
    session: AsyncSession,
    user: User,
) -> None:
    await state.clear()
    await UserService(session).track(user.id, FunnelStep.START)
    payload = (command.args or "").strip()
    if payload == "receipt":
        await start_receipt(message, state, ctx, session, user)
        return
    if payload == "support":
        await state.set_state(SupportStates.waiting)
        await message.answer(
            t(user.lang.value, "support.prompt"), reply_markup=cancel_kb(user.lang.value)
        )
        return
    if payload and not user.start_param:
        user.start_param = payload[:64]
    if not user.lang_selected:
        await message.answer(t(user.lang.value, "lang.choose"), reply_markup=lang_kb())
        return
    await send_home(message, ctx, user, session)


# --- language ----------------------------------------------------------------------------------


@router.message(Command("language"))
async def cmd_language(message: Message, user: User) -> None:
    await message.answer(t(user.lang.value, "lang.choose"), reply_markup=lang_kb())


@router.callback_query(F.data.startswith("lang:"))
async def on_lang(cb: CallbackQuery, ctx: AppContext, session: AsyncSession, user: User) -> None:
    code = (cb.data or "").split(":", 1)[1]
    if code not in {"uz", "ru"}:
        await cb.answer()
        return
    await UserService(session).update_prefs(user, lang=Lang(code))
    await session.commit()
    await cb.answer(t(code, "lang.changed"))
    if isinstance(cb.message, Message):
        await cb.message.edit_text(t(code, "lang.changed"))
        await send_home(cb.message, ctx, user, session)


# --- help / support ----------------------------------------------------------------------------


@router.message(Command("help"))
async def cmd_help(message: Message, ctx: AppContext, lang: str) -> None:
    await message.answer(
        t(lang, "help.text"), reply_markup=webapp_kb(lang, ctx.settings.public_url)
    )


@router.message(Command("support"))
async def cmd_support(message: Message, state: FSMContext, lang: str) -> None:
    await state.set_state(SupportStates.waiting)
    await message.answer(t(lang, "support.prompt"), reply_markup=cancel_kb(lang))


@router.message(StateFilter(SupportStates.waiting, ReceiptStates.waiting), F.text.in_(CANCEL_TEXTS))
async def on_cancel(message: Message, state: FSMContext, lang: str) -> None:
    await state.clear()
    await message.answer(t(lang, "support.cancelled"), reply_markup=ReplyKeyboardRemove())


@router.message(SupportStates.waiting, F.text | F.photo | F.document)
async def on_support_message(
    message: Message,
    state: FSMContext,
    bot: Bot,
    ctx: AppContext,
    session: AsyncSession,
    user: User,
) -> None:
    admins = await AdminRepository(session).bot_admins()
    if not admins:
        await state.clear()
        await message.answer(
            t(user.lang.value, "support.unavailable"), reply_markup=ReplyKeyboardRemove()
        )
        return
    text = message.text or message.caption or ""
    repo = SupportRepository(session)
    for admin in admins:
        assert admin.tg_id is not None
        admin_user = await UserRepository(session).get_by_tg_id(admin.tg_id)
        alang = admin_user.lang.value if admin_user else "uz"
        header = t(
            alang,
            "adm.support_in",
            name=_html(user.display_name),
            username=f"@{user.username}" if user.username else "",
            tg_id=user.tg_id,
            text=_html(text) if text else "📎",
        )
        try:
            sent = await bot.send_message(admin.tg_id, header)
            if message.photo or message.document:
                await message.copy_to(admin.tg_id, reply_to_message_id=sent.message_id)
        except Exception:
            log.warning("support_forward_failed", admin=admin.id)
            continue
        await repo.add(
            SupportMessage(
                user_id=user.id,
                direction="in",
                text=text[:4000],
                admin_chat_id=admin.tg_id,
                admin_message_id=sent.message_id,
            )
        )
    await state.clear()
    await message.answer(t(user.lang.value, "support.sent"), reply_markup=ReplyKeyboardRemove())


@router.message(F.reply_to_message, F.text)
async def on_admin_reply(
    message: Message, bot: Bot, session: AsyncSession, admin: AdminUser | None, lang: str
) -> None:
    """An admin replies to a forwarded support message → deliver the answer to the user."""
    if admin is None or message.reply_to_message is None:
        return
    ref = await SupportRepository(session).by_admin_message(
        message.chat.id, message.reply_to_message.message_id
    )
    if ref is None:
        return
    target = await UserRepository(session).get(ref.user_id)
    if target is None:
        return
    await bot.send_message(
        target.tg_id, t(target.lang.value, "support.reply_prefix", text=_html(message.text or ""))
    )
    await SupportRepository(session).add(
        SupportMessage(
            user_id=target.id, direction="out", text=(message.text or "")[:4000], admin_id=admin.id
        )
    )
    await message.reply(t(lang, "adm.support_replied"))


# --- receipts ----------------------------------------------------------------------------------


async def start_receipt(
    message: Message, state: FSMContext, ctx: AppContext, session: AsyncSession, user: User
) -> None:
    lang = user.lang.value
    payments = PaymentService(session, ctx.redis, ctx.settings)
    if await payments.access.has_full_access(user.id):
        await message.answer(
            t(lang, "receipt.already_paid"), reply_markup=webapp_kb(lang, ctx.settings.public_url)
        )
        return
    if await payments.repo.pending_for_user(user.id):
        await message.answer(t(lang, "receipt.already_pending"))
        return
    price = (await AppSettingsService(session, ctx.redis).get()).price_uzs
    text = t(lang, "receipt.prompt", price=fmt_money(price))
    if payments.demo:
        text += t(lang, "receipt.prompt_demo")
    await state.set_state(ReceiptStates.waiting)
    await message.answer(text, reply_markup=cancel_kb(lang))


def _phash(data: bytes) -> str | None:
    try:
        with Image.open(io.BytesIO(data)) as img:
            return str(imagehash.phash(img.convert("RGB")))
    except Exception:
        return None


@router.message(ReceiptStates.waiting, F.photo | F.document)
async def on_receipt(
    message: Message,
    state: FSMContext,
    bot: Bot,
    ctx: AppContext,
    session: AsyncSession,
    user: User,
) -> None:
    lang = user.lang.value
    if not await RateLimiter(ctx.redis).hit(f"receipt:{user.id}", 5, 3600):
        await message.answer(t(lang, "receipt.rate_limited"))
        return

    if message.photo:
        photo = message.photo[-1]
        file_id, unique_id, size, mime, kind, ext = (
            photo.file_id,
            photo.file_unique_id,
            photo.file_size or 0,
            "image/jpeg",
            "photo",
            "jpg",
        )
    else:
        doc = message.document
        assert doc is not None
        mime = (doc.mime_type or "").lower()
        if mime not in IMAGE_MIME | {PDF_MIME}:
            await message.answer(t(lang, "receipt.bad_type"))
            return
        file_id, unique_id, size, kind = (
            doc.file_id,
            doc.file_unique_id,
            doc.file_size or 0,
            "document",
        )
        ext = "pdf" if mime == PDF_MIME else mime.split("/")[1]
    if size > MAX_RECEIPT_BYTES:
        await message.answer(t(lang, "receipt.too_big"))
        return

    buf = io.BytesIO()
    await bot.download(file_id, destination=buf)
    data = buf.getvalue()
    phash = await asyncio.to_thread(_phash, data) if mime in IMAGE_MIME else None
    key = f"receipts/{user.id}/{unique_id}.{ext}"
    await ctx.storage.save_bytes(key, data)

    service = PaymentService(session, ctx.redis, ctx.settings)
    try:
        payment = await service.submit_receipt(
            user,
            ReceiptIn(
                kind=kind,
                file_id=file_id,
                file_unique_id=unique_id,
                mime=mime,
                size=size or len(data),
                phash=phash,
                storage_key=key,
            ),
        )
    except Conflict as exc:
        msg_key = {
            "already_pending": "receipt.already_pending",
            "already_paid": "receipt.already_paid",
            "duplicate_receipt": "receipt.duplicate",
        }.get(exc.code, "error.generic")
        await state.clear()
        await message.answer(t(lang, msg_key), reply_markup=ReplyKeyboardRemove())
        return
    except Invalid:
        await message.answer(t(lang, "receipt.bad_type"))
        return
    await session.commit()
    await state.clear()
    await message.answer(t(lang, "receipt.received"), reply_markup=ReplyKeyboardRemove())
    await ctx.notifier.new_receipt(payment, user)


@router.message(ReceiptStates.waiting)
async def on_receipt_wrong(message: Message, lang: str) -> None:
    await message.answer(t(lang, "receipt.bad_type"))


@router.message(F.text & ~F.text.startswith("/"))
async def fallback(message: Message, ctx: AppContext, lang: str, **_: Any) -> None:
    await message.answer(
        t(lang, "help.text"), reply_markup=webapp_kb(lang, ctx.settings.public_url)
    )


def _html(s: str) -> str:
    return html.escape(s)
