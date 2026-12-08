"""Broadcast delivery: ~25 msg/s, RetryAfter-aware, blocked users marked, resumable via cursor."""

from __future__ import annotations

import asyncio
import contextlib
import time
from datetime import UTC, datetime
from pathlib import Path

from aiogram import Bot
from aiogram.exceptions import (
    TelegramBadRequest,
    TelegramForbiddenError,
    TelegramRetryAfter,
)
from aiogram.types import FSInputFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.admin import button_markup
from app.core.context import AppContext
from app.core.logging import get_logger
from app.i18n import t
from app.models import Broadcast
from app.models.enums import BroadcastStatus, MediaKind
from app.repositories.admin import BroadcastRepository
from app.repositories.users import UserRepository

log = get_logger("worker.broadcast")
RATE_PER_SECOND = 25
BATCH = 200
REPORT_EVERY = 5.0


async def _send_one(bot: Bot, b: Broadcast, chat_id: int, ctx: AppContext) -> str | None:
    """Send to one chat. Returns a new Telegram file_id when a local media file was uploaded."""
    markup = button_markup(b.button_text, b.button_url)
    file_id = b.media_file_id
    if b.media_kind is not MediaKind.NONE and file_id and file_id.startswith("local:"):
        path = Path(ctx.storage.local_path(file_id[6:]))
        media = FSInputFile(path)
        if b.media_kind is MediaKind.PHOTO:
            msg = await bot.send_photo(chat_id, media, caption=b.text or None, reply_markup=markup)
            return msg.photo[-1].file_id if msg.photo else None
        msg = await bot.send_video(chat_id, media, caption=b.text or None, reply_markup=markup)
        return msg.video.file_id if msg.video else None
    if b.media_kind is MediaKind.PHOTO and file_id:
        await bot.send_photo(chat_id, file_id, caption=b.text or None, reply_markup=markup)
    elif b.media_kind is MediaKind.VIDEO and file_id:
        await bot.send_video(chat_id, file_id, caption=b.text or None, reply_markup=markup)
    else:
        await bot.send_message(chat_id, b.text, reply_markup=markup)
    return None


async def _report(bot: Bot, b: Broadcast, lang: str, *, final: bool) -> None:
    if not b.report_chat_id or not b.report_message_id:
        return
    key = "adm.bc.finished" if final else "adm.bc.progress"
    text = t(lang, key, id=b.id, sent=b.sent, total=b.total, failed=b.failed, blocked=b.blocked)
    with contextlib.suppress(TelegramBadRequest):
        await bot.edit_message_text(text, chat_id=b.report_chat_id, message_id=b.report_message_id)


async def _deliver(bot: Bot, b: Broadcast, tg_id: int, ctx: AppContext, s: AsyncSession) -> None:
    for _attempt in range(3):
        try:
            new_file = await _send_one(bot, b, tg_id, ctx)
            if new_file:
                b.media_file_id = new_file
            b.sent += 1
            return
        except TelegramRetryAfter as exc:
            await asyncio.sleep(exc.retry_after + 1)
        except TelegramForbiddenError:
            b.blocked += 1
            await UserRepository(s).set_blocked(tg_id, True)
            return
        except TelegramBadRequest:
            b.failed += 1
            return
    b.failed += 1


async def run_broadcast(ctx: AppContext, broadcast_id: int) -> dict[str, int]:
    bot = ctx.bot
    assert bot is not None
    async with ctx.db.session() as s:
        b = await BroadcastRepository(s).get(broadcast_id, for_update=True)
        if b is None or b.status not in {BroadcastStatus.SCHEDULED, BroadcastStatus.RUNNING}:
            return {}
        repo = BroadcastRepository(s)
        if b.status is BroadcastStatus.SCHEDULED:
            b.status = BroadcastStatus.RUNNING
            b.started_at = datetime.now(UTC)
            b.total = await repo.count_audience(b.segment)
        await s.commit()
        report_lang = "uz"
        if b.report_chat_id:
            admin_user = await UserRepository(s).get_by_tg_id(b.report_chat_id)
            report_lang = admin_user.lang.value if admin_user else "uz"

        interval = 1.0 / RATE_PER_SECOND
        last_report = 0.0
        while True:
            batch = await repo.audience_batch(b.segment, b.cursor_user_id, BATCH)
            if not batch:
                break
            for user_id, tg_id, _lang in batch:
                started = time.monotonic()
                await _deliver(bot, b, tg_id, ctx, s)
                b.cursor_user_id = user_id
                elapsed = time.monotonic() - started
                if elapsed < interval:
                    await asyncio.sleep(interval - elapsed)
            await s.commit()  # checkpoint: progress survives a restart
            if time.monotonic() - last_report > REPORT_EVERY:
                await _report(bot, b, report_lang, final=False)
                last_report = time.monotonic()
            # Read the column directly: the identity map would hide a cancellation made elsewhere.
            current = await s.scalar(select(Broadcast.status).where(Broadcast.id == b.id))
            if current is BroadcastStatus.CANCELLED:
                b.status = BroadcastStatus.CANCELLED
                break
        if b.status is BroadcastStatus.RUNNING:
            b.status = BroadcastStatus.DONE
        b.finished_at = datetime.now(UTC)
        await s.commit()
        await _report(bot, b, report_lang, final=True)
        log.info("broadcast_finished", id=b.id, sent=b.sent, failed=b.failed, blocked=b.blocked)
        return {"sent": b.sent, "failed": b.failed, "blocked": b.blocked}
