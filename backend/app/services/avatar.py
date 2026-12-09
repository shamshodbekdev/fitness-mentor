"""Telegram profile photos, cached in our media storage and served from our own endpoint.

The client never sees the bot token or an ``api.telegram.org`` file URL: the photo is fetched
server side (getUserProfilePhotos + getFile), stored under ``avatars/`` and served by
``GET /api/v1/users/{id}/avatar`` with a signed, day-stable URL. A cached photo is refreshed at
most once every 24 hours, or on /start.
"""

from __future__ import annotations

import asyncio
import io
import logging
import time
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

from app.core.security import sign_media, verify_media_signature
from app.models import User

if TYPE_CHECKING:
    from aiogram.types import PhotoSize
    from sqlalchemy.ext.asyncio import AsyncSession

    from app.core.context import AppContext

log = logging.getLogger(__name__)

REFRESH_EVERY = timedelta(hours=24)
MIN_SIDE = 160  # smallest size that is still sharp in a 56 px circle on a 3x screen
MAX_BYTES = 2 * 1024 * 1024
FETCH_TIMEOUT = 8.0
DAY = 86_400


def pick_size(sizes: list[PhotoSize], min_side: int = MIN_SIDE) -> PhotoSize | None:
    """The smallest size that is at least ``min_side`` px, else the largest available."""
    if not sizes:
        return None
    ordered = sorted(sizes, key=lambda p: p.width * p.height)
    return next((p for p in ordered if min(p.width, p.height) >= min_side), ordered[-1])


def _resource(user_id: int) -> str:
    return f"a:{user_id}"


class AvatarService:
    def __init__(self, ctx: AppContext, session: AsyncSession) -> None:
        self.ctx = ctx
        self.session = session
        self.key = ctx.settings.media_signing_key.get_secret_value()

    # --- URLs -------------------------------------------------------------------------------

    def url(self, user: User, now: float | None = None) -> str | None:
        """Signed URL for the user's own avatar, or None when we know there is no photo.

        The expiry is aligned to the day so the URL (and the browser cache entry) stays the
        same all day; ``v`` changes whenever the cached photo does.
        """
        if self.known_missing(user):
            return None
        day = int(time.time() if now is None else now) // DAY
        exp = (day + 2) * DAY
        sig = sign_media(_resource(user.id), user.id, exp, self.key)
        # A stale photo gets a new URL, so the browser cache cannot hide a changed photo and
        # the request reaches the endpoint, which refreshes it.
        ver = f"s{day}" if self.is_stale(user) else (user.avatar_file_uid or "0")[-12:]
        return f"/api/v1/users/{user.id}/avatar?v={ver}&e={exp}&s={sig}"

    def verify(self, user_id: int, expires: int, sig: str) -> bool:
        return verify_media_signature(_resource(user_id), user_id, expires, sig, self.key)

    # --- state ------------------------------------------------------------------------------

    @staticmethod
    def is_stale(user: User, now: datetime | None = None) -> bool:
        checked = user.avatar_checked_at
        return checked is None or (now or datetime.now(UTC)) - checked >= REFRESH_EVERY

    def known_missing(self, user: User) -> bool:
        return user.avatar_key is None and not self.is_stale(user)

    def path_for(self, user: User) -> str | None:
        key = user.avatar_key
        return key if key and self.ctx.storage.exists(key) else None

    # --- refresh ----------------------------------------------------------------------------

    async def ensure_fresh(self, user: User, *, force: bool = False) -> bool:
        """Refresh from Telegram when stale (or forced). Returns True if the row changed.

        Never raises: a Telegram or network failure keeps the cached photo and retries after
        the normal interval, so a broken API never turns into a request storm.
        """
        if self.ctx.bot is None or not (force or self.is_stale(user)):
            return False
        lock = f"fm:avatar:lock:{user.id}"
        if not await self.ctx.redis.set(lock, "1", nx=True, ex=30):
            return False
        try:
            await asyncio.wait_for(self._refresh(user), FETCH_TIMEOUT)
        except Exception:  # any Telegram, network or storage error is non-fatal
            log.warning("avatar refresh failed for user %s", user.id, exc_info=True)
        finally:
            await self.ctx.redis.delete(lock)
        user.avatar_checked_at = datetime.now(UTC)
        await self.session.flush()
        return True

    async def _refresh(self, user: User) -> None:
        bot = self.ctx.bot
        assert bot is not None
        photos = await bot.get_user_profile_photos(user.tg_id, limit=1)
        size = pick_size(photos.photos[0]) if photos.total_count and photos.photos else None
        if size is None:  # no photo, or hidden by the user's privacy settings
            await self._drop(user)
            return
        if size.file_unique_id == user.avatar_file_uid and self.path_for(user):
            return
        if size.file_size and size.file_size > MAX_BYTES:
            return
        buf = io.BytesIO()
        await bot.download(size.file_id, destination=buf)
        data = buf.getvalue()
        if not data.startswith(b"\xff\xd8\xff") or len(data) > MAX_BYTES:
            log.warning("unexpected avatar payload for user %s", user.id)
            return
        key = f"avatars/{user.id}/{size.file_unique_id}.jpg"
        await self.ctx.storage.save_bytes(key, data)
        old = user.avatar_key
        user.avatar_key, user.avatar_file_uid = key, size.file_unique_id
        if old and old != key:
            await self.ctx.storage.delete(old)

    async def _drop(self, user: User) -> None:
        if user.avatar_key:
            await self.ctx.storage.delete(user.avatar_key)
        user.avatar_key = user.avatar_file_uid = None
