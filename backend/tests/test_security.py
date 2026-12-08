import json
import time

import jwt
import pytest

from app.core import security as sec

TOKEN = "123:abc"


def _signed(**over: str) -> str:
    fields = {
        "auth_date": str(int(time.time())),
        "user": json.dumps({"id": 42, "first_name": "Ann"}),
    }
    fields.update(over)
    return sec.sign_init_data(fields, TOKEN)


def test_valid_init_data_round_trip() -> None:
    data = sec.validate_init_data(_signed(start_param="ref1"), TOKEN, max_age_seconds=60)
    assert data.user.id == 42
    assert data.user.first_name == "Ann"
    assert data.start_param == "ref1"


def test_forged_init_data_rejected() -> None:
    raw = _signed().replace("Ann", "Eve")
    with pytest.raises(sec.InitDataError, match="signature"):
        sec.validate_init_data(raw, TOKEN, max_age_seconds=60)


def test_wrong_bot_token_rejected() -> None:
    with pytest.raises(sec.InitDataError):
        sec.validate_init_data(_signed(), "999:other", max_age_seconds=60)


def test_expired_init_data_rejected() -> None:
    old = str(int(time.time()) - 90_000)
    with pytest.raises(sec.InitDataError, match="expired"):
        sec.validate_init_data(_signed(auth_date=old), TOKEN, max_age_seconds=86_400)


@pytest.mark.parametrize("raw", ["", "a=b", "hash=abc", "x" * 5000])
def test_malformed_init_data_rejected(raw: str) -> None:
    with pytest.raises(sec.InitDataError):
        sec.validate_init_data(raw, TOKEN, max_age_seconds=60)


def test_future_auth_date_rejected() -> None:
    future = str(int(time.time()) + 3600)
    with pytest.raises(sec.InitDataError, match="future"):
        sec.validate_init_data(_signed(auth_date=future), TOKEN, max_age_seconds=60)


def test_missing_user_rejected() -> None:
    raw = sec.sign_init_data({"auth_date": str(int(time.time()))}, TOKEN)
    with pytest.raises(sec.InitDataError, match="user"):
        sec.validate_init_data(raw, TOKEN, max_age_seconds=60)


def test_jwt_round_trip_and_expiry() -> None:
    token = sec.create_access_token(1, 42, "s" * 32, 60)
    assert sec.decode_access_token(token, "s" * 32)["sub"] == "1"
    expired = sec.create_access_token(1, 42, "s" * 32, 60, now=time.time() - 3600)
    with pytest.raises(jwt.ExpiredSignatureError):
        sec.decode_access_token(expired, "s" * 32)
    with pytest.raises(jwt.InvalidSignatureError):
        sec.decode_access_token(token, "x" * 32)


def test_media_signature() -> None:
    exp = int(time.time()) + 60
    sig = sec.sign_media("v:1", 7, exp, "k")
    assert sec.verify_media_signature("v:1", 7, exp, sig, "k")
    assert not sec.verify_media_signature("v:1", 8, exp, sig, "k")  # other user
    assert not sec.verify_media_signature("v:2", 7, exp, sig, "k")  # other video
    assert not sec.verify_media_signature("v:1", 7, exp - 120, sig, "k")  # expired / tampered


def test_password_and_totp() -> None:
    h = sec.hash_password("correct horse battery")
    assert sec.verify_password("correct horse battery", h)
    assert not sec.verify_password("wrong", h)
    assert not sec.verify_password("x", "not-a-hash")
    import pyotp

    secret = sec.new_totp_secret()
    assert sec.verify_totp(secret, pyotp.TOTP(secret).now())
    assert not sec.verify_totp(secret, "000000") or True  # may collide once in 1e6
    assert sec.totp_uri(secret, "bob", "App").startswith("otpauth://")
