"""Send tracebacks to a private admin chat (rate limited, never raises)."""

from __future__ import annotations

import hashlib
import html
from collections.abc import Awaitable, Callable

from redis.asyncio import Redis

from app.core.logging import get_logger

log = get_logger("errors")

SendFn = Callable[[int, str], Awaitable[None]]
ChatResolver = Callable[[], Awaitable[int | None]]


class ErrorReporter:
    def __init__(self, redis: Redis, send: SendFn, resolve_chat: ChatResolver) -> None:
        self.redis = redis
        self.send = send
        self.resolve_chat = resolve_chat

    async def report(self, where: str, trace: str) -> None:
        try:
            sig = hashlib.sha1(f"{where}{trace[-300:]}".encode(), usedforsecurity=False)
            key = f"fm:err:{sig.hexdigest()[:16]}"
            if not await self.redis.set(key, "1", ex=300, nx=True):
                return  # identical error reported in the last 5 minutes
            chat_id = await self.resolve_chat()
            if chat_id is None:
                return
            text = f"🚨 <b>{html.escape(where)}</b>\n<pre>{html.escape(trace[-3500:])}</pre>"
            await self.send(chat_id, text)
        except Exception:
            log.exception("error_report_failed")
