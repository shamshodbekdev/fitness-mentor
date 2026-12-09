"""Pydantic request/response models for the Mini App API (v1). Texts are already localized."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import Activity, Experience, Lang, PaymentStatus, Sex, Theme


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- auth / me -----------------------------------------------------------------------------


class AuthIn(BaseModel):
    init_data: str = Field(min_length=10, max_length=4096)


class ProfileIn(BaseModel):
    goal: str = Field(pattern=r"^(mass|loss)$")
    sex: Sex
    age: int = Field(ge=12, le=90)
    height_cm: int = Field(ge=120, le=230)
    weight_kg: float = Field(ge=30, le=300)
    activity: Activity
    experience: Experience


class ProfileOut(Out):
    goal_slug: str | None
    sex: Sex | None
    age: int | None
    height_cm: int | None
    weight_kg: float | None
    activity: Activity | None
    experience: Experience | None
    bmr: int | None
    tdee: int | None
    target_kcal: int | None
    protein_g: int | None
    fat_g: int | None
    carbs_g: int | None
    onboarded_at: datetime | None


class MeOut(BaseModel):
    id: int
    tg_id: int
    first_name: str
    username: str | None
    avatar_url: str | None = None
    lang: Lang
    theme: Theme
    has_access: bool
    onboarded: bool
    profile: ProfileOut | None
    app_name: str
    payment_mode: str
    bot_username: str


class AuthOut(BaseModel):
    token: str
    expires_in: int
    me: MeOut


class MePatch(BaseModel):
    lang: Lang | None = None
    theme: Theme | None = None


# --- content -------------------------------------------------------------------------------


class Progress(BaseModel):
    done: int
    total: int


class GoalOut(BaseModel):
    slug: str
    kind: str
    title: str
    subtitle: str
    locked: bool
    progress: Progress | None = None


class SectionOut(BaseModel):
    key: str  # workout | nutrition | supplements
    locked: bool
    progress: Progress | None = None


class GoalDetailOut(GoalOut):
    sections: list[SectionOut]


class WeekOut(BaseModel):
    id: int
    number: int
    title: str
    open: bool
    lock: str | None
    done: int
    total: int


class ProgramOut(BaseModel):
    goal: str
    title: str
    description: str
    done: int
    total: int
    has_access: bool
    weeks: list[WeekOut]


class DayOut(BaseModel):
    id: int
    number: int
    title: str
    open: bool
    lock: str | None
    done: int
    total: int


class WeekDetailOut(WeekOut):
    goal: str
    days: list[DayOut]


class ExerciseItemOut(BaseModel):
    id: int
    order: int
    title: str
    sets: int
    reps: str
    rest_seconds: int
    state: str
    lock: str | None
    is_free: bool
    duration: float | None
    poster_url: str | None


class DayDetailOut(DayOut):
    goal: str
    week_id: int
    week_number: int
    exercises: list[ExerciseItemOut]


class VideoOut(BaseModel):
    url: str
    poster_url: str | None
    duration: float
    expires_at: int


class ExerciseDetailOut(ExerciseItemOut):
    description: str
    goal: str
    day_id: int
    day_number: int
    week_id: int
    week_number: int
    prev_id: int | None
    next_id: int | None
    video: VideoOut | None
    watched_pct: int


class ProgressIn(BaseModel):
    watched_pct: int = Field(ge=0, le=100)


class CompleteOut(BaseModel):
    exercise_id: int
    state: str
    day_complete: bool
    week_complete: bool
    program_complete: bool
    next_exercise_id: int | None


# --- nutrition / supplements / farma ----------------------------------------------------------


class MealItemOut(BaseModel):
    food: str
    grams: int
    kcal: int
    protein: int
    fat: int
    carbs: int


class Macros(BaseModel):
    kcal: int
    protein: int
    fat: int
    carbs: int


class MealOut(BaseModel):
    id: int
    name: str
    time: str
    totals: Macros
    items: list[MealItemOut]
    alternatives: list[MealOut] = Field(default_factory=list)


class PlanDayOut(BaseModel):
    number: int
    totals: Macros
    meals: list[MealOut]


class NutritionOut(BaseModel):
    goal: str
    title: str
    description: str
    target_kcal: int
    locked: bool
    days: list[PlanDayOut]


class ShoppingItemOut(BaseModel):
    food: str
    grams: int


class ShoppingListOut(BaseModel):
    goal: str
    locked: bool
    items: list[ShoppingItemOut]


class SupplementOut(BaseModel):
    slug: str
    icon: str
    title: str
    what: str
    when: str
    dose: str
    notes: str


class FarmaTierOut(BaseModel):
    tier: str
    title: str
    published: bool
    body: str | None


class FarmaSectionOut(BaseModel):
    section: str
    tiers: list[FarmaTierOut]


class FarmaOut(BaseModel):
    locked: bool
    sections: list[FarmaSectionOut]


# --- payments ---------------------------------------------------------------------------------


class PaymentStatusOut(BaseModel):
    id: int
    status: PaymentStatus
    amount: int
    created_at: datetime
    decided_at: datetime | None
    reject_reason: str | None


class PaywallOut(BaseModel):
    price: int
    old_price: int | None
    currency: str
    has_access: bool
    demo: bool


class CardOut(BaseModel):
    brand: str
    number: str
    holder: str


class CheckoutOut(BaseModel):
    price: int
    currency: str
    demo: bool
    has_access: bool
    cards: list[CardOut]
    note: str
    receipt_link: str
    payment: PaymentStatusOut | None


# --- profile ----------------------------------------------------------------------------------


class StatsOut(BaseModel):
    workouts_done: int
    exercises_done: int
    streak: int
    active_days: int
    goals: dict[str, Progress]


class WeightIn(BaseModel):
    weight_kg: float = Field(ge=30, le=300)
    logged_on: date | None = None


class WeightOut(Out):
    id: int
    weight_kg: float
    logged_on: date


class ReminderIO(BaseModel):
    enabled: bool
    time: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    days_mask: int = Field(ge=1, le=127, default=127)


class EventIn(BaseModel):
    step: str = Field(pattern=r"^(app_open|paywall)$")
