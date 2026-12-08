"""User lifecycle: registration from Telegram, preferences, onboarding, stats, weight, reminders."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import TelegramUser
from app.models import Reminder, User, UserProfile, WeightLog
from app.models.enums import FunnelStep, Lang, Theme
from app.repositories.admin import FunnelRepository
from app.repositories.content import ContentRepository
from app.repositories.progress import ProgressRepository
from app.repositories.users import (
    ProfileRepository,
    ReminderRepository,
    UserRepository,
    WeightRepository,
)
from app.schemas.api import ProfileIn, Progress, ReminderIO, StatsOut
from app.services.errors import NotFound
from app.services.nutrition_calc import calculate_targets
from app.services.progression import ExerciseRef, evaluate

TASHKENT = ZoneInfo("Asia/Tashkent")


def today_local() -> date:
    return datetime.now(TASHKENT).date()


def compute_streak(dates_desc: list[date], today: date) -> int:
    """Consecutive active days ending today (or yesterday, so the streak survives until tonight)."""
    if not dates_desc:
        return 0
    days = set(dates_desc)
    cursor = today if today in days else today - timedelta(days=1)
    streak = 0
    while cursor in days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


class UserService:
    def __init__(self, session: AsyncSession, redis: Redis | None = None) -> None:
        self.session = session
        self.redis = redis
        self.users = UserRepository(session)
        self.profiles = ProfileRepository(session)
        self.weights = WeightRepository(session)
        self.reminders = ReminderRepository(session)
        self.progress = ProgressRepository(session)
        self.funnel = FunnelRepository(session)

    async def register(self, tg: TelegramUser, start_param: str | None = None) -> tuple[User, bool]:
        user, created = await self.users.upsert_from_telegram(
            tg.id, tg.first_name, tg.last_name, tg.username, tg.language_code
        )
        if created and start_param:
            user.start_param = start_param[:64]
        return user, created

    async def track(self, user_id: int, step: FunnelStep) -> None:
        await self.funnel.track(user_id, step)

    async def update_prefs(
        self, user: User, *, lang: Lang | None = None, theme: Theme | None = None
    ) -> User:
        if lang is not None:
            user.lang = lang
            user.lang_selected = True
        if theme is not None:
            user.theme = theme
        await self.session.flush()
        return user

    async def get_profile(self, user_id: int) -> UserProfile | None:
        return await self.profiles.get(user_id)

    async def save_profile(self, user: User, data: ProfileIn) -> UserProfile:
        targets = calculate_targets(
            sex=data.sex,
            age=data.age,
            height_cm=data.height_cm,
            weight_kg=data.weight_kg,
            activity=data.activity,
            goal=data.goal,
        )
        profile = await self.profiles.get(user.id) or UserProfile(user_id=user.id)
        profile.goal_slug = data.goal
        profile.sex = data.sex
        profile.age = data.age
        profile.height_cm = data.height_cm
        profile.weight_kg = data.weight_kg
        profile.activity = data.activity
        profile.experience = data.experience
        profile.bmr = targets.bmr
        profile.tdee = targets.tdee
        profile.target_kcal = targets.kcal
        profile.protein_g = targets.protein_g
        profile.fat_g = targets.fat_g
        profile.carbs_g = targets.carbs_g
        profile.onboarded_at = profile.onboarded_at or datetime.now(UTC)
        saved = await self.profiles.save(profile)
        await self.weights.upsert(user.id, today_local(), data.weight_kg)
        return saved

    async def stats(self, user: User, *, paid: bool) -> StatsOut:
        dates = list(await self.progress.completion_dates(user.id))
        completed = await self.progress.completed_ids(user.id)
        content = ContentRepository(self.session)
        goals: dict[str, Progress] = {}
        workouts_done = 0
        for goal in await content.goals():
            program = await content.program_tree(goal.id)
            if program is None:
                continue
            tree = [
                [[ExerciseRef(e.id, e.is_free) for e in d.exercises] for d in w.days]
                for w in program.weeks
            ]
            ev = evaluate(tree, completed, paid=paid)
            goals[goal.slug] = Progress(done=ev.done, total=ev.total)
            workouts_done += sum(1 for w in ev.weeks for d in w.days if d.complete)
        return StatsOut(
            workouts_done=workouts_done,
            exercises_done=len(completed),
            streak=compute_streak(dates, today_local()),
            active_days=len(dates),
            goals=goals,
        )

    # --- weight ----------------------------------------------------------------------------

    async def weight_logs(self, user_id: int) -> list[WeightLog]:
        return list(reversed(await self.weights.recent(user_id)))

    async def log_weight(self, user_id: int, weight_kg: float, on: date | None) -> WeightLog:
        return await self.weights.upsert(user_id, on or today_local(), round(weight_kg, 1))

    async def delete_weight(self, user_id: int, log_id: int) -> None:
        if not await self.weights.delete(user_id, log_id):
            raise NotFound("weight_not_found")

    # --- reminders -------------------------------------------------------------------------

    async def get_reminder(self, user_id: int) -> ReminderIO:
        r = await self.reminders.get(user_id)
        if r is None:
            return ReminderIO(enabled=False, time="18:00", days_mask=127)
        return ReminderIO(
            enabled=r.enabled, time=r.time_local.strftime("%H:%M"), days_mask=r.days_mask
        )

    async def set_reminder(self, user_id: int, data: ReminderIO) -> ReminderIO:
        hh, mm = (int(x) for x in data.time.split(":"))
        r = await self.reminders.get(user_id) or Reminder(user_id=user_id)
        r.enabled = data.enabled
        r.time_local = time(hh, mm)
        r.days_mask = data.days_mask
        r.tz = "Asia/Tashkent"
        await self.reminders.save(r)
        return data
