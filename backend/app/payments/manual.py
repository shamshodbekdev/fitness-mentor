from __future__ import annotations

from typing import Any

from app.models.enums import PaymentProviderName
from app.payments.base import CallbackResult, CheckoutInfo
from app.services.app_settings import AppSettings


class ManualCardProvider:
    """Customer transfers to a card, sends a receipt, an admin approves or rejects it."""

    name = PaymentProviderName.MANUAL_CARD

    def checkout(self, settings: AppSettings, user_id: int) -> CheckoutInfo:
        return CheckoutInfo(
            provider=self.name,
            amount=settings.price_uzs,
            currency="UZS",
            requires_receipt=True,
            cards=list(settings.cards),
        )

    async def handle_callback(self, payload: dict[str, Any]) -> CallbackResult:
        raise NotImplementedError("manual card payments are confirmed by an admin, not a callback")
