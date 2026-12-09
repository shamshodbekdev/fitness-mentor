"""Unicode-safe handling of Telegram display names.

Telegram names are arbitrary Unicode: styled math letters (𝙎𝙝𝙖𝙢), emoji with skin tones and
ZWJ joins, flags, invisible filler characters. Everything that shortens a name or takes its
initials goes through here, so we never cut inside a character or a grapheme cluster.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Iterator

ZWJ = "\u200d"
# Characters that render as nothing but are not classed as whitespace (Hangul fillers, braille
# blank, Mongolian vowel separator). They are a popular way to make a name look empty.
_INVISIBLE = frozenset("\u115f\u1160\u3164\uffa0\u2800\u180e")
_KEEP_FORMAT = frozenset({ZWJ}) | {chr(c) for c in range(0xE0020, 0xE0080)}  # emoji tag seqs


def _is_extend(ch: str) -> bool:
    cp = ord(ch)
    return (
        unicodedata.category(ch) in ("Mn", "Me", "Mc")
        or ch == ZWJ
        or 0xFE00 <= cp <= 0xFE0F  # variation selectors
        or 0x1F3FB <= cp <= 0x1F3FF  # skin tone modifiers
        or 0xE0020 <= cp <= 0xE007F  # tag characters (subdivision flags)
        or 0xE0100 <= cp <= 0xE01EF
    )


def _is_regional(ch: str) -> bool:
    return 0x1F1E6 <= ord(ch) <= 0x1F1FF


def graphemes(text: str) -> Iterator[str]:
    """Split into user-perceived characters (a practical subset of UAX #29)."""
    cluster = ""
    regional = 0
    for ch in text:
        joins = bool(cluster) and (
            _is_extend(ch)
            or cluster.endswith(ZWJ)
            or (_is_regional(ch) and regional % 2 == 1)
            or (cluster.endswith("\r") and ch == "\n")
        )
        if joins:
            cluster += ch
            regional += _is_regional(ch)
            continue
        if cluster:
            yield cluster
        cluster, regional = ch, int(_is_regional(ch))
    if cluster:
        yield cluster


def _dropped(ch: str, cat: str) -> bool:
    if ch == "\ufffd" or cat in ("Cc", "Cs", "Co", "Cn"):
        return True
    return cat == "Cf" and ch not in _KEEP_FORMAT


def normalize_name(name: str | None) -> str:
    """NFKC (so 𝙎 becomes S), drop control/invisible characters, collapse whitespace."""
    if not name:
        return ""
    text = unicodedata.normalize("NFKC", name)
    out: list[str] = []
    for ch in text:
        cat = unicodedata.category(ch)
        if ch.isspace() or cat in ("Zs", "Zl", "Zp") or ch in _INVISIBLE:
            out.append(" ")
        elif not _dropped(ch, cat):
            out.append(ch)
    return " ".join("".join(out).split())


def _first_letter(word: str) -> str:
    for g in graphemes(word):
        if unicodedata.category(g[0]).startswith("L"):
            return g
    return ""


def initials(name: str | None, limit: int = 2) -> str:
    """Up to ``limit`` initials from the first and last word, letters only, uppercased.

    Emoji, digits and symbols are skipped. Returns "" when nothing usable is left, in which
    case callers show a neutral user icon (never "?" or a replacement character).
    """
    letters = [c for c in (_first_letter(w) for w in normalize_name(name).split()) if c]
    if not letters:
        return ""
    picked = letters[:1] if limit < 2 or len(letters) == 1 else [letters[0], letters[-1]]
    return "".join(picked).upper()


def short(text: str | None, limit: int, ellipsis: str = "…") -> str:
    """Shorten to at most ``limit`` grapheme clusters, never splitting one."""
    value = text or ""
    parts = list(graphemes(value))
    if len(parts) <= limit:
        return value
    keep = max(limit - len(ellipsis), 0)
    return "".join(parts[:keep]).rstrip() + ellipsis


def clip(text: str | None, max_chars: int) -> str:
    """Fit into a ``max_chars`` code-point column without cutting a grapheme cluster."""
    out = ""
    for g in graphemes(text or ""):
        if len(out) + len(g) > max_chars:
            break
        out += g
    return out


def display_name(first_name: str | None, username: str | None, tg_id: int) -> str:
    """Normalized name, or @username / Telegram ID when the name is empty or invisible."""
    return normalize_name(first_name) or (f"@{username}" if username else str(tg_id))


def greeting_name(first_name: str | None) -> str:
    """The name for "Hello, {name}": only if it still contains a letter after normalizing."""
    name = normalize_name(first_name)
    return short(name, 32) if any(ch.isalpha() for ch in name) else ""
