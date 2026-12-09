"""Profile photos (Telegram → our storage → our endpoint) and Unicode-safe names."""

from __future__ import annotations

import io
from datetime import UTC, datetime, timedelta
from itertools import count
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from aiogram.types import PhotoSize, UserProfilePhotos

from app.core.context import AppContext
from app.core.names import clip, display_name, greeting_name, initials, normalize_name, short
from app.models import User
from app.services.avatar import pick_size
from tests.conftest import init_data_for

_ids = count(73_000_001)
JPEG_A = b"\xff\xd8\xff\xe0" + b"A" * 64
JPEG_B = b"\xff\xd8\xff\xe0" + b"B" * 64


# --- names ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("𝙎𝙝𝙖𝙢𝙨𝙝𝙤𝙙", "S"),  # styled math letters, outside the BMP
        ("𝓐𝓵𝓲 𝓥𝓪𝓵𝓲𝔂𝓮𝓿", "AV"),
        ("Ｊｏｈｎ", "J"),  # full-width
        ("ali valiyev", "AV"),
        ("🔥 Олег", "О"),  # emoji skipped, Cyrillic kept
        ("👨\u200d👩\u200d👧 🇺🇿 bek", "B"),  # ZWJ family and flag skipped
        ("123 💪", ""),  # digits and emoji only: no initials -> icon
        ("🔥🔥🔥", ""),  # emoji-only
        ("", ""),
        (None, ""),
        ("\u3164\u2800", ""),  # invisible Hangul filler / braille blank
        ("\ufffd", ""),
    ],
)
def test_initials_are_unicode_safe(name: str | None, expected: str) -> None:
    out = initials(name)
    assert out == expected
    assert "\ufffd" not in out and "?" not in out


def test_name_normalization_and_shortening() -> None:
    assert normalize_name("  𝙎𝙝𝙖𝙢\u200b  \u3164 Bek\n") == "Sham Bek"
    family = "👨\u200d👩\u200d👧"
    assert short(family * 3, 2) == family + "…"  # never cuts inside a ZWJ sequence
    assert short("Ali", 10) == "Ali"
    assert clip("ab" + family, 4) == "ab"  # column limit without splitting the cluster
    assert display_name("\u3164", "bek", 7) == "@bek"
    assert display_name("", None, 7) == "7"
    assert display_name("🔥🔥", None, 7) == "🔥🔥"
    assert greeting_name("🔥🔥") == ""  # Home/bot greeting falls back to a neutral form
    assert greeting_name("𝙎𝙝𝙖𝙢") == "Sham"


# --- fake Telegram -------------------------------------------------------------------------


class FakeBot:
    """Just enough of aiogram.Bot for the avatar flow; records calls."""

    def __init__(self, photo: bytes | None = JPEG_A, uid: str = "uidA") -> None:
        self.photo, self.uid = photo, uid
        self.calls: list[str] = []
        self.fail = False

    async def get_user_profile_photos(self, user_id: int, limit: int = 1) -> UserProfilePhotos:
        self.calls.append("photos")
        if self.fail:
            raise RuntimeError("telegram down")
        if self.photo is None:
            return UserProfilePhotos(total_count=0, photos=[])
        sizes = [
            PhotoSize(file_id=f"{self.uid}-{w}", file_unique_id=f"{self.uid}{w}", width=w, height=w)
            for w in (640, 160, 320)
        ]
        return UserProfilePhotos(total_count=1, photos=[sizes])

    async def download(self, file_id: str, destination: io.BytesIO) -> io.BytesIO:
        self.calls.append(f"download:{file_id}")
        assert self.photo is not None
        destination.write(self.photo)
        return destination


@pytest.fixture
def bot(ctx: AppContext, monkeypatch: pytest.MonkeyPatch) -> FakeBot:
    fake = FakeBot()
    monkeypatch.setattr(ctx, "bot", fake)
    return fake


async def _login(client: httpx.AsyncClient, ctx: AppContext) -> dict[str, Any]:
    r = await client.post(
        "/api/v1/auth/telegram", json={"init_data": init_data_for(ctx.settings, next(_ids))}
    )
    assert r.status_code == 200, r.text
    body = r.json()
    return {"headers": {"Authorization": f"Bearer {body['token']}"}, "me": body["me"]}


def test_pick_size_prefers_smallest_at_least_160() -> None:
    sizes = [
        PhotoSize(file_id=str(w), file_unique_id=str(w), width=w, height=w) for w in (640, 160, 320)
    ]
    assert pick_size(sizes).width == 160  # type: ignore[union-attr]
    small = [PhotoSize(file_id="a", file_unique_id="a", width=100, height=100)]
    assert pick_size(small).width == 100  # type: ignore[union-attr]  # best we have
    assert pick_size([]) is None


# --- endpoint ------------------------------------------------------------------------------


async def test_avatar_is_fetched_stored_and_served(
    client: httpx.AsyncClient, ctx: AppContext, bot: FakeBot
) -> None:
    user = await _login(client, ctx)
    url = user["me"]["avatar_url"]
    assert url.startswith(f"/api/v1/users/{user['me']['id']}/avatar?")
    assert "api.telegram.org" not in url and ctx.settings.bot_token.get_secret_value() not in url

    r = await client.get(url)  # an <img> request: no Authorization header
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/jpeg"
    assert "max-age=86400" in r.headers["cache-control"]
    assert r.content == JPEG_A
    assert bot.calls == ["photos", "download:uidA-160"]
    # Revalidation (the proxy may force no-cache) is a body-less 304.
    again = await client.get(url, headers={"if-none-match": r.headers["etag"]})
    assert again.status_code == 304 and again.content == b""

    # Within 24 h the cached file is served without asking Telegram again.
    me = (await client.get("/api/v1/me", headers=user["headers"])).json()
    assert parse_qs(urlsplit(me["avatar_url"]).query)["v"] == ["uidA160"]
    assert (await client.get(me["avatar_url"])).content == JPEG_A
    assert (await client.get(url, headers=user["headers"])).status_code == 200
    assert bot.calls == ["photos", "download:uidA-160"]


async def test_avatar_refreshes_after_24h_and_follows_photo_changes(
    client: httpx.AsyncClient, ctx: AppContext, bot: FakeBot
) -> None:
    user = await _login(client, ctx)
    assert (await client.get(user["me"]["avatar_url"])).content == JPEG_A
    fresh = (await client.get("/api/v1/me", headers=user["headers"])).json()["avatar_url"]
    uid = user["me"]["id"]
    async with ctx.db.session() as s:
        row = await s.get(User, uid)
        assert row is not None and row.avatar_key
        old_key = row.avatar_key
        row.avatar_checked_at = datetime.now(UTC) - timedelta(hours=25)
        await s.commit()

    bot.photo, bot.uid = JPEG_B, "uidB"
    me = (await client.get("/api/v1/me", headers=user["headers"])).json()
    assert me["avatar_url"] != fresh  # stale -> new URL, so a browser cache cannot hide it
    assert (await client.get(me["avatar_url"])).content == JPEG_B
    assert not ctx.storage.exists(old_key)  # the previous photo is removed

    # Photo removed (or hidden) in Telegram: forced refresh on /start drops it.
    from app.bot.handlers.user import refresh_avatar_on_start

    bot.photo = None
    async with ctx.db.session() as s:
        row = await s.get(User, uid)
        assert row is not None
        await refresh_avatar_on_start(ctx, s, row)
        await refresh_avatar_on_start(ctx, s, row)  # throttled: once a minute
    assert bot.calls.count("photos") == 3
    me = (await client.get("/api/v1/me", headers=user["headers"])).json()
    assert me["avatar_url"] is None  # known to have no photo: initials, no 404 round trip


async def test_user_without_photo_gets_initials(
    client: httpx.AsyncClient, ctx: AppContext, bot: FakeBot
) -> None:
    bot.photo = None
    user = await _login(client, ctx)
    assert (await client.get(user["me"]["avatar_url"])).status_code == 404
    me = (await client.get("/api/v1/me", headers=user["headers"])).json()
    assert me["avatar_url"] is None


async def test_telegram_failure_is_not_fatal(
    client: httpx.AsyncClient, ctx: AppContext, bot: FakeBot
) -> None:
    bot.fail = True
    user = await _login(client, ctx)
    assert (await client.get(user["me"]["avatar_url"])).status_code == 404
    assert (await client.get(user["me"]["avatar_url"])).status_code == 404
    assert bot.calls == ["photos"]  # no retry storm: next attempt after the normal interval


async def test_avatar_access_control(
    client: httpx.AsyncClient, ctx: AppContext, bot: FakeBot, admin_client: httpx.AsyncClient
) -> None:
    alice, bob = await _login(client, ctx), await _login(client, ctx)
    a_id, b_id = alice["me"]["id"], bob["me"]["id"]
    assert (await client.get(alice["me"]["avatar_url"])).status_code == 200

    # Bob cannot read Alice's photo: not with his token, not with his own signature.
    path = f"/api/v1/users/{a_id}/avatar"
    assert (await client.get(path, headers=bob["headers"])).status_code == 403
    b_query = urlsplit(bob["me"]["avatar_url"]).query
    assert (await client.get(f"{path}?{b_query}")).status_code == 403
    assert (await client.get(path)).status_code == 401
    tampered = alice["me"]["avatar_url"].replace("&s=", "&s=x")
    assert (await client.get(tampered)).status_code == 403
    assert (await client.get(path, headers=alice["headers"])).status_code == 200

    # Staff can read anyone's cached photo through the admin panel, nobody else can.
    r = await admin_client.get(f"/admin/users/{a_id}/avatar")
    assert r.status_code == 200 and r.content == JPEG_A
    assert (await admin_client.get(f"/admin/users/{b_id}/avatar")).status_code == 404
    anon = await client.get(f"/admin/users/{a_id}/avatar")
    assert anon.status_code == 303 and anon.headers["location"].startswith("/admin/")


async def test_admin_lists_use_normalized_names(
    admin_client: httpx.AsyncClient, ctx: AppContext
) -> None:
    async with ctx.db.session() as s:
        styled = User(tg_id=next(_ids), first_name="𝙎𝙝𝙖𝙢𝙨𝙝𝙤𝙙 " + "🔥" * 60)
        emoji = User(tg_id=next(_ids), first_name="🔥🔥")
        blank = User(tg_id=next(_ids), first_name="\u3164", username="ghost")
        s.add_all([styled, emoji, blank])
        await s.commit()
    page = (await admin_client.get(f"/admin/users?q={styled.tg_id}")).text
    assert "Shamshod" in page and "\ufffd" not in page and ">S<" in page.replace("\n", "")
    assert f">Shamshod {'🔥' * 30}…</span>" in page  # shortened by grapheme; full name in title
    page = (await admin_client.get(f"/admin/users/{emoji.id}")).text
    assert '<span class="avatar size-14 text-lg" aria-hidden="true"><svg' in page  # icon, no "?"
    page = (await admin_client.get(f"/admin/users/{blank.id}")).text
    assert "@ghost" in page
