from __future__ import annotations

from collections.abc import Iterable, Sequence
from datetime import UTC, date, datetime

from sqlalchemy import Date, cast, func, select
from sqlalchemy.dialects.postgresql import insert

from app.models import ExerciseProgress
from app.repositories.base import Repository


class ProgressRepository(Repository):
    async def for_exercises(
        self, user_id: int, exercise_ids: Iterable[int]
    ) -> dict[int, ExerciseProgress]:
        ids = list(exercise_ids)
        if not ids:
            return {}
        rows = await self.session.scalars(
            select(ExerciseProgress).where(
                ExerciseProgress.user_id == user_id, ExerciseProgress.exercise_id.in_(ids)
            )
        )
        return {p.exercise_id: p for p in rows}

    async def record(
        self, user_id: int, exercise_id: int, watched_pct: int, completed: bool
    ) -> ExerciseProgress:
        now = datetime.now(UTC)
        completed_at = now if completed else None
        base = insert(ExerciseProgress).values(
            user_id=user_id,
            exercise_id=exercise_id,
            watched_pct=watched_pct,
            completed_at=completed_at,
            updated_at=now,
        )
        stmt = base.on_conflict_do_update(
            index_elements=[ExerciseProgress.user_id, ExerciseProgress.exercise_id],
            set_={
                "watched_pct": func.greatest(ExerciseProgress.watched_pct, watched_pct),
                "completed_at": func.coalesce(ExerciseProgress.completed_at, completed_at),
                "updated_at": now,
            },
        ).returning(ExerciseProgress)
        row: ExerciseProgress = (await self.session.scalars(stmt)).one()
        return row

    async def completion_dates(self, user_id: int) -> Sequence[date]:
        day = cast(func.timezone("Asia/Tashkent", ExerciseProgress.completed_at), Date)
        rows = await self.session.scalars(
            select(day)
            .where(ExerciseProgress.user_id == user_id, ExerciseProgress.completed_at.is_not(None))
            .group_by(day)
            .order_by(day.desc())
        )
        return rows.all()

    async def completed_count(self, user_id: int) -> int:
        return int(
            await self.session.scalar(
                select(func.count()).where(
                    ExerciseProgress.user_id == user_id,
                    ExerciseProgress.completed_at.is_not(None),
                )
            )
            or 0
        )

    async def completed_ids(self, user_id: int) -> set[int]:
        rows = await self.session.scalars(
            select(ExerciseProgress.exercise_id).where(
                ExerciseProgress.user_id == user_id, ExerciseProgress.completed_at.is_not(None)
            )
        )
        return set(rows.all())
