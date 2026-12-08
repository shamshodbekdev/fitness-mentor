"""Protected media: signed, expiring, per-user URLs with full HTTP Range support."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query, Response
from fastapi.responses import FileResponse

from app.api.deps import Ctx, Session
from app.core.config import MediaAccel
from app.models import Video
from app.services.errors import Forbidden, NotFound

router = APIRouter(prefix="/media", tags=["media"])

SignedQuery = Annotated[str, Query(min_length=8, max_length=64)]


async def _resolve(
    kind: str, video_id: int, u: int, e: int, s: str, ctx: Ctx, session: Session
) -> tuple[Video, str]:
    if not ctx.media.verify(kind, video_id, u, e, s):
        raise Forbidden("bad_signature")
    video = await session.get(Video, video_id)
    if video is None:
        raise NotFound("video_not_found")
    key = video.storage_key if kind == "v" else video.poster_key
    if not key or not ctx.storage.exists(key):
        raise NotFound("file_missing")
    return video, key


def _headers(ttl: int) -> dict[str, str]:
    return {
        "Cache-Control": f"private, max-age={ttl}",
        "Content-Disposition": "inline",
        "X-Content-Type-Options": "nosniff",
        "Cross-Origin-Resource-Policy": "same-origin",
    }


@router.get("/v/{video_id}")
async def video_stream(
    video_id: int, u: int, e: int, s: SignedQuery, ctx: Ctx, session: Session
) -> Response:
    video, key = await _resolve("v", video_id, u, e, s, ctx, session)
    headers = _headers(min(ctx.settings.media_url_ttl_seconds, 3600))
    if ctx.settings.media_accel is MediaAccel.LITESPEED:
        # OpenLiteSpeed serves the file itself (with Range) from an internal-only context.
        headers["X-LiteSpeed-Location"] = f"/_protected_media/{key}"
        return Response(status_code=200, headers=headers, media_type=video.mime)
    return FileResponse(ctx.storage.local_path(key), media_type=video.mime, headers=headers)


@router.get("/p/{video_id}")
async def poster(
    video_id: int, u: int, e: int, s: SignedQuery, ctx: Ctx, session: Session
) -> Response:
    _, key = await _resolve("p", video_id, u, e, s, ctx, session)
    return FileResponse(
        ctx.storage.local_path(key), media_type="image/webp", headers=_headers(3600)
    )
