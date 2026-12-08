"""Workout program views and progress recording (builds on the pure ``progression`` rules)."""

from __future__ import annotations

from dataclasses import dataclass

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Exercise, Goal, Program, User
from app.models.enums import GoalKind
from app.repositories.content import ContentRepository
from app.repositories.progress import ProgressRepository
from app.schemas.api import (
    CompleteOut,
    DayDetailOut,
    DayOut,
    ExerciseDetailOut,
    ExerciseItemOut,
    ProgramOut,
    WeekDetailOut,
    WeekOut,
)
from app.services.access import AccessService
from app.services.errors import Locked, NotFound
from app.services.i18n_fields import loc
from app.services.media import MediaService
from app.services.progression import ExerciseRef, ProgramEval, State, evaluate

COMPLETE_THRESHOLD = 90


@dataclass(slots=True)
class LoadedProgram:
    goal: Goal
    program: Program
    evaluation: ProgramEval
    paid: bool
    completed: set[int]


class ProgramService:
    def __init__(
        self, session: AsyncSession, redis: Redis | None, media: MediaService | None = None
    ) -> None:
        self.session = session
        self.content = ContentRepository(session)
        self.progress = ProgressRepository(session)
        self.access = AccessService(session, redis)
        self.media = media

    # --- loading ---------------------------------------------------------------------------

    async def load(self, user: User, goal_slug: str) -> LoadedProgram:
        goal = await self.content.goal_by_slug(goal_slug)
        if goal is None or not goal.is_active or goal.kind is not GoalKind.PROGRAM:
            raise NotFound("goal_not_found")
        program = await self.content.program_tree(goal.id)
        if program is None:
            raise NotFound("program_not_found")
        paid = await self.access.has_full_access(user.id)
        completed = await self.progress.completed_ids(user.id)
        tree = [
            [[ExerciseRef(e.id, e.is_free) for e in d.exercises] for d in w.days]
            for w in program.weeks
        ]
        return LoadedProgram(goal, program, evaluate(tree, completed, paid=paid), paid, completed)

    async def _load_for_exercise(self, user: User, exercise_id: int) -> tuple[LoadedProgram, int]:
        ex = await self.content.exercise(exercise_id)
        if ex is None:
            raise NotFound("exercise_not_found")
        goal_id = ex.day.week.program.goal_id
        goal = await self.session.get(Goal, goal_id)
        assert goal is not None
        return await self.load(user, goal.slug), exercise_id

    # --- views -----------------------------------------------------------------------------

    async def program_view(self, user: User, goal_slug: str) -> ProgramOut:
        lp = await self.load(user, goal_slug)
        lang = user.lang.value
        return ProgramOut(
            goal=lp.goal.slug,
            title=loc(lp.program, "title", lang),
            description=loc(lp.program, "description", lang),
            done=lp.evaluation.done,
            total=lp.evaluation.total,
            has_access=lp.paid,
            weeks=[
                WeekOut(
                    id=w.id,
                    number=w.number,
                    title=loc(w, "title", lang),
                    open=ev.open,
                    lock=ev.lock,
                    done=ev.done,
                    total=ev.total,
                )
                for w, ev in zip(lp.program.weeks, lp.evaluation.weeks, strict=True)
            ],
        )

    async def week_view(self, user: User, goal_slug: str, week_number: int) -> WeekDetailOut:
        lp = await self.load(user, goal_slug)
        lang = user.lang.value
        idx = week_number - 1
        if not 0 <= idx < len(lp.program.weeks):
            raise NotFound("week_not_found")
        w, ev = lp.program.weeks[idx], lp.evaluation.weeks[idx]
        return WeekDetailOut(
            id=w.id,
            goal=lp.goal.slug,
            number=w.number,
            title=loc(w, "title", lang),
            open=ev.open,
            lock=ev.lock,
            done=ev.done,
            total=ev.total,
            days=[
                DayOut(
                    id=d.id,
                    number=d.number,
                    title=loc(d, "title", lang),
                    open=dev.open,
                    lock=dev.lock,
                    done=dev.done,
                    total=dev.total,
                )
                for d, dev in zip(w.days, ev.days, strict=True)
            ],
        )

    def _item(self, user: User, ex: Exercise, state: State, lock: str | None) -> ExerciseItemOut:
        poster = None
        if ex.video and self.media and state is not State.LOCKED:
            poster = self.media.poster_url(ex.video, user.id)
        return ExerciseItemOut(
            id=ex.id,
            order=ex.order,
            title=loc(ex, "title", user.lang.value),
            sets=ex.sets,
            reps=ex.reps,
            rest_seconds=ex.rest_seconds,
            state=state.value,
            lock=lock,
            is_free=ex.is_free,
            duration=ex.video.duration_seconds if ex.video else None,
            poster_url=poster,
        )

    async def day_view(
        self, user: User, goal_slug: str, week_number: int, day_number: int
    ) -> DayDetailOut:
        lp = await self.load(user, goal_slug)
        lang = user.lang.value
        wi, di = week_number - 1, day_number - 1
        if not 0 <= wi < len(lp.program.weeks) or not 0 <= di < len(lp.program.weeks[wi].days):
            raise NotFound("day_not_found")
        w = lp.program.weeks[wi]
        d, dev = w.days[di], lp.evaluation.weeks[wi].days[di]
        return DayDetailOut(
            id=d.id,
            goal=lp.goal.slug,
            week_id=w.id,
            week_number=w.number,
            number=d.number,
            title=loc(d, "title", lang),
            open=dev.open,
            lock=dev.lock,
            done=dev.done,
            total=dev.total,
            exercises=[
                self._item(user, ex, e.state, e.lock)
                for ex, e in zip(d.exercises, dev.exercises, strict=True)
            ],
        )

    async def exercise_view(self, user: User, exercise_id: int) -> ExerciseDetailOut:
        lp, _ = await self._load_for_exercise(user, exercise_id)
        found = lp.evaluation.find(exercise_id)
        assert found is not None
        wi, di, ev = found
        w = lp.program.weeks[wi]
        d = w.days[di]
        idx = next(i for i, e in enumerate(d.exercises) if e.id == exercise_id)
        ex = d.exercises[idx]
        if not ev.playable:
            raise Locked(ev.lock.value if ev.lock else "locked")
        progress = (await self.progress.for_exercises(user.id, [ex.id])).get(ex.id)
        video = None
        if ex.video is not None and self.media is not None:
            video = self.media.video_payload(ex.video, user.id)
        base = self._item(user, ex, ev.state, ev.lock)
        return ExerciseDetailOut(
            **base.model_dump(),
            description=loc(ex, "description", user.lang.value),
            goal=lp.goal.slug,
            day_id=d.id,
            day_number=d.number,
            week_id=w.id,
            week_number=w.number,
            prev_id=d.exercises[idx - 1].id if idx > 0 else None,
            next_id=d.exercises[idx + 1].id if idx + 1 < len(d.exercises) else None,
            video=video,
            watched_pct=progress.watched_pct if progress else 0,
        )

    # --- progress --------------------------------------------------------------------------

    async def record(
        self, user: User, exercise_id: int, *, watched_pct: int = 0, mark_done: bool = False
    ) -> CompleteOut:
        lp, _ = await self._load_for_exercise(user, exercise_id)
        found = lp.evaluation.find(exercise_id)
        assert found is not None
        wi, di, ev = found
        if not ev.playable:
            raise Locked(ev.lock.value if ev.lock else "locked")
        completes = mark_done or watched_pct >= COMPLETE_THRESHOLD
        await self.progress.record(user.id, exercise_id, watched_pct, completes)
        if completes:
            lp.completed.add(exercise_id)

        tree = [
            [[ExerciseRef(e.id, e.is_free) for e in d.exercises] for d in w.days]
            for w in lp.program.weeks
        ]
        after = evaluate(tree, lp.completed, paid=lp.paid)
        day = after.weeks[wi].days[di]
        state = next(e.state for e in day.exercises if e.id == exercise_id)
        next_id = next((e.id for e in day.exercises if e.state is State.CURRENT), None)
        return CompleteOut(
            exercise_id=exercise_id,
            state=state.value,
            day_complete=day.complete,
            week_complete=after.weeks[wi].complete,
            program_complete=after.total > 0 and after.done == after.total,
            next_exercise_id=next_id,
        )
