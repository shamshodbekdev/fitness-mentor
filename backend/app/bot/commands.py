"""Bot command menus: the public list for everyone, plus /panel for admins only.

/panel is never part of the default scope. Each active admin gets a per-chat scope
(BotCommandScopeChat) in UZ, RU and the no-language fallback; deactivated admins have that
scope removed so their menu falls back to the public list.
"""

from __future__ import annotations

from collections.abc import Iterable

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import BotCommand, BotCommandScopeChat, BotCommandScopeDefault

from app.core.logging import get_logger
from app.i18n import t
from app.models import AdminUser

log = get_logger("bot.commands")

PUBLIC = ("start", "help", "language", "support")
LANGS: tuple[str | None, ...] = ("uz", "ru", None)  # None = clients in any other language


def public_commands(lang: str) -> list[BotCommand]:
    return [BotCommand(command=c, description=t(lang, f"cmd.{c}")) for c in PUBLIC]


def admin_commands(lang: str) -> list[BotCommand]:
    return [*public_commands(lang), BotCommand(command="panel", description=t(lang, "cmd.panel"))]


async def set_public_commands(bot: Bot) -> None:
    for lang in LANGS:
        await bot.set_my_commands(
            public_commands(lang or "uz"), scope=BotCommandScopeDefault(), language_code=lang
        )


async def set_admin_scope(bot: Bot, chat_id: int, *, enabled: bool) -> bool:
    """Show or hide /panel in one admin's chat. Returns False if Telegram refused
    (e.g. the admin has never started the bot), which is not an error for callers."""
    scope = BotCommandScopeChat(chat_id=chat_id)
    try:
        for lang in LANGS:
            if enabled:
                await bot.set_my_commands(
                    admin_commands(lang or "uz"), scope=scope, language_code=lang
                )
            else:
                await bot.delete_my_commands(scope=scope, language_code=lang)
    except TelegramAPIError as exc:
        log.info("admin_scope_skipped", chat_id=chat_id, enabled=enabled, error=str(exc))
        return False
    return True


async def sync_admin_scopes(bot: Bot, admins: Iterable[AdminUser]) -> None:
    for admin in admins:
        if admin.tg_id is not None:
            await set_admin_scope(bot, admin.tg_id, enabled=admin.is_active)
