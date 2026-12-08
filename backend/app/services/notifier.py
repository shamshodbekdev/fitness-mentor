"""Outbound user/admin notifications. Implemented by the bot layer (aiogram)."""

from __future__ import annotations

from typing import Protocol

from app.models import Payment, User


class Notifier(Protocol):
    async def payment_approved(self, user: User) -> None: ...

    async def payment_rejected(self, user: User, reason: str) -> None: ...

    async def access_granted(self, user: User) -> None: ...

    async def payment_decided(self, payment: Payment, user: User, admin_name: str) -> None:
        """Update every admin chat message about this payment (keeps bot and web in sync)."""
        ...

    async def new_receipt(self, payment: Payment, user: User) -> None: ...


class NullNotifier:
    async def payment_approved(self, user: User) -> None:
        return None

    async def payment_rejected(self, user: User, reason: str) -> None:
        return None

    async def access_granted(self, user: User) -> None:
        return None

    async def payment_decided(self, payment: Payment, user: User, admin_name: str) -> None:
        return None

    async def new_receipt(self, payment: Payment, user: User) -> None:
        return None
