"""Payment provider interface.

Phase 1 ships ``ManualCardProvider`` (card transfer + receipt + admin approval).
Phase 2 adds ``ClickProvider`` / ``PaymeProvider`` implementing the same protocol: they return a
redirect/invoice URL from ``checkout`` and confirm payments via ``handle_callback`` instead of
an admin decision. Everything downstream (status machine, access grants, notifications) is shared.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from app.models.enums import PaymentProviderName
from app.services.app_settings import AppSettings, PaymentCard


@dataclass(frozen=True, slots=True)
class CheckoutInfo:
    provider: PaymentProviderName
    amount: int
    currency: str
    requires_receipt: bool
    cards: list[PaymentCard] = field(default_factory=list)
    redirect_url: str | None = None


@dataclass(frozen=True, slots=True)
class CallbackResult:
    """Result of verifying a provider callback (Phase 2 online providers)."""

    external_id: str
    payment_id: int
    paid: bool
    raw: dict[str, Any] = field(default_factory=dict)


class PaymentProvider(Protocol):
    name: PaymentProviderName

    def checkout(self, settings: AppSettings, user_id: int) -> CheckoutInfo: ...

    async def handle_callback(self, payload: dict[str, Any]) -> CallbackResult: ...
