"""Process-wide dependencies shared by the API, admin panel, webhook and worker."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from arq import create_pool
from arq.connections import ArqRedis, RedisSettings
from redis.asyncio import Redis

from app.core.config import Settings
from app.core.db import Database
from app.media.storage import LocalStorage, Storage
from app.services.media import MediaService
from app.services.notifier import Notifier, NullNotifier

if TYPE_CHECKING:
    from aiogram import Bot, Dispatcher


@dataclass
class AppContext:
    settings: Settings
    db: Database
    redis: Redis
    storage: Storage
    media: MediaService
    notifier: Notifier = field(default_factory=NullNotifier)
    bot: Bot | None = None
    dispatcher: Dispatcher | None = None
    bot_username: str = "bot"
    bot_disabled: bool = False  # tests / tooling: never contact Telegram
    arq: ArqRedis | None = None

    async def enqueue(self, job: str, *args: object, job_id: str | None = None) -> None:
        """Queue a background job for ``fitness-worker`` (arq on our Redis)."""
        if self.arq is None:
            self.arq = await create_pool(RedisSettings.from_dsn(self.settings.redis_url))
        await self.arq.enqueue_job(job, *args, _job_id=job_id)

    @classmethod
    def build(cls, settings: Settings, redis: Redis) -> AppContext:
        return cls(
            settings=settings,
            db=Database(settings),
            redis=redis,
            storage=LocalStorage(settings.media_root),
            media=MediaService(settings),
        )

    async def close(self) -> None:
        if self.arq is not None:
            await self.arq.aclose()
        if self.bot is not None:
            await self.bot.session.close()
        await self.redis.aclose()
        await self.db.dispose()
