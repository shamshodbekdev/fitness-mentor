"""Payment flow: checkout, receipt submission and the idempotent decision state machine.

pending ──approve──▶ approved   (creates a lifetime access grant)
   └─────reject────▶ rejected
Decisions lock the payment row (SELECT … FOR UPDATE); a second decision is a no-op.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from redis.asyncio import Redis
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import PaymentMode, Settings
from app.models import Payment, PaymentReceipt, User
from app.models.enums import FunnelStep, GrantSource, PaymentProviderName, PaymentStatus
from app.payments.registry import get_provider
from app.repositories.admin import AuditRepository, FunnelRepository
from app.repositories.payments import PaymentRepository
from app.repositories.users import UserRepository
from app.schemas.api import CardOut, CheckoutOut, PaymentStatusOut, PaywallOut
from app.services.access import AccessService
from app.services.app_settings import AppSettingsService
from app.services.errors import Conflict, Invalid, NotFound

MAX_RECEIPT_BYTES = 10 * 1024 * 1024
ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp", "application/pdf"}


@dataclass(slots=True)
class ReceiptIn:
    kind: str  # photo | document
    file_id: str
    file_unique_id: str
    mime: str
    size: int
    phash: str | None = None
    storage_key: str | None = None


@dataclass(slots=True)
class Decision:
    payment: Payment
    user: User
    changed: bool


def payment_out(p: Payment | None) -> PaymentStatusOut | None:
    if p is None:
        return None
    return PaymentStatusOut(
        id=p.id,
        status=p.status,
        amount=p.amount,
        created_at=p.created_at,
        decided_at=p.decided_at,
        reject_reason=p.reject_reason,
    )


class PaymentService:
    def __init__(self, session: AsyncSession, redis: Redis | None, settings: Settings) -> None:
        self.session = session
        self.redis = redis
        self.settings = settings
        self.repo = PaymentRepository(session)
        self.users = UserRepository(session)
        self.access = AccessService(session, redis)
        self.app_settings = AppSettingsService(session, redis)
        self.audit = AuditRepository(session)
        self.funnel = FunnelRepository(session)

    @property
    def demo(self) -> bool:
        return self.settings.payment_mode is PaymentMode.DEMO

    async def paywall(self, user: User) -> PaywallOut:
        s = await self.app_settings.get()
        return PaywallOut(
            price=s.price_uzs,
            old_price=s.old_price_uzs,
            currency="UZS",
            has_access=await self.access.has_full_access(user.id),
            demo=self.demo,
        )

    async def checkout(self, user: User, bot_username: str) -> CheckoutOut:
        s = await self.app_settings.get()
        info = get_provider().checkout(s, user.id)
        note = s.payment_note_ru if user.lang.value == "ru" else s.payment_note_uz
        return CheckoutOut(
            price=info.amount,
            currency=info.currency,
            demo=self.demo,
            has_access=await self.access.has_full_access(user.id),
            cards=[CardOut(**c.model_dump()) for c in info.cards],
            note=note,
            receipt_link=f"https://t.me/{bot_username}?start=receipt",
            payment=payment_out(await self.repo.latest_for_user(user.id)),
        )

    async def status(self, user: User) -> PaymentStatusOut | None:
        return payment_out(await self.repo.latest_for_user(user.id))

    # --- receipts --------------------------------------------------------------------------

    async def submit_receipt(self, user: User, receipt: ReceiptIn) -> Payment:
        if receipt.mime not in ALLOWED_MIME:
            raise Invalid("receipt_type")
        if receipt.size <= 0 or receipt.size > MAX_RECEIPT_BYTES:
            raise Invalid("receipt_size")
        if await self.access.has_full_access(user.id):
            raise Conflict("already_paid")
        if await self.repo.pending_for_user(user.id) is not None:
            raise Conflict("already_pending")
        if await self.repo.receipt_exists(
            file_unique_id=receipt.file_unique_id, phash=receipt.phash
        ):
            raise Conflict("duplicate_receipt")

        s = await self.app_settings.get()
        payment = Payment(
            user_id=user.id,
            provider=PaymentProviderName.MANUAL_CARD,
            amount=s.price_uzs,
            currency="UZS",
            status=PaymentStatus.PENDING,
            mode=self.settings.payment_mode.value,
            idempotency_key=f"rcpt:{receipt.file_unique_id}"[:64],
        )
        try:
            async with self.session.begin_nested():
                await self.repo.add(payment)
                await self.repo.add_receipt(
                    PaymentReceipt(
                        payment_id=payment.id,
                        kind=receipt.kind,
                        tg_file_id=receipt.file_id,
                        tg_file_unique_id=receipt.file_unique_id,
                        mime=receipt.mime,
                        size_bytes=receipt.size,
                        storage_key=receipt.storage_key,
                        phash=receipt.phash,
                    )
                )
        except IntegrityError as exc:  # concurrent submit or same file twice
            raise Conflict("already_pending") from exc
        await self.funnel.track(user.id, FunnelStep.RECEIPT)
        await self.audit.add(
            admin_id=None,
            action="payment.created",
            entity="payment",
            entity_id=payment.id,
            data={"user_id": user.id, "amount": payment.amount},
            channel="bot",
        )
        await self.session.refresh(payment, ["receipts"])
        return payment

    # --- decisions -------------------------------------------------------------------------

    async def _decide(
        self,
        payment_id: int,
        status: PaymentStatus,
        *,
        admin_id: int | None,
        reason: str | None,
        channel: str,
    ) -> Decision:
        payment = await self.repo.get(payment_id, for_update=True)
        if payment is None:
            raise NotFound("payment_not_found")
        user = await self.users.get(payment.user_id)
        assert user is not None
        if payment.status is not PaymentStatus.PENDING:
            return Decision(payment, user, changed=False)

        payment.status = status
        payment.decided_at = datetime.now(UTC)
        payment.decided_by_admin_id = admin_id
        if status is PaymentStatus.APPROVED:
            await self.access.grant(user.id, GrantSource.PAYMENT, payment_id=payment.id)
            await self.funnel.track(user.id, FunnelStep.PAID)
        else:
            payment.reject_reason = (reason or "").strip()[:500] or None
        await self.audit.add(
            admin_id=admin_id,
            action=f"payment.{status.value}",
            entity="payment",
            entity_id=payment.id,
            data={"user_id": user.id, "amount": payment.amount, "reason": payment.reject_reason},
            channel=channel,
        )
        await self.session.flush()
        return Decision(payment, user, changed=True)

    async def approve(self, payment_id: int, *, admin_id: int | None, channel: str) -> Decision:
        return await self._decide(
            payment_id, PaymentStatus.APPROVED, admin_id=admin_id, reason=None, channel=channel
        )

    async def reject(
        self, payment_id: int, *, admin_id: int | None, reason: str, channel: str
    ) -> Decision:
        return await self._decide(
            payment_id, PaymentStatus.REJECTED, admin_id=admin_id, reason=reason, channel=channel
        )
