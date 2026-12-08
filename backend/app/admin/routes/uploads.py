"""Chunked, resumable-friendly video uploads (5 MB chunks) for exercise videos."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from fastapi import APIRouter, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.admin.session import Admin
from app.api.deps import Ctx, Session, client_ip
from app.core.security import random_token
from app.media.ffmpeg import FFmpegError, faststart, make_poster, probe
from app.models import Exercise, Video
from app.models.enums import VideoStatus
from app.repositories.admin import AuditRepository
from app.services.errors import Invalid, NotFound

router = APIRouter(prefix="/uploads")
MAX_BYTES = 1024 * 1024 * 1024  # 1 GB
CHUNK_MAX = 8 * 1024 * 1024
ALLOWED_EXT = {".mp4", ".mov", ".m4v", ".webm"}
TTL = 60 * 60 * 6


class UploadInit(BaseModel):
    filename: str = Field(max_length=200)
    size: int = Field(gt=0, le=MAX_BYTES)
    exercise_id: int


def _meta_key(upload_id: str) -> str:
    return f"fm:upload:{upload_id}"


@router.post("")
async def init_upload(body: UploadInit, admin: Admin, ctx: Ctx, session: Session) -> JSONResponse:
    ext = Path(body.filename).suffix.lower()
    if ext not in ALLOWED_EXT:
        raise Invalid("video_type")
    if await session.get(Exercise, body.exercise_id) is None:
        raise NotFound()
    upload_id = random_token(16)
    meta = {
        "size": body.size,
        "exercise_id": body.exercise_id,
        "ext": ext,
        "received": 0,
        "admin": admin.admin.id,
    }
    await ctx.redis.set(_meta_key(upload_id), json.dumps(meta), ex=TTL)
    return JSONResponse({"upload_id": upload_id, "chunk_size": 5 * 1024 * 1024})


@router.put("/{upload_id}/chunk")
async def put_chunk(
    upload_id: str,
    request: Request,
    admin: Admin,
    ctx: Ctx,
    index: int = Query(ge=0),
    offset: int = Query(ge=0),
) -> JSONResponse:
    raw = await ctx.redis.get(_meta_key(upload_id))
    if not raw:
        raise NotFound("upload_not_found")
    meta = json.loads(raw)
    if offset != meta["received"]:
        return JSONResponse(
            {"error": "offset_mismatch", "expected": meta["received"]}, status_code=409
        )
    data = await request.body()
    if not data or len(data) > CHUNK_MAX or meta["received"] + len(data) > meta["size"]:
        raise Invalid("chunk_size")
    received = await ctx.storage.append(f"uploads/{upload_id}.part", data)
    meta["received"] = received
    await ctx.redis.set(_meta_key(upload_id), json.dumps(meta), ex=TTL)
    return JSONResponse({"received": received, "index": index})


@router.post("/{upload_id}/complete")
async def complete_upload(
    upload_id: str, request: Request, admin: Admin, ctx: Ctx, session: Session
) -> JSONResponse:
    raw = await ctx.redis.get(_meta_key(upload_id))
    if not raw:
        raise NotFound("upload_not_found")
    meta = json.loads(raw)
    if meta["received"] != meta["size"]:
        raise Invalid("incomplete_upload")
    part = ctx.storage.local_path(f"uploads/{upload_id}.part")
    key = f"videos/ex{meta['exercise_id']}-{upload_id[:10]}.mp4"
    poster_key = f"posters/ex{meta['exercise_id']}-{upload_id[:10]}.webp"
    target = ctx.storage.local_path(key)
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        await faststart(part, target)
        info = await probe(target)
        await make_poster(
            target, ctx.storage.local_path(poster_key), at_seconds=min(1.0, info.duration / 3)
        )
    except FFmpegError as exc:
        await ctx.storage.delete(key)
        raise Invalid("video_unreadable") from exc
    finally:
        await ctx.storage.delete(f"uploads/{upload_id}.part")
        await ctx.redis.delete(_meta_key(upload_id))

    digest = hashlib.sha256()
    with target.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    video = Video(
        storage_key=key,
        poster_key=poster_key,
        mime="video/mp4",
        duration_seconds=info.duration,
        size_bytes=target.stat().st_size,
        width=info.width,
        height=info.height,
        status=VideoStatus.READY,
        checksum=digest.hexdigest(),
    )
    session.add(video)
    await session.flush()
    ex = await session.get(Exercise, meta["exercise_id"])
    assert ex is not None
    ex.video_id = video.id
    await AuditRepository(session).add(
        admin_id=admin.admin.id,
        action="content.video.upload",
        entity="exercise",
        entity_id=ex.id,
        data={"video_id": video.id, "size": video.size_bytes, "duration": info.duration},
        ip=client_ip(request),
    )
    await session.commit()
    return JSONResponse({"video_id": video.id, "duration": info.duration})


@router.get("/preview/{video_id}")
async def preview(video_id: int, admin: Admin, ctx: Ctx, session: Session) -> JSONResponse:
    video = await session.get(Video, video_id)
    if video is None:
        raise NotFound()
    payload = ctx.media.video_payload(video, 0)
    return JSONResponse(payload.model_dump())
