"""Bot/backend translations. Every key must exist in both locales (enforced by a unit test)."""

from __future__ import annotations

from typing import Any

from app.i18n.ru import RU
from app.i18n.uz import UZ

LOCALES: dict[str, dict[str, str]] = {"uz": UZ, "ru": RU}
DEFAULT_LANG = "uz"


def t(lang: str | None, key: str, **kwargs: Any) -> str:
    table = LOCALES.get(lang or DEFAULT_LANG, UZ)
    template = table.get(key) or UZ.get(key) or key
    return template.format(**kwargs) if kwargs else template
