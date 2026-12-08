"""Telegram webhook endpoint: secret path + secret-token header, processed in the background."""

from __future__ import annotations

import asyncio
import hmac
from typing import Annotated, Any

from aiogram.types import Update
from fastapi import APIRouter, Header, Request, Response

from app.api.deps import Ctx
from app.core.logging import get_logger

router = APIRouter(tags=["telegram"])
log = get_logger("webhook")
_tasks: set[asyncio.Task[Any]] = set()


@router.post("/tg/webhook/{path_secret}", include_in_schema=False)
async def telegram_webhook(
    path_secret: str,
    request: Request,
    ctx: Ctx,
    x_telegram_bot_api_secret_token: Annotated[str | None, Header()] = None,
) -> Response:
    s = ctx.settings
    if not hmac.compare_digest(path_secret, s.webhook_path_secret.get_secret_value()) or (
        not x_telegram_bot_api_secret_token
        or not hmac.compare_digest(
            x_telegram_bot_api_secret_token, s.webhook_secret_token.get_secret_value()
        )
    ):
        return Response(status_code=404)
    if ctx.bot is None or ctx.dispatcher is None:
        return Response(status_code=503)
    update = Update.model_validate(await request.json(), context={"bot": ctx.bot})
    task = asyncio.create_task(ctx.dispatcher.feed_update(ctx.bot, update))
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)
    return Response(status_code=200)


async def drain(wait_seconds: float = 10.0) -> None:
    """Wait for in-flight updates on graceful shutdown."""
    if _tasks:
        await asyncio.wait(_tasks, timeout=wait_seconds)
