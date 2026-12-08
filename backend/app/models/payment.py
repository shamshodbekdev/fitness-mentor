from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, str_enum
from app.models.enums import GrantSource, PaymentProviderName, PaymentStatus


class Payment(TimestampMixin, Base):
    __tablename__ = "payments"
    __table_args__ = (
        # At most one pending payment per user (anti-abuse, enforced by the database).
        Index(
            "uq_payments_one_pending_per_user",
            "user_id",
            unique=True,
            postgresql_where=text("status = 'pending'"),
        ),
        Index("ix_payments_status_created", "status", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    provider: Mapped[PaymentProviderName] = mapped_column(
        str_enum(PaymentProviderName, "payment_provider")
    )
    amount: Mapped[int] = mapped_column(BigInteger)  # whole so'm, integer only
    currency: Mapped[str] = mapped_column(String(3), default="UZS")
    status: Mapped[PaymentStatus] = mapped_column(
        str_enum(PaymentStatus, "payment_status"), default=PaymentStatus.PENDING
    )
    mode: Mapped[str] = mapped_column(String(8), default="demo")
    reject_reason: Mapped[str | None] = mapped_column(Text)
    decided_by_admin_id: Mapped[int | None] = mapped_column(
        ForeignKey("admin_users.id", ondelete="SET NULL")
    )
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    idempotency_key: Mapped[str] = mapped_column(String(64), unique=True)
    external_id: Mapped[str | None] = mapped_column(String(128))

    receipts: Mapped[list[PaymentReceipt]] = relationship(
        back_populates="payment", lazy="selectin", order_by="PaymentReceipt.id"
    )


class PaymentReceipt(TimestampMixin, Base):
    __tablename__ = "payment_receipts"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    payment_id: Mapped[int] = mapped_column(
        ForeignKey("payments.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[str] = mapped_column(String(16))  # photo | document
    tg_file_id: Mapped[str] = mapped_column(String(255))
    tg_file_unique_id: Mapped[str] = mapped_column(String(64), index=True)
    mime: Mapped[str] = mapped_column(String(64))
    size_bytes: Mapped[int] = mapped_column(Integer)
    storage_key: Mapped[str | None] = mapped_column(String(255))
    phash: Mapped[str | None] = mapped_column(String(32), index=True)

    payment: Mapped[Payment] = relationship(back_populates="receipts")


class AccessGrant(TimestampMixin, Base):
    __tablename__ = "access_grants"
    __table_args__ = (
        Index(
            "uq_access_grants_active",
            "user_id",
            "scope",
            unique=True,
            postgresql_where=text("revoked_at IS NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    scope: Mapped[str] = mapped_column(String(32), default="full")
    source: Mapped[GrantSource] = mapped_column(str_enum(GrantSource, "grant_source"))
    payment_id: Mapped[int | None] = mapped_column(ForeignKey("payments.id", ondelete="SET NULL"))
    granted_by_admin_id: Mapped[int | None] = mapped_column(
        ForeignKey("admin_users.id", ondelete="SET NULL")
    )
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_reason: Mapped[str | None] = mapped_column(Text)
