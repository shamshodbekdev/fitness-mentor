from __future__ import annotations

from app.models.enums import PaymentProviderName
from app.payments.base import PaymentProvider
from app.payments.manual import ManualCardProvider

_PROVIDERS: dict[PaymentProviderName, PaymentProvider] = {
    PaymentProviderName.MANUAL_CARD: ManualCardProvider(),
}


def get_provider(name: PaymentProviderName = PaymentProviderName.MANUAL_CARD) -> PaymentProvider:
    try:
        return _PROVIDERS[name]
    except KeyError as exc:  # pragma: no cover - Phase 2 providers are registered here
        raise LookupError(f"payment provider {name} is not configured") from exc
