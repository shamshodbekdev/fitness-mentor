from __future__ import annotations

from sqlalchemy import ForeignKey, Integer, SmallInteger, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class NutritionPlan(TimestampMixin, Base):
    __tablename__ = "nutrition_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    goal_id: Mapped[int] = mapped_column(ForeignKey("goals.id", ondelete="CASCADE"), unique=True)
    title_uz: Mapped[str] = mapped_column(String(160))
    title_ru: Mapped[str] = mapped_column(String(160))
    description_uz: Mapped[str] = mapped_column(Text, default="")
    description_ru: Mapped[str] = mapped_column(Text, default="")
    target_kcal: Mapped[int] = mapped_column(Integer, default=0)

    days: Mapped[list[PlanDay]] = relationship(
        back_populates="plan", order_by="PlanDay.number", lazy="noload"
    )


class PlanDay(Base):
    __tablename__ = "plan_days"
    __table_args__ = (UniqueConstraint("plan_id", "number"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan_id: Mapped[int] = mapped_column(
        ForeignKey("nutrition_plans.id", ondelete="CASCADE"), index=True
    )
    number: Mapped[int] = mapped_column(SmallInteger)

    plan: Mapped[NutritionPlan] = relationship(back_populates="days")
    meals: Mapped[list[Meal]] = relationship(
        back_populates="day", order_by="Meal.order", lazy="noload"
    )


class Meal(Base):
    __tablename__ = "meals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan_day_id: Mapped[int] = mapped_column(
        ForeignKey("plan_days.id", ondelete="CASCADE"), index=True
    )
    order: Mapped[int] = mapped_column(SmallInteger, default=0)
    name_uz: Mapped[str] = mapped_column(String(80))
    name_ru: Mapped[str] = mapped_column(String(80))
    time_hint: Mapped[str] = mapped_column(String(16), default="")
    # When set, this meal is an alternative option for the referenced meal.
    alternative_of_id: Mapped[int | None] = mapped_column(
        ForeignKey("meals.id", ondelete="CASCADE"), index=True
    )

    day: Mapped[PlanDay] = relationship(back_populates="meals")
    items: Mapped[list[MealItem]] = relationship(
        back_populates="meal", order_by="MealItem.order", lazy="noload"
    )


class MealItem(Base):
    __tablename__ = "meal_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    meal_id: Mapped[int] = mapped_column(ForeignKey("meals.id", ondelete="CASCADE"), index=True)
    order: Mapped[int] = mapped_column(SmallInteger, default=0)
    food_uz: Mapped[str] = mapped_column(String(120))
    food_ru: Mapped[str] = mapped_column(String(120))
    grams: Mapped[int] = mapped_column(Integer)
    kcal: Mapped[int] = mapped_column(Integer)
    protein_g: Mapped[int] = mapped_column(Integer, default=0)
    fat_g: Mapped[int] = mapped_column(Integer, default=0)
    carbs_g: Mapped[int] = mapped_column(Integer, default=0)

    meal: Mapped[Meal] = relationship(back_populates="items")
