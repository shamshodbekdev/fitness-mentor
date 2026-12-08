"""Short-lived signed media URLs bound to the viewer."""

from __future__ import annotations

import time

from app.core.config import Settings
from app.core.security import sign_media, verify_media_signature
from app.models import Video
from app.schemas.api import VideoOut


class MediaService:
    def __init__(self, settings: Settings) -> None:
        self.key = settings.media_signing_key.get_secret_value()
        self.ttl = settings.media_url_ttl_seconds

    def _expires(self) -> int:
        # Round up to the next minute so repeated calls produce cache-friendly identical URLs.
        return (int(time.time()) + self.ttl) // 60 * 60 + 60

    def sign(self, kind: str, video_id: int, user_id: int, expires: int | None = None) -> str:
        exp = expires or self._expires()
        resource = f"{kind}:{video_id}"
        sig = sign_media(resource, user_id, exp, self.key)
        return f"/media/{kind}/{video_id}?u={user_id}&e={exp}&s={sig}"

    def verify(self, kind: str, video_id: int, user_id: int, expires: int, sig: str) -> bool:
        return verify_media_signature(f"{kind}:{video_id}", user_id, expires, sig, self.key)

    def poster_url(self, video: Video, user_id: int) -> str | None:
        return self.sign("p", video.id, user_id) if video.poster_key else None

    def video_payload(self, video: Video, user_id: int) -> VideoOut:
        exp = self._expires()
        return VideoOut(
            url=self.sign("v", video.id, user_id, exp),
            poster_url=self.sign("p", video.id, user_id, exp) if video.poster_key else None,
            duration=video.duration_seconds,
            expires_at=exp,
        )
