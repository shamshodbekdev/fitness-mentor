from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import selectinload

from app.models import AccessGrant, Payment, PaymentReceipt, User
from app.models.enums import GrantSource, PaymentStatus
from app.repositories.base import Repository


class PaymentRepository(Repository):
    async def get(self, payment_id: int, *, for_update: bool = False) -> Payment | None:
        stmt = select(Payment).where(Payment.id == payment_id)
        if for_update:
            stmt = stmt.with_for_update()
        return await self.session.scalar(stmt)

    async def pending_for_user(self, user_id: int) -> Payment | None:
        return await self.session.scalar(
            select(Payment).where(
                Payment.user_id == user_id, Payment.status == PaymentStatus.PENDING
            )
        )

    async def latest_for_user(self, user_id: int) -> Payment | None:
        return await self.session.scalar(
            select(Payment)
            .where(Payment.user_id == user_id)
            .order_by(Payment.created_at.desc(), Payment.id.desc())
            .limit(1)
        )

    async def add(self, payment: Payment) -> Payment:
        self.session.add(payment)
        await self.session.flush()
        return payment

    async def add_receipt(self, receipt: PaymentReceipt) -> PaymentReceipt:
        self.session.add(receipt)
        await self.session.flush()
        return receipt

    async def receipt_exists(self, *, file_unique_id: str, phash: str | None) -> bool:
        conds = [PaymentReceipt.tg_file_unique_id == file_unique_id]
        if phash:
            conds.append(PaymentReceipt.phash == phash)
        found = await self.session.scalar(
            select(PaymentReceipt.id)
            .join(Payment, Payment.id == PaymentReceipt.payment_id)
            .where(or_(*conds), Payment.status != PaymentStatus.REJECTED)
            .limit(1)
        )
        return found is not None

    async def page(
        self,
        *,
        status: PaymentStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[Sequence[tuple[Payment, User]], int]:
        stmt = select(Payment, User).join(User, User.id == Payment.user_id)
        if status is not None:
            stmt = stmt.where(Payment.status == status)
        total = await self.session.scalar(select(func.count()).select_from(stmt.subquery()))
        rows = await self.session.execute(
            stmt.options(selectinload(Payment.receipts))
            .order_by(Payment.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return [(p, u) for p, u in rows.tuples().all()], int(total or 0)

    async def count_pending(self) -> int:
        return int(
            await self.session.scalar(
                select(func.count()).where(Payment.status == PaymentStatus.PENDING)
            )
            or 0
        )


class AccessRepository(Repository):
    async def active_grant(self, user_id: int, scope: str = "full") -> AccessGrant | None:
        return await self.session.scalar(
            select(AccessGrant).where(
                AccessGrant.user_id == user_id,
                AccessGrant.scope == scope,
                AccessGrant.revoked_at.is_(None),
            )
        )

    async def grant(
        self,
        user_id: int,
        source: GrantSource,
        *,
        payment_id: int | None = None,
        admin_id: int | None = None,
        scope: str = "full",
    ) -> AccessGrant:
        existing = await self.active_grant(user_id, scope)
        if existing is not None:
            return existing
        grant = AccessGrant(
            user_id=user_id,
            scope=scope,
            source=source,
            payment_id=payment_id,
            granted_by_admin_id=admin_id,
        )
        self.session.add(grant)
        await self.session.flush()
        return grant

    async def revoke(self, user_id: int, reason: str, scope: str = "full") -> bool:
        result = await self.session.execute(
            update(AccessGrant)
            .where(
                AccessGrant.user_id == user_id,
                AccessGrant.scope == scope,
                AccessGrant.revoked_at.is_(None),
            )
            .values(revoked_at=datetime.now(UTC), revoked_reason=reason)
        )
        return bool(result.rowcount)  # type: ignore[attr-defined]
