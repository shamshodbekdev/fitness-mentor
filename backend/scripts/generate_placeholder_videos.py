"""Generate branded placeholder workout videos (12 s, 1280×720, H.264, faststart) + WebP posters.

Each video shows "Week X · Day Y · Exercise Z". Identical slots across programs share one file.
Real uploads (status=ready) are never replaced; placeholders are linked only where no real video
exists, so Phase 2 needs no code changes: upload in the admin panel and the placeholder is gone.

Usage:
    python -m scripts.generate_placeholder_videos            # generate missing + link
    python -m scripts.generate_placeholder_videos --force    # regenerate placeholder files
"""

from __future__ import annotations

import argparse
import asyncio
import os
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from sqlalchemy import select

from app.core.config import get_settings
from app.core.db import Database
from app.media.ffmpeg import ffmpeg_bin, probe
from app.media.storage import LocalStorage
from app.models import Day, Exercise, Program, Video, Week
from app.models.enums import VideoStatus

W, H = 1280, 720
DURATION = 12
FPS = 24
BG = (11, 13, 16)
ACCENT = (198, 255, 61)
INK = (244, 246, 248)
MUTED = (154, 163, 174)

FONT_CANDIDATES = [
    os.environ.get("PLACEHOLDER_FONT", ""),
    "/usr/share/fonts/open-sans/OpenSans-ExtraBold.ttf",
    "/usr/share/fonts/open-sans/OpenSans-Bold.ttf",
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


@dataclass(frozen=True, slots=True)
class Slot:
    week: int
    day: int
    exercise: int

    @property
    def stem(self) -> str:
        return f"placeholder/w{self.week}-d{self.day}-e{self.exercise}"


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in FONT_CANDIDATES:
        if path and Path(path).is_file():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size)


def render_card(slot: Slot) -> Image.Image:
    """Brand title card: dark canvas, lime glow, big slot label."""
    img = Image.new("RGB", (W, H), BG)
    glow = Image.new("RGB", (W, H), BG)
    ImageDraw.Draw(glow).ellipse((W - 520, -340, W + 260, 420), fill=(70, 96, 18))
    img = Image.blend(img, glow.filter(ImageFilter.GaussianBlur(140)), 0.9)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((80, 80, 132, 132), radius=14, fill=ACCENT)
    d.text((106, 106), "F", font=_font(34), fill=BG, anchor="mm")
    d.text((152, 106), "FITNESS MENTOR", font=_font(26), fill=INK, anchor="lm")
    d.text((80, 300), f"Week {slot.week} · Day {slot.day}", font=_font(56), fill=MUTED, anchor="ls")
    d.text((76, 440), f"Exercise {slot.exercise}", font=_font(132), fill=INK, anchor="ls")
    d.text(
        (80, 520),
        "Demo video · the trainer will upload the real one",
        font=_font(28),
        fill=MUTED,
        anchor="ls",
    )
    d.rectangle((0, H - 10, W, H), fill=(28, 32, 39))
    return img


async def render_video(card_png: Path, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp.mp4")
    bar = f"color=c=0xC6FF3D:s={W}x10:r={FPS}:d={DURATION}"
    graph = (
        f"[0][1]overlay=x='-{W}+{W}*t/{DURATION}':y={H - 10},"
        f"fade=t=in:st=0:d=0.6,fade=t=out:st={DURATION - 0.6}:d=0.6,format=yuv420p"
    )
    args = [
        "nice", "-n", "19", ffmpeg_bin(), "-y", "-v", "error",
        "-loop", "1", "-framerate", str(FPS), "-t", str(DURATION), "-i", str(card_png),
        "-f", "lavfi", "-i", bar,
        "-filter_complex", graph,
        "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", "-crf", "24",
        "-profile:v", "high", "-level", "4.0", "-threads", "2",
        "-movflags", "+faststart", "-an", "-r", str(FPS), str(tmp),
    ]  # fmt: skip
    proc = await asyncio.create_subprocess_exec(*args, stderr=asyncio.subprocess.PIPE)
    _, err = await proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(err.decode(errors="replace")[-600:])
    tmp.replace(out)


async def build_slot(slot: Slot, storage: LocalStorage, *, force: bool) -> tuple[str, str]:
    video_key, poster_key = f"videos/{slot.stem}.mp4", f"posters/{slot.stem}.webp"
    video_path, poster_path = storage.local_path(video_key), storage.local_path(poster_key)
    if force or not video_path.is_file() or not poster_path.is_file():
        card = render_card(slot)
        poster_path.parent.mkdir(parents=True, exist_ok=True)
        card.resize((720, 405), Image.Resampling.LANCZOS).save(poster_path, "WEBP", quality=80)
        with tempfile.TemporaryDirectory() as tmp:
            png = Path(tmp) / "card.png"
            card.save(png, "PNG")
            await render_video(png, video_path)
    return video_key, poster_key


async def run(force: bool, parallel: int) -> None:
    if shutil.which("ffmpeg") is None:
        raise SystemExit("ffmpeg not found in PATH")
    settings = get_settings()
    storage = LocalStorage(settings.media_root)
    db = Database(settings)
    try:
        async with db.session() as s:
            rows = (
                await s.execute(
                    select(Exercise, Day.number, Week.number)
                    .join(Day, Day.id == Exercise.day_id)
                    .join(Week, Week.id == Day.week_id)
                    .join(Program, Program.id == Week.program_id)
                    .order_by(Program.id, Week.number, Day.number, Exercise.order)
                )
            ).all()
            slots = {Slot(w, d, ex.order): None for ex, d, w in rows}
            print(f"{len(rows)} exercises → {len(slots)} unique placeholder videos")

            sem = asyncio.Semaphore(parallel)
            done = 0

            async def one(slot: Slot) -> tuple[Slot, tuple[str, str]]:
                nonlocal done
                async with sem:
                    keys = await build_slot(slot, storage, force=force)
                done += 1
                if done % 10 == 0 or done == len(slots):
                    print(f"  {done}/{len(slots)}")
                return slot, keys

            built = dict(await asyncio.gather(*(one(sl) for sl in slots)))

            videos: dict[str, Video] = {
                v.storage_key: v
                for v in await s.scalars(
                    select(Video).where(Video.storage_key.like("videos/placeholder/%"))
                )
            }
            for vkey, pkey in built.values():
                path = storage.local_path(vkey)
                info = await probe(path)
                v = videos.get(vkey) or Video(storage_key=vkey)
                v.poster_key, v.mime, v.status = pkey, "video/mp4", VideoStatus.PLACEHOLDER
                v.duration_seconds, v.size_bytes = info.duration, path.stat().st_size
                v.width, v.height = info.width, info.height
                if v.id is None:
                    s.add(v)
                videos[vkey] = v
            await s.flush()

            linked = 0
            for ex, d, w in rows:
                current = await s.get(Video, ex.video_id) if ex.video_id else None
                if current is not None and current.status is VideoStatus.READY:
                    continue  # never replace a real upload
                target = videos[f"videos/{Slot(w, d, ex.order).stem}.mp4"]
                if ex.video_id != target.id:
                    ex.video_id = target.id
                    linked += 1
            await s.commit()
            print(f"linked {linked} exercises to placeholder videos")
    finally:
        await db.dispose()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--force", action="store_true", help="regenerate placeholder files")
    p.add_argument("--parallel", type=int, default=2, help="concurrent ffmpeg processes")
    a = p.parse_args()
    asyncio.run(run(a.force, max(1, min(a.parallel, 4))))


if __name__ == "__main__":
    main()
