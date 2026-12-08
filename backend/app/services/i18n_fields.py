"""Helpers for the paired ``*_uz`` / ``*_ru`` content columns."""

from __future__ import annotations

from typing import Any


def loc(obj: Any, field: str, lang: str) -> str:
    value = getattr(obj, f"{field}_{lang}", None) or getattr(obj, f"{field}_uz", "")
    return str(value or "")
