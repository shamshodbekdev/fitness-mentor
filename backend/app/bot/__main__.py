"""Development runner: long polling (production uses the webhook served by the API)."""

from __future__ import annotations

import asyncio

from app.bot.factory import attach_bot, build_dispatcher, setup_bot_profile, sync_admin_commands
from app.core.config import get_settings
from app.core.context import AppContext
from app.core.logging import get_logger, setup_logging
from app.core.redis import build_redis
from app.main import sync_superadmins


async def main() -> None:
    settings = get_settings()
    setup_logging(settings)
    ctx = AppContext.build(settings, build_redis(settings))
    await attach_bot(ctx)
    assert ctx.bot is not None
    dp = build_dispatcher(ctx)
    ctx.dispatcher = dp
    await sync_superadmins(ctx)
    await setup_bot_profile(ctx.bot, settings)
    await sync_admin_commands(ctx)
    await ctx.bot.delete_webhook(drop_pending_updates=False)
    get_logger("bot").info("polling_started", username=ctx.bot_username)
    try:
        await dp.start_polling(ctx.bot, allowed_updates=["message", "callback_query"])
    finally:
        await ctx.close()


if __name__ == "__main__":
    asyncio.run(main())
