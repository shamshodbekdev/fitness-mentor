from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession


class Repository:
    """Base class: repositories own all SQL for one aggregate and never commit."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
