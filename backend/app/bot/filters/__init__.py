from __future__ import annotations

from typing import Any

from aiogram.filters import BaseFilter
from aiogram.types import TelegramObject

from app.models import AdminUser
from app.models.enums import AdminRole
from app.services.admin import has_role


class IsAdmin(BaseFilter):
    """Passes when the sender is an active admin with at least ``minimum`` role."""

    def __init__(self, minimum: AdminRole = AdminRole.MODERATOR) -> None:
        self.minimum = minimum

    async def __call__(
        self, event: TelegramObject, admin: AdminUser | None = None, **_: Any
    ) -> bool:
        return admin is not None and has_role(admin, self.minimum)
