"""Thin async wrappers around ffprobe/ffmpeg (used for uploads and placeholder generation)."""

from __future__ import annotations

import asyncio
import json
import shutil
from dataclasses import dataclass
from pathlib import Path


class FFmpegError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class ProbeResult:
    duration: float
    width: int | None
    height: int | None
    codec: str | None


def ffmpeg_bin(name: str = "ffmpeg") -> str:
    found = shutil.which(name)
    if not found:
        raise FFmpegError(f"{name} not found in PATH")
    return found


async def _run(*args: str, limit_seconds: float = 600) -> bytes:
    proc = await asyncio.create_subprocess_exec(
        *args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    try:
        out, err = await asyncio.wait_for(proc.communicate(), timeout=limit_seconds)
    except TimeoutError as exc:
        proc.kill()
        raise FFmpegError("ffmpeg timed out") from exc
    if proc.returncode != 0:
        raise FFmpegError(err.decode(errors="replace")[-800:])
    return out


async def probe(path: Path) -> ProbeResult:
    out = await _run(
        ffmpeg_bin("ffprobe"),
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(path),
        limit_seconds=60,
    )
    data = json.loads(out or b"{}")
    video = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    if video is None:
        raise FFmpegError("no video stream")
    return ProbeResult(
        duration=float(data.get("format", {}).get("duration") or video.get("duration") or 0),
        width=int(video["width"]) if video.get("width") else None,
        height=int(video["height"]) if video.get("height") else None,
        codec=video.get("codec_name"),
    )


async def make_poster(video: Path, poster: Path, at_seconds: float = 1.0) -> None:
    poster.parent.mkdir(parents=True, exist_ok=True)
    await _run(
        ffmpeg_bin(),
        "-y",
        "-v",
        "error",
        "-ss",
        f"{at_seconds:.2f}",
        "-i",
        str(video),
        "-frames:v",
        "1",
        "-vf",
        "scale=720:-2",
        "-c:v",
        "libwebp",
        "-quality",
        "78",
        str(poster),
        limit_seconds=60,
    )


async def faststart(src: Path, dst: Path) -> None:
    """Remux (no re-encode) so the moov atom is at the front for instant streaming."""
    await _run(
        ffmpeg_bin(),
        "-y",
        "-v",
        "error",
        "-i",
        str(src),
        "-c",
        "copy",
        "-movflags",
        "+faststart",
        str(dst),
        limit_seconds=600,
    )
