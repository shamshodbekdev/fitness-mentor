from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.models import Setting
from app.repositories.base import Repository


class SettingsRepository(Repository):
    async def get_all(self) -> dict[str, Any]:
        rows = await self.session.execute(select(Setting.key, Setting.value))
        return dict(rows.tuples().all())

    async def upsert(self, key: str, value: Any) -> None:
        now = datetime.now(UTC)
        stmt = insert(Setting).values(key=key, value=value, updated_at=now)
        stmt = stmt.on_conflict_do_update(
            index_elements=[Setting.key], set_={"value": value, "updated_at": now}
        )
        await self.session.execute(stmt)

    async def insert_missing(self, values: dict[str, Any]) -> None:
        now = datetime.now(UTC)
        for key, value in values.items():
            stmt = insert(Setting).values(key=key, value=value, updated_at=now)
            await self.session.execute(stmt.on_conflict_do_nothing(index_elements=[Setting.key]))
