from typing import Any

import httpx

from app.core.context import AppContext
from app.models import Exercise, Video
from app.models.enums import VideoStatus
from tests.conftest import media_root


async def test_signed_range_streaming(
    ctx: AppContext, client: httpx.AsyncClient, auth: dict[str, Any]
) -> None:
    data = bytes(range(256)) * 40  # 10 240 bytes
    key, poster = "videos/test-free.mp4", "posters/test-free.webp"
    (media_root() / "videos").mkdir(parents=True, exist_ok=True)
    (media_root() / "posters").mkdir(parents=True, exist_ok=True)
    (media_root() / key).write_bytes(data)
    (media_root() / poster).write_bytes(b"RIFF....WEBP")

    h = auth["headers"]
    day = (await client.get("/api/v1/programs/mass/weeks/1/days/1", headers=h)).json()
    free_id, locked_id = day["exercises"][0]["id"], day["exercises"][1]["id"]
    async with ctx.db.session() as s:
        v = Video(
            storage_key=key,
            poster_key=poster,
            duration_seconds=12.0,
            size_bytes=len(data),
            status=VideoStatus.READY,
        )
        s.add(v)
        await s.flush()
        for ex_id in (free_id, locked_id):
            ex = await s.get(Exercise, ex_id)
            assert ex is not None
            ex.video_id = v.id
        await s.commit()

    detail = (await client.get(f"/api/v1/exercises/{free_id}", headers=h)).json()
    url = detail["video"]["url"]
    assert url.startswith(f"/media/v/{v.id}?u={auth['user_id']}&e=")
    assert detail["poster_url"] and detail["duration"] == 12.0

    full = await client.get(url)
    assert full.status_code == 200 and full.content == data
    assert full.headers["accept-ranges"] == "bytes"
    assert "private" in full.headers["cache-control"]

    part = await client.get(url, headers={"Range": "bytes=100-199"})
    assert part.status_code == 206
    assert part.content == data[100:200]
    assert part.headers["content-range"] == f"bytes 100-199/{len(data)}"
    tail = await client.get(url, headers={"Range": "bytes=-10"})
    assert tail.status_code == 206 and tail.content == data[-10:]
    bad = await client.get(url, headers={"Range": "bytes=99999-"})
    assert bad.status_code == 416

    assert (await client.get(url.replace("&s=", "&s=x"))).status_code == 403
    assert (await client.get(url.replace(f"u={auth['user_id']}", "u=1"))).status_code == 403
    assert (await client.get(detail["poster_url"])).status_code == 200
    # the locked exercise shares the file but the API never hands out a URL for it
    assert (await client.get(f"/api/v1/exercises/{locked_id}", headers=h)).status_code == 403
