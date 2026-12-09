from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import ColumnElement, func, select, update
from sqlalchemy.dialects.postgresql import insert

from app.models import (
    AccessGrant,
    AdminUser,
    AuditLog,
    Broadcast,
    FunnelEvent,
    SupportMessage,
    User,
)
from app.models.enums import AdminRole, BroadcastSegment, BroadcastStatus, FunnelStep
from app.repositories.base import Repository


class AdminRepository(Repository):
    async def get(self, admin_id: int) -> AdminUser | None:
        return await self.session.get(AdminUser, admin_id)

    async def by_username(self, username: str) -> AdminUser | None:
        return await self.session.scalar(
            select(AdminUser).where(func.lower(AdminUser.username) == username.lower())
        )

    async def by_tg_id(self, tg_id: int, *, include_inactive: bool = False) -> AdminUser | None:
        stmt = select(AdminUser).where(AdminUser.tg_id == tg_id)
        if not include_inactive:
            stmt = stmt.where(AdminUser.is_active.is_(True))
        return await self.session.scalar(stmt)

    async def upsert_superadmin(self, tg_id: int) -> AdminUser:
        """Create or re-activate a pinned superadmin; safe under concurrent workers."""
        stmt = (
            insert(AdminUser)
            .values(role=AdminRole.SUPERADMIN, tg_id=tg_id, display_name=str(tg_id), is_active=True)
            .on_conflict_do_update(
                index_elements=[AdminUser.tg_id],
                set_={"role": AdminRole.SUPERADMIN, "is_active": True},
            )
            .returning(AdminUser)
            .execution_options(populate_existing=True)
        )
        admin = await self.session.scalar(stmt)
        assert admin is not None
        return admin

    async def all_tg_admins(self) -> Sequence[AdminUser]:
        """Every admin with a Telegram ID, active or not (for per-chat command scopes)."""
        return (
            await self.session.scalars(
                select(AdminUser).where(AdminUser.tg_id.is_not(None)).order_by(AdminUser.id)
            )
        ).all()

    async def all_admins(self) -> Sequence[AdminUser]:
        return (await self.session.scalars(select(AdminUser).order_by(AdminUser.id))).all()

    async def bot_admins(self) -> Sequence[AdminUser]:
        return (
            await self.session.scalars(
                select(AdminUser)
                .where(AdminUser.tg_id.is_not(None), AdminUser.is_active.is_(True))
                .order_by(AdminUser.id)
            )
        ).all()

    async def count_superadmins_with_tg(self) -> int:
        return int(
            await self.session.scalar(
                select(func.count()).where(
                    AdminUser.role == AdminRole.SUPERADMIN, AdminUser.tg_id.is_not(None)
                )
            )
            or 0
        )

    async def add(self, admin: AdminUser) -> AdminUser:
        self.session.add(admin)
        await self.session.flush()
        return admin

    async def touch_login(self, admin_id: int) -> None:
        await self.session.execute(
            update(AdminUser)
            .where(AdminUser.id == admin_id)
            .values(last_login_at=datetime.now(UTC))
        )


class AuditRepository(Repository):
    async def add(
        self,
        *,
        admin_id: int | None,
        action: str,
        entity: str,
        entity_id: str | int | None = None,
        data: dict[str, Any] | None = None,
        channel: str = "web",
        ip: str | None = None,
    ) -> None:
        self.session.add(
            AuditLog(
                admin_id=admin_id,
                action=action,
                entity=entity,
                entity_id=None if entity_id is None else str(entity_id),
                data=data or {},
                channel=channel,
                ip=ip,
            )
        )

    async def page(
        self, *, limit: int = 100, offset: int = 0
    ) -> tuple[Sequence[tuple[AuditLog, AdminUser | None]], int]:
        total = await self.session.scalar(select(func.count()).select_from(AuditLog))
        rows = await self.session.execute(
            select(AuditLog, AdminUser)
            .outerjoin(AdminUser, AdminUser.id == AuditLog.admin_id)
            .order_by(AuditLog.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return [(a, b) for a, b in rows.all()], int(total or 0)


class FunnelRepository(Repository):
    async def track(self, user_id: int, step: FunnelStep) -> None:
        await self.session.execute(
            insert(FunnelEvent)
            .values(user_id=user_id, step=step)
            .on_conflict_do_nothing(index_elements=[FunnelEvent.user_id, FunnelEvent.step])
        )

    async def counts(self, since: datetime | None = None) -> dict[str, int]:
        stmt = select(FunnelEvent.step, func.count()).group_by(FunnelEvent.step)
        if since is not None:
            stmt = stmt.where(FunnelEvent.created_at >= since)
        rows = await self.session.execute(stmt)
        return {str(step): int(n) for step, n in rows.all()}


class BroadcastRepository(Repository):
    async def get(self, broadcast_id: int, *, for_update: bool = False) -> Broadcast | None:
        stmt = select(Broadcast).where(Broadcast.id == broadcast_id)
        if for_update:
            stmt = stmt.with_for_update(skip_locked=True)
        return await self.session.scalar(stmt)

    async def add(self, b: Broadcast) -> Broadcast:
        self.session.add(b)
        await self.session.flush()
        return b

    async def recent(self, limit: int = 50) -> Sequence[Broadcast]:
        return (
            await self.session.scalars(select(Broadcast).order_by(Broadcast.id.desc()).limit(limit))
        ).all()

    async def due_scheduled(self, now: datetime) -> Sequence[Broadcast]:
        return (
            await self.session.scalars(
                select(Broadcast).where(
                    Broadcast.status == BroadcastStatus.SCHEDULED, Broadcast.scheduled_at <= now
                )
            )
        ).all()

    def _segment_filter(self, segment: BroadcastSegment) -> list[ColumnElement[bool]]:
        active = select(AccessGrant.user_id).where(AccessGrant.revoked_at.is_(None))
        base: list[ColumnElement[bool]] = [
            User.is_banned.is_(False),
            User.is_blocked_bot.is_(False),
        ]
        match segment:
            case BroadcastSegment.PAID:
                base.append(User.id.in_(active))
            case BroadcastSegment.UNPAID:
                base.append(User.id.not_in(active))
            case BroadcastSegment.LANG_UZ:
                base.append(User.lang == "uz")
            case BroadcastSegment.LANG_RU:
                base.append(User.lang == "ru")
            case BroadcastSegment.ALL:
                pass
        return base

    async def count_audience(self, segment: BroadcastSegment) -> int:
        return int(
            await self.session.scalar(
                select(func.count()).select_from(User).where(*self._segment_filter(segment))
            )
            or 0
        )

    async def audience_batch(
        self, segment: BroadcastSegment, after_user_id: int, limit: int
    ) -> Sequence[tuple[int, int, str]]:
        rows = await self.session.execute(
            select(User.id, User.tg_id, User.lang)
            .where(*self._segment_filter(segment), User.id > after_user_id)
            .order_by(User.id)
            .limit(limit)
        )
        return [(i, t, str(lang)) for i, t, lang in rows.all()]


class SupportRepository(Repository):
    async def add(self, msg: SupportMessage) -> SupportMessage:
        self.session.add(msg)
        await self.session.flush()
        return msg

    async def by_admin_message(self, chat_id: int, message_id: int) -> SupportMessage | None:
        return await self.session.scalar(
            select(SupportMessage).where(
                SupportMessage.admin_chat_id == chat_id,
                SupportMessage.admin_message_id == message_id,
            )
        )
