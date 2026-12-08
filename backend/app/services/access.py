"""Lifetime access checks (server-side source of truth), cached in Redis."""

from __future__ import annotations

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AccessGrant
from app.models.enums import GrantSource
from app.repositories.payments import AccessRepository

CACHE_TTL = 300


def _key(user_id: int) -> str:
    return f"fm:access:{user_id}"


class AccessService:
    def __init__(self, session: AsyncSession, redis: Redis | None = None) -> None:
        self.repo = AccessRepository(session)
        self.redis = redis

    async def has_full_access(self, user_id: int) -> bool:
        if self.redis is not None:
            cached = await self.redis.get(_key(user_id))
            if cached is not None:
                return bool(cached == "1")
        has = await self.repo.active_grant(user_id) is not None
        if self.redis is not None:
            await self.redis.set(_key(user_id), "1" if has else "0", ex=CACHE_TTL)
        return has

    async def grant(
        self,
        user_id: int,
        source: GrantSource,
        *,
        payment_id: int | None = None,
        admin_id: int | None = None,
    ) -> AccessGrant:
        grant = await self.repo.grant(user_id, source, payment_id=payment_id, admin_id=admin_id)
        await self.invalidate(user_id)
        return grant

    async def revoke(self, user_id: int, reason: str) -> bool:
        changed = await self.repo.revoke(user_id, reason)
        await self.invalidate(user_id)
        return changed

    async def invalidate(self, user_id: int) -> None:
        if self.redis is not None:
            await self.redis.delete(_key(user_id))
