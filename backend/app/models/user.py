from __future__ import annotations

from datetime import date, datetime, time

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.names import display_name
from app.models.base import Base, TimestampMixin, str_enum
from app.models.enums import Activity, Experience, Lang, Sex, Theme


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    tg_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    username: Mapped[str | None] = mapped_column(String(64))
    first_name: Mapped[str] = mapped_column(String(128), default="")
    last_name: Mapped[str | None] = mapped_column(String(128))
    language_code: Mapped[str | None] = mapped_column(String(16))
    lang: Mapped[Lang] = mapped_column(str_enum(Lang, "lang"), default=Lang.UZ)
    lang_selected: Mapped[bool] = mapped_column(Boolean, default=False)
    theme: Mapped[Theme] = mapped_column(str_enum(Theme, "theme"), default=Theme.SYSTEM)
    is_banned: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    is_blocked_bot: Mapped[bool] = mapped_column(Boolean, default=False)
    start_param: Mapped[str | None] = mapped_column(String(64))
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Telegram profile photo cached in media storage (served by /api/v1/users/{id}/avatar).
    avatar_key: Mapped[str | None] = mapped_column(String(128))
    avatar_file_uid: Mapped[str | None] = mapped_column(String(64))
    avatar_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    profile: Mapped[UserProfile | None] = relationship(back_populates="user", lazy="raise")

    @property
    def display_name(self) -> str:
        return display_name(self.first_name, self.username, self.tg_id)


class UserProfile(TimestampMixin, Base):
    __tablename__ = "user_profiles"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    goal_slug: Mapped[str | None] = mapped_column(String(32))
    sex: Mapped[Sex | None] = mapped_column(str_enum(Sex, "sex"))
    age: Mapped[int | None] = mapped_column(SmallInteger)
    height_cm: Mapped[int | None] = mapped_column(SmallInteger)
    weight_kg: Mapped[float | None] = mapped_column(Numeric(5, 1, asdecimal=False))
    activity: Mapped[Activity | None] = mapped_column(str_enum(Activity, "activity"))
    experience: Mapped[Experience | None] = mapped_column(str_enum(Experience, "experience"))
    bmr: Mapped[int | None] = mapped_column(Integer)
    tdee: Mapped[int | None] = mapped_column(Integer)
    target_kcal: Mapped[int | None] = mapped_column(Integer)
    protein_g: Mapped[int | None] = mapped_column(Integer)
    fat_g: Mapped[int | None] = mapped_column(Integer)
    carbs_g: Mapped[int | None] = mapped_column(Integer)
    onboarded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped[User] = relationship(back_populates="profile")


class WeightLog(TimestampMixin, Base):
    __tablename__ = "weight_logs"
    __table_args__ = (UniqueConstraint("user_id", "logged_on"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    weight_kg: Mapped[float] = mapped_column(Numeric(5, 1, asdecimal=False))
    logged_on: Mapped[date] = mapped_column(Date)


class Reminder(TimestampMixin, Base):
    __tablename__ = "reminders"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    enabled: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    time_local: Mapped[time] = mapped_column(Time, default=time(18, 0))
    tz: Mapped[str] = mapped_column(String(48), default="Asia/Tashkent")
    days_mask: Mapped[int] = mapped_column(SmallInteger, default=0b1111111)  # bit0 = Monday
    last_sent_on: Mapped[date | None] = mapped_column(Date)
