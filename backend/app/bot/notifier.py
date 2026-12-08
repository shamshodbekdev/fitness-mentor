"""aiogram-backed implementation of the ``Notifier`` protocol."""

from __future__ import annotations

import contextlib
import html

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.types import FSInputFile, InlineKeyboardMarkup
from redis.asyncio import Redis

from app.bot.keyboards.admin import payment_kb
from app.bot.keyboards.common import webapp_kb
from app.core.config import Settings
from app.core.db import Database
from app.core.logging import get_logger
from app.i18n import t
from app.models import Payment, User
from app.models.enums import PaymentStatus
from app.repositories.admin import AdminRepository
from app.repositories.users import UserRepository

log = get_logger("bot.notifier")
REFS_TTL = 60 * 60 * 24 * 30


def _refs_key(payment_id: int) -> str:
    return f"fm:pay:{payment_id}:msgs"


def _money(v: int) -> str:
    return f"{v:,}".replace(",", " ")


class BotNotifier:
    def __init__(self, bot: Bot, db: Database, redis: Redis, settings: Settings) -> None:
        self.bot = bot
        self.db = db
        self.redis = redis
        self.settings = settings

    async def _send(
        self, chat_id: int, text: str, markup: InlineKeyboardMarkup | None = None
    ) -> None:
        try:
            await self.bot.send_message(chat_id, text, reply_markup=markup)
        except TelegramForbiddenError:
            async with self.db.session() as s:
                await UserRepository(s).set_blocked(chat_id, True)
                await s.commit()
        except TelegramBadRequest as exc:
            log.warning("notify_failed", chat_id=chat_id, error=str(exc))

    async def payment_approved(self, user: User) -> None:
        lang = user.lang.value
        await self._send(
            user.tg_id,
            t(lang, "pay.approved"),
            webapp_kb(lang, self.settings.public_url, "pay.open_app"),
        )

    async def payment_rejected(self, user: User, reason: str) -> None:
        lang = user.lang.value
        await self._send(user.tg_id, t(lang, "pay.rejected", reason=html.escape(reason)))

    async def access_granted(self, user: User) -> None:
        lang = user.lang.value
        await self._send(
            user.tg_id,
            t(lang, "access.granted"),
            webapp_kb(lang, self.settings.public_url, "pay.open_app"),
        )

    def _caption(self, lang: str, payment: Payment, user: User) -> str:
        return t(
            lang,
            "adm.receipt_caption",
            id=payment.id,
            demo="· DEMO" if payment.mode == "demo" else "",
            name=html.escape(user.display_name),
            username=f"@{user.username}" if user.username else "",
            tg_id=user.tg_id,
            amount=_money(payment.amount),
            created=payment.created_at.astimezone().strftime("%d.%m.%Y %H:%M"),
        )

    async def _admin_targets(self) -> list[tuple[int, str]]:
        async with self.db.session() as s:
            admins = await AdminRepository(s).bot_admins()
            users = UserRepository(s)
            out: list[tuple[int, str]] = []
            for a in admins:
                assert a.tg_id is not None
                u = await users.get_by_tg_id(a.tg_id)
                out.append((a.tg_id, u.lang.value if u else "uz"))
            return out

    async def new_receipt(self, payment: Payment, user: User) -> None:
        receipt = payment.receipts[-1] if payment.receipts else None
        for chat_id, lang in await self._admin_targets():
            caption = self._caption(lang, payment, user)
            markup = (
                payment_kb(lang, payment.id) if payment.status is PaymentStatus.PENDING else None
            )
            try:
                if receipt is None:
                    msg = await self.bot.send_message(chat_id, caption, reply_markup=markup)
                elif receipt.kind == "photo":
                    msg = await self.bot.send_photo(
                        chat_id, receipt.tg_file_id, caption=caption, reply_markup=markup
                    )
                else:
                    msg = await self.bot.send_document(
                        chat_id, receipt.tg_file_id, caption=caption, reply_markup=markup
                    )
            except (TelegramBadRequest, TelegramForbiddenError) as exc:
                log.warning("admin_notify_failed", chat_id=chat_id, error=str(exc))
                continue
            await self.redis.rpush(  # type: ignore[misc]
                _refs_key(payment.id), f"{chat_id}:{msg.message_id}:{lang}"
            )
            await self.redis.expire(_refs_key(payment.id), REFS_TTL)

    async def payment_decided(self, payment: Payment, user: User, admin_name: str) -> None:
        refs = await self.redis.lrange(_refs_key(payment.id), 0, -1)  # type: ignore[misc]
        for ref in refs:
            chat_id_s, msg_id_s, lang = str(ref).split(":")
            caption = self._caption(lang, payment, user)
            who = html.escape(admin_name or "—")
            if payment.status is PaymentStatus.APPROVED:
                caption += t(lang, "adm.decided_approved", admin=who)
            elif payment.status is PaymentStatus.REJECTED:
                caption += t(
                    lang,
                    "adm.decided_rejected",
                    admin=who,
                    reason=html.escape(payment.reject_reason or "—"),
                )
            try:
                await self.bot.edit_message_caption(
                    chat_id=int(chat_id_s),
                    message_id=int(msg_id_s),
                    caption=caption,
                    reply_markup=None,
                )
            except TelegramBadRequest:
                with contextlib.suppress(TelegramBadRequest):  # unchanged or deleted
                    await self.bot.edit_message_text(
                        caption, chat_id=int(chat_id_s), message_id=int(msg_id_s), reply_markup=None
                    )


async def send_local_photo(bot: Bot, chat_id: int, path: str, caption: str) -> str:
    msg = await bot.send_photo(chat_id, FSInputFile(path), caption=caption)
    assert msg.photo
    return msg.photo[-1].file_id
