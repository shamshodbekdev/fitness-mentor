"""Bot and dispatcher construction plus Telegram-side profile setup (commands, menu, webhook)."""

from __future__ import annotations

import contextlib
import traceback
from typing import Any

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.storage.base import BaseStorage, DefaultKeyBuilder
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.types import (
    BotCommand,
    BotCommandScopeDefault,
    ErrorEvent,
    MenuButtonWebApp,
    WebAppInfo,
)

from app.bot.handlers import admin, user
from app.bot.middlewares.context import ContextMiddleware
from app.bot.notifier import BotNotifier
from app.core.config import BotMode, Settings
from app.core.context import AppContext
from app.core.logging import get_logger
from app.i18n import t
from app.services.admin import AdminService
from app.services.error_reporter import ErrorReporter

log = get_logger("bot")


def build_bot(settings: Settings) -> Bot:
    return Bot(
        token=settings.bot_token.get_secret_value(),
        default=DefaultBotProperties(parse_mode=ParseMode.HTML, link_preview_is_disabled=True),
    )


def make_error_reporter(ctx: AppContext) -> ErrorReporter:
    async def _send(chat_id: int, text: str) -> None:
        if ctx.bot is not None:
            await ctx.bot.send_message(chat_id, text)

    async def _resolve() -> int | None:
        async with ctx.db.session() as s:
            return await AdminService(s, ctx.redis, ctx.settings).error_chat_id()

    return ErrorReporter(ctx.redis, _send, _resolve)


def build_dispatcher(ctx: AppContext, storage: BaseStorage | None = None) -> Dispatcher:
    storage = storage or RedisStorage.from_url(
        ctx.settings.redis_url,
        key_builder=DefaultKeyBuilder(prefix="fm:fsm", with_destiny=True),
        state_ttl=60 * 60 * 24,
        data_ttl=60 * 60 * 24,
    )
    dp = Dispatcher(storage=storage)
    middleware = ContextMiddleware(ctx)
    dp.message.outer_middleware(middleware)
    dp.callback_query.outer_middleware(middleware)
    dp.include_router(admin.router)
    dp.include_router(user.router)
    reporter = make_error_reporter(ctx)

    @dp.errors()
    async def on_error(event: ErrorEvent, **_: Any) -> bool:
        log.error("bot_handler_error", exc_info=event.exception)
        upd = event.update
        lang = "uz"
        chat_id = None
        if upd.message and upd.message.from_user:
            chat_id, lang = upd.message.chat.id, (upd.message.from_user.language_code or "uz")[:2]
        elif upd.callback_query and upd.callback_query.from_user:
            chat_id = upd.callback_query.from_user.id
            lang = (upd.callback_query.from_user.language_code or "uz")[:2]
        if chat_id is not None and ctx.bot is not None:
            with contextlib.suppress(TelegramAPIError):
                await ctx.bot.send_message(
                    chat_id, t("ru" if lang == "ru" else "uz", "error.generic")
                )
        await reporter.report(
            f"bot update {upd.update_id}", "".join(traceback.format_exception(event.exception))
        )
        return True

    return dp


async def attach_bot(ctx: AppContext) -> None:
    """Create bot + dispatcher + notifier on the context (used by API, polling runner, worker)."""
    bot = build_bot(ctx.settings)
    ctx.bot = bot
    ctx.notifier = BotNotifier(bot, ctx.db, ctx.redis, ctx.settings)
    me = await bot.get_me()
    ctx.bot_username = me.username or "bot"


async def setup_bot_profile(bot: Bot, settings: Settings) -> None:
    """Commands, descriptions and the chat menu button for both UZ and RU."""
    for lang in ("uz", "ru"):
        commands = [
            BotCommand(command="start", description=t(lang, "cmd.start")),
            BotCommand(command="help", description=t(lang, "cmd.help")),
            BotCommand(command="language", description=t(lang, "cmd.language")),
            BotCommand(command="support", description=t(lang, "cmd.support")),
        ]
        await bot.set_my_commands(commands, scope=BotCommandScopeDefault(), language_code=lang)
        await bot.set_my_description(t(lang, "bot.description"), language_code=lang)
        await bot.set_my_short_description(t(lang, "bot.short_description"), language_code=lang)
    await bot.set_my_commands(
        [
            BotCommand(command="start", description=t("uz", "cmd.start")),
            BotCommand(command="help", description=t("uz", "cmd.help")),
            BotCommand(command="language", description=t("uz", "cmd.language")),
            BotCommand(command="support", description=t("uz", "cmd.support")),
        ],
        scope=BotCommandScopeDefault(),
    )
    await bot.set_my_description(t("uz", "bot.description"))
    await bot.set_my_short_description(t("uz", "bot.short_description"))
    await bot.set_chat_menu_button(
        menu_button=MenuButtonWebApp(
            text=t("uz", "start.menu_button"), web_app=WebAppInfo(url=settings.public_url)
        )
    )


async def setup_webhook(bot: Bot, settings: Settings) -> None:
    if settings.bot_mode is not BotMode.WEBHOOK:
        return
    await bot.set_webhook(
        url=settings.webhook_url,
        secret_token=settings.webhook_secret_token.get_secret_value(),
        allowed_updates=["message", "callback_query"],
        drop_pending_updates=False,
        max_connections=40,
    )
