"""Runtime-editable application settings (price, card details, texts), cached in Redis."""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, Field
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.settings import SettingsRepository

CACHE_KEY = "fm:settings:v1"
CACHE_TTL = 300


class PaymentCard(BaseModel):
    brand: str = Field(max_length=16)  # Uzcard | Humo | Visa | Mastercard
    number: str = Field(max_length=32)
    holder: str = Field(max_length=64)


DEMO_CARDS = [
    PaymentCard(brand="Uzcard", number="8600 0000 0000 0000", holder="DEMO CARDHOLDER"),
    PaymentCard(brand="Humo", number="9860 0000 0000 0000", holder="DEMO CARDHOLDER"),
    PaymentCard(brand="Visa", number="4000 0000 0000 0000", holder="DEMO CARDHOLDER"),
]


class AppSettings(BaseModel):
    price_uzs: int = Field(default=220_000, ge=1000, le=100_000_000)
    old_price_uzs: int | None = Field(default=None, ge=0)
    cards: list[PaymentCard] = Field(default_factory=lambda: list(DEMO_CARDS))
    support_username: str = ""
    welcome_uz: str = ""
    welcome_ru: str = ""
    payment_note_uz: str = ""
    payment_note_ru: str = ""

    @classmethod
    def defaults_dict(cls) -> dict[str, Any]:
        return cls().model_dump(mode="json")


class AppSettingsService:
    def __init__(self, session: AsyncSession, redis: Redis | None = None) -> None:
        self.repo = SettingsRepository(session)
        self.redis = redis

    async def get(self) -> AppSettings:
        if self.redis is not None:
            cached = await self.redis.get(CACHE_KEY)
            if cached:
                return AppSettings.model_validate_json(cached)
        stored = await self.repo.get_all()
        merged = {**AppSettings.defaults_dict(), **stored}
        settings = AppSettings.model_validate(merged)
        if self.redis is not None:
            await self.redis.set(CACHE_KEY, settings.model_dump_json(), ex=CACHE_TTL)
        return settings

    async def update(self, changes: dict[str, Any]) -> AppSettings:
        current = (await self.get()).model_dump(mode="json")
        validated = AppSettings.model_validate({**current, **changes})
        data = validated.model_dump(mode="json")
        for key in changes:
            if key in data:
                await self.repo.upsert(key, data[key])
        await self.invalidate()
        return validated

    async def ensure_defaults(self) -> None:
        await self.repo.insert_missing(AppSettings.defaults_dict())

    async def invalidate(self) -> None:
        if self.redis is not None:
            await self.redis.delete(CACHE_KEY)


def dumps(settings: AppSettings) -> str:
    return json.dumps(settings.model_dump(mode="json"), ensure_ascii=False)
