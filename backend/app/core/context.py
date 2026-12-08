"""Process-wide dependencies shared by the API, admin panel, webhook and worker."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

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
        if self.bot is not None:
            await self.bot.session.close()
        await self.redis.aclose()
        await self.db.dispose()
