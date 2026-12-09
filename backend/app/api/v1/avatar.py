"""``GET /api/v1/users/{user_id}/avatar``: a user's own Telegram photo from our storage.

Access: the signed URL from ``/me`` (works in ``<img>``), or a Bearer token of that same user.
Nobody else can read it; admins use ``/admin/users/{id}/avatar`` behind the admin session.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Header, Query, Request, Response
from fastapi.responses import FileResponse

from app.api.deps import Ctx, Session, Unauthorized, get_current_user
from app.models import User
from app.services.avatar import AvatarService
from app.services.errors import Forbidden, NotFound

router = APIRouter(tags=["me"])

CACHE_HEADERS = {
    "Cache-Control": "private, max-age=86400",
    "X-Content-Type-Options": "nosniff",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Content-Disposition": "inline",
}


def avatar_response(request: Request, service: AvatarService, user: User | None) -> Response:
    """The cached JPEG, or 304 when the browser already has this exact photo.

    The proxy may force ``Cache-Control: no-cache`` site wide; with a stable ETag (Telegram's
    file_unique_id) every revalidation is then still a body-less 304.
    """
    key = service.path_for(user) if user else None
    if user is None or key is None:
        raise NotFound("no_avatar")
    etag = f'"{user.avatar_file_uid or key.rsplit("/", 1)[-1]}"'
    headers = {**CACHE_HEADERS, "ETag": etag}
    if etag in request.headers.get("if-none-match", ""):
        return Response(status_code=304, headers=headers)
    path = service.ctx.storage.local_path(key)
    return FileResponse(path, media_type="image/jpeg", headers=headers)


async def serve_avatar(request: Request, service: AvatarService, user: User) -> Response:
    """Refresh if stale, then serve the cached photo (404 when the user has no photo)."""
    if await service.ensure_fresh(user):
        await service.session.commit()
    return avatar_response(request, service, user)


@router.get("/users/{user_id}/avatar", response_class=Response)
async def user_avatar(
    user_id: int,
    request: Request,
    ctx: Ctx,
    session: Session,
    e: Annotated[int | None, Query()] = None,
    s: Annotated[str | None, Query(min_length=8, max_length=64)] = None,
    authorization: Annotated[str | None, Header()] = None,
) -> Response:
    service = AvatarService(ctx, session)
    if e is not None and s is not None:
        if not service.verify(user_id, e, s):
            raise Forbidden("bad_signature")
        user = await session.get(User, user_id)
        if user is None or user.is_banned:
            raise NotFound("no_avatar")
    elif authorization:
        user = await get_current_user(ctx, session, authorization)
        if user.id != user_id:
            raise Forbidden("not_your_avatar")
    else:
        raise Unauthorized()
    return await serve_avatar(request, service, user)
