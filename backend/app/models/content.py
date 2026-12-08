from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin, TimestampMixin, str_enum
from app.models.enums import FarmaSection, FarmaTier, GoalKind, VideoStatus


class Goal(TimestampMixin, Base):
    __tablename__ = "goals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(32), unique=True)
    kind: Mapped[GoalKind] = mapped_column(str_enum(GoalKind, "goal_kind"))
    title_uz: Mapped[str] = mapped_column(String(120))
    title_ru: Mapped[str] = mapped_column(String(120))
    subtitle_uz: Mapped[str] = mapped_column(String(255), default="")
    subtitle_ru: Mapped[str] = mapped_column(String(255), default="")
    order: Mapped[int] = mapped_column(SmallInteger, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    program: Mapped[Program | None] = relationship(back_populates="goal", lazy="noload")


class Program(TimestampMixin, Base):
    __tablename__ = "programs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    goal_id: Mapped[int] = mapped_column(ForeignKey("goals.id", ondelete="CASCADE"), unique=True)
    title_uz: Mapped[str] = mapped_column(String(120))
    title_ru: Mapped[str] = mapped_column(String(120))
    description_uz: Mapped[str] = mapped_column(Text, default="")
    description_ru: Mapped[str] = mapped_column(Text, default="")

    goal: Mapped[Goal] = relationship(back_populates="program")
    weeks: Mapped[list[Week]] = relationship(
        back_populates="program", order_by="Week.number", lazy="noload"
    )


class Week(TimestampMixin, Base):
    __tablename__ = "weeks"
    __table_args__ = (UniqueConstraint("program_id", "number"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    program_id: Mapped[int] = mapped_column(
        ForeignKey("programs.id", ondelete="CASCADE"), index=True
    )
    number: Mapped[int] = mapped_column(SmallInteger)
    title_uz: Mapped[str] = mapped_column(String(120), default="")
    title_ru: Mapped[str] = mapped_column(String(120), default="")

    program: Mapped[Program] = relationship(back_populates="weeks")
    days: Mapped[list[Day]] = relationship(
        back_populates="week", order_by="Day.number", lazy="noload"
    )


class Day(TimestampMixin, Base):
    __tablename__ = "days"
    __table_args__ = (UniqueConstraint("week_id", "number"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    week_id: Mapped[int] = mapped_column(ForeignKey("weeks.id", ondelete="CASCADE"), index=True)
    number: Mapped[int] = mapped_column(SmallInteger)
    title_uz: Mapped[str] = mapped_column(String(120), default="")
    title_ru: Mapped[str] = mapped_column(String(120), default="")

    week: Mapped[Week] = relationship(back_populates="days")
    exercises: Mapped[list[Exercise]] = relationship(
        back_populates="day", order_by="Exercise.order", lazy="noload"
    )


class Video(CreatedAtMixin, Base):
    __tablename__ = "videos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    storage_key: Mapped[str] = mapped_column(String(255), unique=True)
    poster_key: Mapped[str | None] = mapped_column(String(255))
    mime: Mapped[str] = mapped_column(String(64), default="video/mp4")
    duration_seconds: Mapped[float] = mapped_column(Float, default=0)
    size_bytes: Mapped[int] = mapped_column(BigInteger, default=0)
    width: Mapped[int | None] = mapped_column(SmallInteger)
    height: Mapped[int | None] = mapped_column(SmallInteger)
    status: Mapped[VideoStatus] = mapped_column(
        str_enum(VideoStatus, "video_status"), default=VideoStatus.PROCESSING
    )
    checksum: Mapped[str | None] = mapped_column(String(64))


class Exercise(TimestampMixin, Base):
    __tablename__ = "exercises"
    __table_args__ = (Index("ix_exercises_day_order", "day_id", "order"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    day_id: Mapped[int] = mapped_column(ForeignKey("days.id", ondelete="CASCADE"))
    order: Mapped[int] = mapped_column(SmallInteger, default=0)
    title_uz: Mapped[str] = mapped_column(String(160))
    title_ru: Mapped[str] = mapped_column(String(160))
    description_uz: Mapped[str] = mapped_column(Text, default="")
    description_ru: Mapped[str] = mapped_column(Text, default="")
    sets: Mapped[int] = mapped_column(SmallInteger, default=3)
    reps: Mapped[str] = mapped_column(String(32), default="10")
    rest_seconds: Mapped[int] = mapped_column(SmallInteger, default=60)
    video_id: Mapped[int | None] = mapped_column(ForeignKey("videos.id", ondelete="SET NULL"))
    is_free: Mapped[bool] = mapped_column(Boolean, default=False)

    day: Mapped[Day] = relationship(back_populates="exercises")
    video: Mapped[Video | None] = relationship(lazy="joined")


class ExerciseProgress(Base):
    __tablename__ = "exercise_progress"
    __table_args__ = (UniqueConstraint("user_id", "exercise_id"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    exercise_id: Mapped[int] = mapped_column(
        ForeignKey("exercises.id", ondelete="CASCADE"), index=True
    )
    watched_pct: Mapped[int] = mapped_column(SmallInteger, default=0)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SupplementGuide(TimestampMixin, Base):
    __tablename__ = "supplement_guides"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(48), unique=True)
    order: Mapped[int] = mapped_column(SmallInteger, default=0)
    icon: Mapped[str] = mapped_column(String(16), default="")
    title_uz: Mapped[str] = mapped_column(String(120))
    title_ru: Mapped[str] = mapped_column(String(120))
    what_uz: Mapped[str] = mapped_column(Text, default="")
    what_ru: Mapped[str] = mapped_column(Text, default="")
    when_uz: Mapped[str] = mapped_column(Text, default="")
    when_ru: Mapped[str] = mapped_column(Text, default="")
    dose_uz: Mapped[str] = mapped_column(Text, default="")
    dose_ru: Mapped[str] = mapped_column(Text, default="")
    notes_uz: Mapped[str] = mapped_column(Text, default="")
    notes_ru: Mapped[str] = mapped_column(Text, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class FarmaCourse(TimestampMixin, Base):
    __tablename__ = "farma_courses"
    __table_args__ = (UniqueConstraint("section", "tier"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    section: Mapped[FarmaSection] = mapped_column(str_enum(FarmaSection, "farma_section"))
    tier: Mapped[FarmaTier] = mapped_column(str_enum(FarmaTier, "farma_tier"))
    title_uz: Mapped[str] = mapped_column(String(160))
    title_ru: Mapped[str] = mapped_column(String(160))
    body_uz: Mapped[str] = mapped_column(Text, default="")
    body_ru: Mapped[str] = mapped_column(Text, default="")
    is_published: Mapped[bool] = mapped_column(Boolean, default=False)
