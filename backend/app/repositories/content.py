from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models import (
    Day,
    Exercise,
    FarmaCourse,
    Goal,
    Meal,
    NutritionPlan,
    PlanDay,
    Program,
    SupplementGuide,
    Video,
    Week,
)
from app.repositories.base import Repository


class ContentRepository(Repository):
    async def goals(self, *, active_only: bool = True) -> Sequence[Goal]:
        stmt = select(Goal).order_by(Goal.order, Goal.id)
        if active_only:
            stmt = stmt.where(Goal.is_active.is_(True))
        return (await self.session.scalars(stmt)).all()

    async def goal_by_slug(self, slug: str) -> Goal | None:
        return await self.session.scalar(select(Goal).where(Goal.slug == slug))

    async def program_tree(self, goal_id: int) -> Program | None:
        """Program with weeks → days → exercises (ordered) in one round of selectin loads."""
        return await self.session.scalar(
            select(Program)
            .where(Program.goal_id == goal_id)
            .options(
                selectinload(Program.weeks).selectinload(Week.days).selectinload(Day.exercises)
            )
        )

    async def program_by_id(self, program_id: int) -> Program | None:
        return await self.session.get(Program, program_id)

    async def exercise(self, exercise_id: int) -> Exercise | None:
        return await self.session.scalar(
            select(Exercise)
            .where(Exercise.id == exercise_id)
            .options(selectinload(Exercise.day).selectinload(Day.week).selectinload(Week.program))
        )

    async def exercises_for_day(self, day_id: int) -> Sequence[Exercise]:
        return (
            await self.session.scalars(
                select(Exercise).where(Exercise.day_id == day_id).order_by(Exercise.order)
            )
        ).all()

    async def video(self, video_id: int) -> Video | None:
        return await self.session.get(Video, video_id)

    async def nutrition_plan(self, goal_id: int) -> NutritionPlan | None:
        return await self.session.scalar(
            select(NutritionPlan)
            .where(NutritionPlan.goal_id == goal_id)
            .options(
                selectinload(NutritionPlan.days)
                .selectinload(PlanDay.meals)
                .selectinload(Meal.items)
            )
        )

    async def supplements(self) -> Sequence[SupplementGuide]:
        return (
            await self.session.scalars(
                select(SupplementGuide)
                .where(SupplementGuide.is_active.is_(True))
                .order_by(SupplementGuide.order)
            )
        ).all()

    async def farma(self) -> Sequence[FarmaCourse]:
        return (
            await self.session.scalars(
                select(FarmaCourse).order_by(FarmaCourse.section, FarmaCourse.tier)
            )
        ).all()
