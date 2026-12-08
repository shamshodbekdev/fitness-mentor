"""Business KPIs for the bot and web dashboards."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any

from sqlalchemy import Date, cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AccessGrant, ExerciseProgress, FunnelEvent, Payment, User
from app.models.enums import FunnelStep, PaymentStatus


@dataclass(slots=True)
class Summary:
    total: int
    today: int
    d7: int
    d30: int
    paid: int
    conversion: float
    revenue: int
    revenue30: int
    trial: int
    pending: int
    active7: int

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


class StatsService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def _count(self, stmt: Any) -> int:
        return int(await self.session.scalar(stmt) or 0)

    async def summary(self) -> Summary:
        now = datetime.now(UTC)
        midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
        users = select(func.count()).select_from(User)
        total = await self._count(users)
        today = await self._count(users.where(User.created_at >= midnight))
        d7 = await self._count(users.where(User.created_at >= now - timedelta(days=7)))
        d30 = await self._count(users.where(User.created_at >= now - timedelta(days=30)))
        paid = await self._count(
            select(func.count(func.distinct(AccessGrant.user_id))).where(
                AccessGrant.revoked_at.is_(None)
            )
        )
        approved = select(func.coalesce(func.sum(Payment.amount), 0)).where(
            Payment.status == PaymentStatus.APPROVED
        )
        revenue = await self._count(approved)
        revenue30 = await self._count(
            approved.where(Payment.decided_at >= now - timedelta(days=30))
        )
        active_ids = select(ExerciseProgress.user_id).where(
            ExerciseProgress.updated_at >= now - timedelta(days=7)
        )
        active7 = await self._count(
            select(func.count(func.distinct(User.id))).where(
                User.last_seen_at >= now - timedelta(days=7)
            )
        )
        paid_ids = select(AccessGrant.user_id).where(AccessGrant.revoked_at.is_(None))
        trial = await self._count(
            select(func.count(func.distinct(ExerciseProgress.user_id))).where(
                ExerciseProgress.user_id.in_(active_ids),
                ExerciseProgress.user_id.not_in(paid_ids),
            )
        )
        pending = await self._count(
            select(func.count()).where(Payment.status == PaymentStatus.PENDING)
        )
        return Summary(
            total=total,
            today=today,
            d7=d7,
            d30=d30,
            paid=paid,
            conversion=round(paid / total * 100, 1) if total else 0.0,
            revenue=revenue,
            revenue30=revenue30,
            trial=trial,
            pending=pending,
            active7=active7,
        )

    async def funnel(self) -> list[tuple[str, int]]:
        rows = await self.session.execute(
            select(FunnelEvent.step, func.count()).group_by(FunnelEvent.step)
        )
        counts = {str(s): int(n) for s, n in rows.tuples().all()}
        return [(step.value, counts.get(step.value, 0)) for step in FunnelStep]

    async def daily(self, days: int = 30) -> dict[str, list[Any]]:
        start = (datetime.now(UTC) - timedelta(days=days - 1)).date()
        labels = [start + timedelta(days=i) for i in range(days)]
        u_day = cast(User.created_at, Date)
        users = dict(
            (
                await self.session.execute(
                    select(u_day, func.count()).where(u_day >= start).group_by(u_day)
                )
            )
            .tuples()
            .all()
        )
        p_day = cast(Payment.decided_at, Date)
        revenue = dict(
            (
                await self.session.execute(
                    select(p_day, func.sum(Payment.amount))
                    .where(Payment.status == PaymentStatus.APPROVED, p_day >= start)
                    .group_by(p_day)
                )
            )
            .tuples()
            .all()
        )

        def _v(d: dict[date, Any], k: date) -> int:
            return int(d.get(k) or 0)

        return {
            "labels": [d.strftime("%d.%m") for d in labels],
            "users": [_v(users, d) for d in labels],
            "revenue": [_v(revenue, d) for d in labels],
        }
