"""Security primitives: Telegram initData validation, JWT, signed URLs, passwords, TOTP, CSRF.

This module is framework-agnostic and is unit-tested in isolation.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from dataclasses import dataclass
from typing import Any
from urllib.parse import parse_qsl, urlencode

import bcrypt
import jwt
import pyotp

JWT_ALGORITHM = "HS256"


class InitDataError(ValueError):
    """Raised when Telegram initData is malformed, forged or expired."""


@dataclass(frozen=True, slots=True)
class TelegramUser:
    id: int
    first_name: str
    last_name: str | None = None
    username: str | None = None
    language_code: str | None = None
    photo_url: str | None = None


@dataclass(frozen=True, slots=True)
class InitData:
    user: TelegramUser
    auth_date: int
    start_param: str | None
    query_id: str | None
    hash: str = ""


def validate_init_data(
    raw: str, bot_token: str, *, max_age_seconds: int, now: float | None = None
) -> InitData:
    """Validate Telegram Mini App ``initData`` as described in the Bot API docs.

    The data-check-string is every received field except ``hash``, sorted by key and
    joined with ``\\n``. The key is ``HMAC_SHA256("WebAppData", bot_token)``.
    """
    if not raw or len(raw) > 4096:
        raise InitDataError("empty or oversized initData")
    pairs = dict(parse_qsl(raw, keep_blank_values=True, strict_parsing=False))
    received_hash = pairs.pop("hash", None)
    if not received_hash:
        raise InitDataError("hash is missing")

    check_string = "\n".join(f"{k}={pairs[k]}" for k in sorted(pairs))
    secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    expected = hmac.new(secret_key, check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, received_hash):
        raise InitDataError("signature mismatch")

    try:
        auth_date = int(pairs["auth_date"])
    except (KeyError, ValueError) as exc:
        raise InitDataError("auth_date is missing") from exc
    current = time.time() if now is None else now
    if current - auth_date > max_age_seconds:
        raise InitDataError("initData expired")
    if auth_date - current > 300:
        raise InitDataError("auth_date is in the future")

    try:
        u = json.loads(pairs["user"])
        user = TelegramUser(
            id=int(u["id"]),
            first_name=str(u.get("first_name") or ""),
            last_name=u.get("last_name"),
            username=u.get("username"),
            language_code=u.get("language_code"),
            photo_url=u.get("photo_url"),
        )
    except (KeyError, ValueError, TypeError) as exc:
        raise InitDataError("user is missing or invalid") from exc

    return InitData(
        user=user,
        auth_date=auth_date,
        start_param=pairs.get("start_param") or None,
        query_id=pairs.get("query_id") or None,
        hash=received_hash,
    )


def sign_init_data(fields: dict[str, str], bot_token: str) -> str:
    """Build a valid initData string (used by tests and local development tooling)."""
    check_string = "\n".join(f"{k}={fields[k]}" for k in sorted(fields))
    secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    digest = hmac.new(secret_key, check_string.encode(), hashlib.sha256).hexdigest()
    return urlencode({**fields, "hash": digest})


# --- JWT -----------------------------------------------------------------------------------


def create_access_token(
    user_id: int, tg_id: int, secret: str, ttl_seconds: int, now: float | None = None
) -> str:
    issued = int(time.time() if now is None else now)
    payload = {"sub": str(user_id), "tg": tg_id, "iat": issued, "exp": issued + ttl_seconds}
    return jwt.encode(payload, secret, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str, secret: str) -> dict[str, Any]:
    """Decode and verify a JWT. Raises ``jwt.PyJWTError`` on any problem."""
    data: dict[str, Any] = jwt.decode(
        token, secret, algorithms=[JWT_ALGORITHM], options={"require": ["exp", "sub"]}
    )
    return data


# --- Signed media URLs -------------------------------------------------------------------


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def sign_media(resource: str, user_id: int, expires: int, key: str) -> str:
    msg = f"{resource}|{user_id}|{expires}".encode()
    return _b64(hmac.new(key.encode(), msg, hashlib.sha256).digest()[:24])


def verify_media_signature(
    resource: str,
    user_id: int,
    expires: int,
    signature: str,
    key: str,
    *,
    now: float | None = None,
) -> bool:
    if expires < int(time.time() if now is None else now):
        return False
    return hmac.compare_digest(sign_media(resource, user_id, expires, key), signature)


# --- Passwords, TOTP, tokens -------------------------------------------------------------


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12)).decode()


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except ValueError:
        return False


def new_totp_secret() -> str:
    return str(pyotp.random_base32())


def verify_totp(secret: str, code: str) -> bool:
    return bool(pyotp.TOTP(secret).verify(code.strip().replace(" ", ""), valid_window=1))


def totp_uri(secret: str, username: str, issuer: str) -> str:
    return str(pyotp.TOTP(secret).provisioning_uri(name=username, issuer_name=issuer))


def random_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)


def hmac_token(value: str, key: str) -> str:
    return _b64(hmac.new(key.encode(), value.encode(), hashlib.sha256).digest())
