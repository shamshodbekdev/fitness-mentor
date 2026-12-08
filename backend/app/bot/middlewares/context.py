"""Per-update context: DB session, user upsert, language, admin, ban check and throttling."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject
from aiogram.types import User as TgUser

from app.core.context import AppContext
from app.core.security import TelegramUser
from app.i18n import t
from app.services.admin import AdminService
from app.services.rate_limit import RateLimiter
from app.services.users import UserService


def _event_user(event: TelegramObject) -> TgUser | None:
    if isinstance(event, Message | CallbackQuery):
        return event.from_user
    return None


class ContextMiddleware(BaseMiddleware):
    def __init__(self, ctx: AppContext) -> None:
        self.ctx = ctx
        self.limiter = RateLimiter(ctx.redis, prefix="fm:rl:bot")

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg = _event_user(event)
        data["ctx"] = self.ctx
        if tg is None or tg.is_bot:
            return await handler(event, data)

        if not await self.limiter.hit(str(tg.id), 30, 10):
            if isinstance(event, CallbackQuery):
                await event.answer(t("uz", "error.throttled"))
            return None

        async with self.ctx.db.session() as session:
            users = UserService(session, self.ctx.redis)
            user, created = await users.register(
                TelegramUser(
                    id=tg.id,
                    first_name=tg.first_name or "",
                    last_name=tg.last_name,
                    username=tg.username,
                    language_code=tg.language_code,
                )
            )
            admin = await AdminService(session, self.ctx.redis, self.ctx.settings).admin_for_tg(
                tg.id, tg.first_name or ""
            )
            await session.commit()
            data.update(
                session=session, user=user, lang=user.lang.value, admin=admin, created=created
            )

            if user.is_banned and admin is None:
                if isinstance(event, Message):
                    await event.answer(t(user.lang.value, "error.banned"))
                elif isinstance(event, CallbackQuery):
                    await event.answer(t(user.lang.value, "error.banned"), show_alert=True)
                return None

            result = await handler(event, data)
            await session.commit()
            return result
