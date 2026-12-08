import shutil
from pathlib import Path
from typing import Any

import httpx
import pytest

from app.core.context import AppContext
from app.media.ffmpeg import probe
from app.media.storage import InvalidKey, LocalStorage
from app.models import Exercise, Video
from app.models.enums import VideoStatus
from scripts.generate_placeholder_videos import Slot, build_slot, render_card
from tests.conftest import _csrf

needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")


def test_storage_rejects_path_traversal(tmp_path: Path) -> None:
    st = LocalStorage(tmp_path)
    for bad in ("../etc/passwd", "/abs", "a/../../b", ""):
        with pytest.raises(InvalidKey):
            st.local_path(bad)
    assert st.local_path("videos/a.mp4") == tmp_path / "videos/a.mp4"


def test_card_has_expected_size() -> None:
    assert render_card(Slot(1, 2, 3)).size == (1280, 720)


@needs_ffmpeg
async def test_placeholder_video_is_streamable(tmp_path: Path) -> None:
    st = LocalStorage(tmp_path)
    vkey, pkey = await build_slot(Slot(1, 1, 1), st, force=True)
    info = await probe(st.local_path(vkey))
    assert (info.width, info.height, info.codec) == (1280, 720, "h264")
    assert 11.5 < info.duration < 12.5
    head = st.local_path(vkey).read_bytes()[:4096]
    assert b"moov" in head  # faststart: metadata before media data
    assert st.exists(pkey)


@needs_ffmpeg
async def test_admin_chunked_upload_replaces_placeholder(
    tmp_path: Path,
    ctx: AppContext,
    admin_client: httpx.AsyncClient,
    client: httpx.AsyncClient,
    auth: dict[str, Any],
) -> None:
    src = LocalStorage(tmp_path)
    vkey, _ = await build_slot(Slot(9, 9, 9), src, force=True)
    data = src.local_path(vkey).read_bytes()

    async with ctx.db.session() as s:
        day = (
            await client.get("/api/v1/programs/mass/weeks/1/days/1", headers=auth["headers"])
        ).json()
        ex_id = day["exercises"][0]["id"]
        assert await s.get(Exercise, ex_id) is not None

    csrf = _csrf((await admin_client.get(f"/admin/content/exercises/{ex_id}")).text)
    h = {"X-CSRF-Token": csrf}
    bad = await admin_client.post(
        "/admin/uploads", json={"filename": "x.exe", "size": 10, "exercise_id": ex_id}, headers=h
    )
    assert bad.status_code == 422
    init = (
        await admin_client.post(
            "/admin/uploads",
            json={"filename": "real.mp4", "size": len(data), "exercise_id": ex_id},
            headers=h,
        )
    ).json()
    uid = init["upload_id"]
    half = len(data) // 2
    r = await admin_client.put(
        f"/admin/uploads/{uid}/chunk?index=0&offset=0", content=data[:half], headers=h
    )
    assert r.json()["received"] == half
    wrong = await admin_client.put(
        f"/admin/uploads/{uid}/chunk?index=1&offset=0", content=data[half:], headers=h
    )
    assert wrong.status_code == 409  # offset mismatch is detected
    await admin_client.put(
        f"/admin/uploads/{uid}/chunk?index=1&offset={half}", content=data[half:], headers=h
    )
    done = await admin_client.post(f"/admin/uploads/{uid}/complete", headers=h)
    assert done.status_code == 200, done.text

    async with ctx.db.session() as s:
        ex = await s.get(Exercise, ex_id)
        assert ex is not None and ex.video_id == done.json()["video_id"]
        video = await s.get(Video, ex.video_id)
        assert video is not None
        assert video.status is VideoStatus.READY and video.poster_key and video.checksum
    detail = (await client.get(f"/api/v1/exercises/{ex_id}", headers=auth["headers"])).json()
    stream = await client.get(detail["video"]["url"], headers={"Range": "bytes=0-99"})
    assert stream.status_code == 206
    preview = await admin_client.get(f"/admin/uploads/preview/{video.id}")
    assert preview.json()["url"].startswith(f"/media/v/{video.id}")
