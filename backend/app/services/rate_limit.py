"""Fixed-window rate limiter on Redis (atomic INCR + EXPIRE)."""

from __future__ import annotations

from redis.asyncio import Redis


class RateLimiter:
    def __init__(self, redis: Redis, prefix: str = "fm:rl") -> None:
        self.redis = redis
        self.prefix = prefix

    async def hit(self, key: str, limit: int, window_seconds: int) -> bool:
        """Register one hit. Returns True when the call is allowed."""
        full = f"{self.prefix}:{key}"
        count = int(await self.redis.incr(full))
        if count == 1 or await self.redis.ttl(full) == -1:
            # Redis 6 compatible (no EXPIRE NX); the ttl check repairs a key left without expiry.
            await self.redis.expire(full, window_seconds)
        return count <= limit

    async def reset(self, key: str) -> None:
        await self.redis.delete(f"{self.prefix}:{key}")
