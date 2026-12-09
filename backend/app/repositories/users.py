from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import ColumnElement, func, literal_column, or_, select, update
from sqlalchemy.dialects.postgresql import insert

from app.core.names import clip
from app.models import AccessGrant, Reminder, User, UserProfile, WeightLog
from app.repositories.base import Repository


class UserRepository(Repository):
    async def get(self, user_id: int) -> User | None:
        return await self.session.get(User, user_id)

    async def get_by_tg_id(self, tg_id: int) -> User | None:
        return await self.session.scalar(select(User).where(User.tg_id == tg_id))

    async def get_by_username(self, username: str) -> User | None:
        return await self.session.scalar(
            select(User).where(func.lower(User.username) == username.lower().lstrip("@"))
        )

    async def upsert_from_telegram(
        self,
        tg_id: int,
        first_name: str,
        last_name: str | None,
        username: str | None,
        language_code: str | None,
    ) -> tuple[User, bool]:
        """Insert or refresh a user. Returns (user, created)."""
        now = datetime.now(UTC)
        stmt: Any = (
            insert(User)
            .values(
                tg_id=tg_id,
                first_name=clip(first_name, 128),
                last_name=clip(last_name, 128) or None,
                username=username,
                language_code=language_code,
                lang="ru" if (language_code or "").startswith("ru") else "uz",
                last_seen_at=now,
                is_blocked_bot=False,
            )
            .on_conflict_do_update(
                index_elements=[User.tg_id],
                set_={
                    "first_name": clip(first_name, 128),
                    "last_name": clip(last_name, 128) or None,
                    "username": username,
                    "language_code": language_code,
                    "last_seen_at": now,
                },
            )
            .returning(User.id, literal_column("(xmax = 0)").label("created"))
        )
        row = (await self.session.execute(stmt)).one()
        user = await self.session.get(User, row.id, populate_existing=True)
        assert user is not None
        return user, bool(row.created)

    async def touch(self, user_id: int) -> None:
        await self.session.execute(
            update(User).where(User.id == user_id).values(last_seen_at=datetime.now(UTC))
        )

    async def set_blocked(self, tg_id: int, blocked: bool) -> None:
        await self.session.execute(
            update(User).where(User.tg_id == tg_id).values(is_blocked_bot=blocked)
        )

    async def search(
        self,
        query: str | None,
        *,
        paid: bool | None = None,
        banned: bool | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[Sequence[User], int]:
        stmt = select(User)
        if query:
            q = query.strip().lstrip("@")
            conds: list[ColumnElement[bool]] = [
                User.username.ilike(f"%{q}%"),
                User.first_name.ilike(f"%{q}%"),
            ]
            if q.isdigit():
                conds += [User.tg_id == int(q), User.id == int(q)]
            stmt = stmt.where(or_(*conds))
        if banned is not None:
            stmt = stmt.where(User.is_banned.is_(banned))
        if paid is not None:
            active = select(AccessGrant.user_id).where(AccessGrant.revoked_at.is_(None))
            stmt = stmt.where(User.id.in_(active) if paid else User.id.not_in(active))
        total = await self.session.scalar(select(func.count()).select_from(stmt.subquery()))
        rows = await self.session.scalars(stmt.order_by(User.id.desc()).limit(limit).offset(offset))
        return rows.all(), int(total or 0)


class ProfileRepository(Repository):
    async def get(self, user_id: int) -> UserProfile | None:
        return await self.session.get(UserProfile, user_id)

    async def save(self, profile: UserProfile) -> UserProfile:
        merged = await self.session.merge(profile)
        await self.session.flush()
        return merged


class WeightRepository(Repository):
    async def recent(self, user_id: int, limit: int = 120) -> Sequence[WeightLog]:
        rows = await self.session.scalars(
            select(WeightLog)
            .where(WeightLog.user_id == user_id)
            .order_by(WeightLog.logged_on.desc())
            .limit(limit)
        )
        return rows.all()

    async def upsert(self, user_id: int, logged_on: date, weight_kg: float) -> WeightLog:
        stmt = (
            insert(WeightLog)
            .values(user_id=user_id, logged_on=logged_on, weight_kg=weight_kg)
            .on_conflict_do_update(
                index_elements=[WeightLog.user_id, WeightLog.logged_on],
                set_={"weight_kg": weight_kg, "updated_at": func.now()},
            )
            .returning(WeightLog)
        )
        return (await self.session.scalars(stmt)).one()

    async def delete(self, user_id: int, log_id: int) -> bool:
        log = await self.session.get(WeightLog, log_id)
        if log is None or log.user_id != user_id:
            return False
        await self.session.delete(log)
        return True


class ReminderRepository(Repository):
    async def get(self, user_id: int) -> Reminder | None:
        return await self.session.get(Reminder, user_id)

    async def save(self, reminder: Reminder) -> Reminder:
        merged = await self.session.merge(reminder)
        await self.session.flush()
        return merged

    async def due_candidates(self) -> Sequence[tuple[Reminder, User]]:
        rows = await self.session.execute(
            select(Reminder, User)
            .join(User, User.id == Reminder.user_id)
            .where(
                Reminder.enabled.is_(True),
                User.is_banned.is_(False),
                User.is_blocked_bot.is_(False),
            )
        )
        return [(r, u) for r, u in rows.all()]

    async def mark_sent(self, user_id: int, on: date) -> None:
        await self.session.execute(
            update(Reminder).where(Reminder.user_id == user_id).values(last_sent_on=on)
        )
