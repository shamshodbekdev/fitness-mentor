"""In-bot admin: bootstrap, stats, payment decisions, user lookup/moderation, broadcasts."""

from __future__ import annotations

import contextlib
import html
import re
from datetime import UTC, datetime

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.commands import set_admin_scope
from app.bot.filters import IsAdmin
from app.bot.keyboards.admin import (
    REASON_KEYS,
    button_markup,
    confirm_kb,
    menu_kb,
    panel_kb,
    payment_kb,
    reasons_kb,
    segment_kb,
    skip_kb,
    user_kb,
)
from app.bot.states import AdminStates
from app.core.context import AppContext
from app.i18n import t
from app.models import AdminUser, Broadcast, User
from app.models.enums import (
    AdminRole,
    BroadcastSegment,
    BroadcastStatus,
    MediaKind,
    PaymentStatus,
)
from app.repositories.admin import BroadcastRepository
from app.repositories.payments import PaymentRepository
from app.repositories.progress import ProgressRepository
from app.repositories.users import UserRepository
from app.services.access import AccessService
from app.services.admin import AdminService, has_role
from app.services.errors import Forbidden, NotFound, RateLimited
from app.services.payments import Decision, PaymentService
from app.services.stats import StatsService

router = Router(name="admin")
URL_RE = re.compile(r"^https?://\S+$")


def _money(v: int) -> str:
    return f"{v:,}".replace(",", " ")


# --- entry & bootstrap -------------------------------------------------------------------------


@router.message(Command("admin"))
async def cmd_admin(
    message: Message,
    command: CommandObject,
    ctx: AppContext,
    session: AsyncSession,
    user: User,
    admin: AdminUser | None,
    lang: str,
) -> None:
    code = (command.args or "").strip()
    if code and admin is None:
        try:
            await AdminService(session, ctx.redis, ctx.settings).redeem_bootstrap(
                user.tg_id, user.display_name, code
            )
        except (Forbidden, RateLimited):
            await message.answer(t(lang, "adm.bootstrap_bad"))
            return
        await session.commit()
        await message.answer(t(lang, "adm.bootstrap_ok"))
        if ctx.bot is not None:
            await set_admin_scope(ctx.bot, user.tg_id, enabled=True)
        return
    if admin is None:
        await message.answer(t(lang, "adm.not_admin"))
        return
    pending = await PaymentRepository(session).count_pending()
    await message.answer(
        t(lang, "adm.menu", role=admin.role.value, pending=pending),
        reply_markup=menu_kb(lang, panel_url(ctx)),
    )


def panel_url(ctx: AppContext) -> str:
    return f"{ctx.settings.public_url.rstrip('/')}/admin/tg"


# Non-admins never match this handler: /panel then falls through like any unknown command.
@router.message(Command("panel"), IsAdmin())
async def cmd_panel(
    message: Message, ctx: AppContext, session: AsyncSession, admin: AdminUser, lang: str
) -> None:
    pending = await PaymentRepository(session).count_pending()
    await message.answer(
        t(lang, "adm.panel", role=admin.role.value, pending=pending),
        reply_markup=panel_kb(lang, panel_url(ctx)),
    )
    # Admins added on the web before they ever started the bot get their menu here.
    fresh = await ctx.redis.set(f"fm:adm:scope:{message.chat.id}", 1, ex=6 * 3600, nx=True)
    if fresh and ctx.bot is not None:
        await set_admin_scope(ctx.bot, message.chat.id, enabled=True)


# --- stats -------------------------------------------------------------------------------------


@router.callback_query(F.data == "adm:stats", IsAdmin(AdminRole.ADMIN))
async def on_stats(cb: CallbackQuery, session: AsyncSession, lang: str) -> None:
    s = await StatsService(session).summary()
    await cb.answer()
    if isinstance(cb.message, Message):
        await cb.message.answer(
            t(
                lang,
                "adm.stats",
                **{**s.as_dict(), "revenue": _money(s.revenue), "revenue30": _money(s.revenue30)},
            )
        )


# --- payments ----------------------------------------------------------------------------------


@router.callback_query(F.data == "adm:pending", IsAdmin())
async def on_pending(cb: CallbackQuery, ctx: AppContext, session: AsyncSession, lang: str) -> None:
    rows, _ = await PaymentRepository(session).page(status=PaymentStatus.PENDING, limit=10)
    await cb.answer()
    if not rows:
        if isinstance(cb.message, Message):
            await cb.message.answer(t(lang, "adm.no_pending"))
        return
    for payment, user in rows:
        await ctx.notifier.new_receipt(payment, user)


async def _after_decision(ctx: AppContext, decision: Decision, admin: AdminUser) -> None:
    if not decision.changed:
        return
    if decision.payment.status.value == "approved":
        await ctx.notifier.payment_approved(decision.user)
    else:
        await ctx.notifier.payment_rejected(decision.user, decision.payment.reject_reason or "—")
    await ctx.notifier.payment_decided(
        decision.payment, decision.user, admin.display_name or "admin"
    )


async def _decide(
    cb: CallbackQuery,
    ctx: AppContext,
    session: AsyncSession,
    admin: AdminUser,
    lang: str,
    payment_id: int,
    *,
    approve: bool,
    reason: str = "",
) -> None:
    service = PaymentService(session, ctx.redis, ctx.settings)
    try:
        if approve:
            decision = await service.approve(payment_id, admin_id=admin.id, channel="bot")
        else:
            decision = await service.reject(
                payment_id, admin_id=admin.id, reason=reason, channel="bot"
            )
    except NotFound:
        await cb.answer("404", show_alert=True)
        return
    await session.commit()
    await AccessService(session, ctx.redis).invalidate(decision.user.id)
    if not decision.changed:
        await cb.answer(t(lang, "adm.already_decided"), show_alert=True)
    else:
        await cb.answer("✅")
    await _after_decision(ctx, decision, admin)
    if not decision.changed:
        # Make sure this message reflects the final state too.
        await ctx.notifier.payment_decided(decision.payment, decision.user, "")


@router.callback_query(F.data.startswith("pay:"), IsAdmin())
async def on_payment_cb(
    cb: CallbackQuery,
    state: FSMContext,
    ctx: AppContext,
    session: AsyncSession,
    admin: AdminUser,
    lang: str,
) -> None:
    parts = (cb.data or "").split(":")
    action, payment_id = parts[1], int(parts[2])
    msg = cb.message if isinstance(cb.message, Message) else None
    match action:
        case "ok":
            await _decide(cb, ctx, session, admin, lang, payment_id, approve=True)
        case "no":
            if msg:
                await msg.edit_reply_markup(reply_markup=reasons_kb(lang, payment_id))
            await cb.answer(t(lang, "adm.reject_reasons_title"))
        case "back":
            if msg:
                await msg.edit_reply_markup(reply_markup=payment_kb(lang, payment_id))
            await cb.answer()
        case "rj":
            idx = int(parts[3])
            user_lang = "uz"
            payment = await PaymentRepository(session).get(payment_id)
            if payment:
                u = await UserRepository(session).get(payment.user_id)
                user_lang = u.lang.value if u else "uz"
            reason = t(user_lang, REASON_KEYS[idx]) if 0 <= idx < len(REASON_KEYS) else "—"
            await _decide(cb, ctx, session, admin, lang, payment_id, approve=False, reason=reason)
        case "rc":
            await state.set_state(AdminStates.reject_reason)
            await state.update_data(payment_id=payment_id)
            await cb.answer()
            if msg:
                await msg.answer(t(lang, "adm.reason_prompt", id=payment_id))
        case _:
            await cb.answer()


@router.message(AdminStates.reject_reason, F.text, IsAdmin())
async def on_custom_reason(
    message: Message,
    state: FSMContext,
    ctx: AppContext,
    session: AsyncSession,
    admin: AdminUser,
    lang: str,
) -> None:
    data = await state.get_data()
    await state.clear()
    payment_id = int(data["payment_id"])
    service = PaymentService(session, ctx.redis, ctx.settings)
    decision = await service.reject(
        payment_id, admin_id=admin.id, reason=(message.text or "")[:500], channel="bot"
    )
    await session.commit()
    await message.answer(
        t(lang, "adm.done") if decision.changed else t(lang, "adm.already_decided")
    )
    await _after_decision(ctx, decision, admin)


# --- users -------------------------------------------------------------------------------------


async def _user_card(
    session: AsyncSession, ctx: AppContext, target: User, lang: str
) -> tuple[str, bool]:
    paid = await AccessService(session, ctx.redis).has_full_access(target.id)
    done = await ProgressRepository(session).completed_count(target.id)
    text = t(
        lang,
        "adm.user_card",
        name=html.escape(target.display_name),
        username=f"@{target.username}" if target.username else "",
        id=target.id,
        tg_id=target.tg_id,
        ulang=target.lang.value,
        created=target.created_at.strftime("%d.%m.%Y"),
        access=t(lang, "adm.yes") if paid else t(lang, "adm.no"),
        banned=t(lang, "adm.yes") if target.is_banned else t(lang, "adm.no"),
        done=done,
    )
    return text, paid


@router.callback_query(F.data == "adm:find", IsAdmin(AdminRole.ADMIN))
async def on_find(cb: CallbackQuery, state: FSMContext, lang: str) -> None:
    await state.set_state(AdminStates.find_user)
    await cb.answer()
    if isinstance(cb.message, Message):
        await cb.message.answer(t(lang, "adm.find_prompt"))


@router.message(AdminStates.find_user, F.text, IsAdmin(AdminRole.ADMIN))
async def on_find_query(
    message: Message, state: FSMContext, ctx: AppContext, session: AsyncSession, lang: str
) -> None:
    await state.clear()
    q = (message.text or "").strip()
    repo = UserRepository(session)
    target = None
    if q.lstrip("@").isdigit():
        n = int(q.lstrip("@"))
        target = await repo.get_by_tg_id(n) or await repo.get(n)
    else:
        target = await repo.get_by_username(q)
    if target is None:
        await message.answer(t(lang, "adm.user_not_found"))
        return
    text, paid = await _user_card(session, ctx, target, lang)
    await message.answer(
        text, reply_markup=user_kb(lang, target.id, paid=paid, banned=target.is_banned)
    )


@router.callback_query(F.data.startswith("usr:"), IsAdmin(AdminRole.ADMIN))
async def on_user_action(
    cb: CallbackQuery,
    bot: Bot,
    ctx: AppContext,
    session: AsyncSession,
    admin: AdminUser,
    lang: str,
) -> None:
    _, action, raw_id = (cb.data or "").split(":")
    service = AdminService(session, ctx.redis, ctx.settings)
    user_id = int(raw_id)
    if action in {"grant", "revoke"}:
        target = await service.set_access(admin, user_id, action == "grant", "bot")
    elif action in {"ban", "unban"}:
        target = await service.set_banned(admin, user_id, action == "ban", "bot")
    else:
        await cb.answer()
        return
    await session.commit()
    await AccessService(session, ctx.redis).invalidate(target.id)
    if action == "grant":
        await ctx.notifier.access_granted(target)
    elif action == "revoke":
        with contextlib.suppress(TelegramAPIError):  # user may have blocked the bot
            await bot.send_message(target.tg_id, t(target.lang.value, "access.revoked"))
    text, paid = await _user_card(session, ctx, target, lang)
    await cb.answer(t(lang, "adm.done"))
    if isinstance(cb.message, Message):
        await cb.message.edit_text(
            text, reply_markup=user_kb(lang, target.id, paid=paid, banned=target.is_banned)
        )


# --- broadcasts --------------------------------------------------------------------------------


@router.callback_query(F.data == "adm:bc", IsAdmin(AdminRole.ADMIN))
async def on_bc_start(cb: CallbackQuery, state: FSMContext, lang: str) -> None:
    await state.clear()
    await state.set_state(AdminStates.bc_content)
    await cb.answer()
    if isinstance(cb.message, Message):
        await cb.message.answer(t(lang, "adm.bc.prompt"))


@router.message(AdminStates.bc_content, IsAdmin(AdminRole.ADMIN))
async def on_bc_content(message: Message, state: FSMContext, lang: str) -> None:
    if message.photo:
        kind, file_id, text = MediaKind.PHOTO, message.photo[-1].file_id, message.html_text
    elif message.video:
        kind, file_id, text = MediaKind.VIDEO, message.video.file_id, message.html_text
    elif message.text:
        kind, file_id, text = MediaKind.NONE, None, message.html_text
    else:
        await message.answer(t(lang, "adm.bc.prompt"))
        return
    await state.update_data(kind=kind.value, file_id=file_id, text=text)
    await state.set_state(AdminStates.bc_button)
    await message.answer(t(lang, "adm.bc.button_prompt"), reply_markup=skip_kb(lang))


async def _ask_segment(message: Message, state: FSMContext, lang: str) -> None:
    await state.set_state(AdminStates.bc_segment)
    await message.answer(t(lang, "adm.bc.segment_prompt"), reply_markup=segment_kb(lang))


@router.message(AdminStates.bc_button, F.text, IsAdmin(AdminRole.ADMIN))
async def on_bc_button(message: Message, state: FSMContext, lang: str) -> None:
    parts = [p.strip() for p in (message.text or "").split("|", 1)]
    if len(parts) != 2 or not parts[0] or not URL_RE.match(parts[1]):
        await message.answer(t(lang, "adm.bc.bad_button"), reply_markup=skip_kb(lang))
        return
    await state.update_data(button_text=parts[0][:64], button_url=parts[1][:512])
    await _ask_segment(message, state, lang)


@router.callback_query(F.data == "bc:skip", AdminStates.bc_button, IsAdmin(AdminRole.ADMIN))
async def on_bc_skip(cb: CallbackQuery, state: FSMContext, lang: str) -> None:
    await cb.answer()
    if isinstance(cb.message, Message):
        await _ask_segment(cb.message, state, lang)


async def send_broadcast_preview(
    bot: Bot,
    chat_id: int,
    kind: str,
    file_id: str | None,
    text: str,
    button_text: str | None,
    button_url: str | None,
) -> None:
    markup = button_markup(button_text, button_url)
    if kind == MediaKind.PHOTO and file_id:
        await bot.send_photo(chat_id, file_id, caption=text or None, reply_markup=markup)
    elif kind == MediaKind.VIDEO and file_id:
        await bot.send_video(chat_id, file_id, caption=text or None, reply_markup=markup)
    else:
        await bot.send_message(chat_id, text, reply_markup=markup)


@router.callback_query(
    F.data.startswith("bc:seg:"), AdminStates.bc_segment, IsAdmin(AdminRole.ADMIN)
)
async def on_bc_segment(
    cb: CallbackQuery, state: FSMContext, bot: Bot, session: AsyncSession, lang: str
) -> None:
    segment = BroadcastSegment((cb.data or "").split(":")[2])
    await state.update_data(segment=segment.value)
    data = await state.get_data()
    count = await BroadcastRepository(session).count_audience(segment)
    await cb.answer()
    if not isinstance(cb.message, Message):
        return
    await send_broadcast_preview(
        bot,
        cb.message.chat.id,
        data["kind"],
        data.get("file_id"),
        data["text"],
        data.get("button_text"),
        data.get("button_url"),
    )
    await cb.message.answer(t(lang, "adm.bc.preview", count=count), reply_markup=confirm_kb(lang))


@router.callback_query(F.data.in_({"bc:send", "bc:cancel"}), IsAdmin(AdminRole.ADMIN))
async def on_bc_confirm(
    cb: CallbackQuery,
    state: FSMContext,
    ctx: AppContext,
    session: AsyncSession,
    admin: AdminUser,
    lang: str,
) -> None:
    data = await state.get_data()
    await state.clear()
    msg = cb.message if isinstance(cb.message, Message) else None
    if cb.data == "bc:cancel" or "segment" not in data:
        await cb.answer(t(lang, "adm.bc.cancel"))
        if msg:
            await msg.edit_reply_markup(reply_markup=None)
        return
    b = await BroadcastRepository(session).add(
        Broadcast(
            created_by_admin_id=admin.id,
            status=BroadcastStatus.SCHEDULED,
            segment=BroadcastSegment(data["segment"]),
            text=data["text"],
            media_kind=MediaKind(data["kind"]),
            media_file_id=data.get("file_id"),
            button_text=data.get("button_text"),
            button_url=data.get("button_url"),
            scheduled_at=datetime.now(UTC),
            report_chat_id=msg.chat.id if msg else None,
        )
    )
    if msg:
        report = await msg.answer(t(lang, "adm.bc.started", id=b.id))
        b.report_message_id = report.message_id
        await msg.edit_reply_markup(reply_markup=None)
    await session.commit()
    await ctx.enqueue("run_broadcast", b.id, job_id=f"broadcast:{b.id}")
    await cb.answer("🚀")


def admin_has(admin: AdminUser | None, role: AdminRole) -> bool:
    return admin is not None and has_role(admin, role)
