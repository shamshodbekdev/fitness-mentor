from __future__ import annotations

from typing import Annotated, Any
from urllib.parse import quote

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.admin.i18n import gettext
from app.admin.session import Admin
from app.admin.templating import templates
from app.api.deps import Session, client_ip
from app.models import Day, Exercise, Goal, Program, Week
from app.repositories.admin import AuditRepository
from app.repositories.content import ContentRepository
from app.services.errors import NotFound

router = APIRouter(prefix="/content")

Text = Annotated[str, Form(max_length=4000)]
Short = Annotated[str, Form(max_length=160)]


async def _audit(
    session: Session,
    admin: Admin,
    request: Request,
    action: str,
    entity: str,
    eid: int,
    data: dict[str, Any] | None = None,
) -> None:
    await AuditRepository(session).add(
        admin_id=admin.admin.id,
        action=action,
        entity=entity,
        entity_id=eid,
        data=data,
        ip=client_ip(request),
    )


def _saved(request: Request, admin: Admin, url: str) -> Response:
    resp = RedirectResponse(url, status_code=303)
    resp.headers["X-Toast"] = quote(gettext(admin.lang, "common.saved"))
    return resp


@router.get("", response_class=HTMLResponse)
async def goals(request: Request, admin: Admin, session: Session) -> HTMLResponse:
    items = await ContentRepository(session).goals(active_only=False)
    return templates.TemplateResponse(request, "content/goals.html", {"goals": items})


@router.post("/goals/{goal_id}")
async def update_goal(
    goal_id: int,
    request: Request,
    admin: Admin,
    session: Session,
    title_uz: Short,
    title_ru: Short,
    subtitle_uz: Short = "",
    subtitle_ru: Short = "",
    is_active: Annotated[bool, Form()] = False,
) -> Response:
    goal = await session.get(Goal, goal_id)
    if goal is None:
        raise NotFound()
    goal.title_uz, goal.title_ru, goal.subtitle_uz, goal.subtitle_ru = (
        title_uz,
        title_ru,
        subtitle_uz,
        subtitle_ru,
    )
    goal.is_active = is_active
    await _audit(session, admin, request, "content.goal.update", "goal", goal.id)
    await session.commit()
    return _saved(request, admin, "/admin/content")


@router.get("/goals/{slug}", response_class=HTMLResponse)
async def program(slug: str, request: Request, admin: Admin, session: Session) -> HTMLResponse:
    repo = ContentRepository(session)
    goal = await repo.goal_by_slug(slug)
    if goal is None:
        raise NotFound()
    prog = await repo.program_tree(goal.id)
    return templates.TemplateResponse(
        request, "content/program.html", {"goal": goal, "program": prog}
    )


@router.post("/programs/{program_id}")
async def update_program(
    program_id: int,
    request: Request,
    admin: Admin,
    session: Session,
    title_uz: Short,
    title_ru: Short,
    description_uz: Text = "",
    description_ru: Text = "",
) -> Response:
    prog = await session.get(Program, program_id)
    if prog is None:
        raise NotFound()
    prog.title_uz, prog.title_ru, prog.description_uz, prog.description_ru = (
        title_uz,
        title_ru,
        description_uz,
        description_ru,
    )
    goal = await session.get(Goal, prog.goal_id)
    await _audit(session, admin, request, "content.program.update", "program", prog.id)
    await session.commit()
    return _saved(request, admin, f"/admin/content/goals/{goal.slug if goal else ''}")


@router.post("/weeks/{week_id}")
async def update_week(
    week_id: int, request: Request, admin: Admin, session: Session, title_uz: Short, title_ru: Short
) -> Response:
    week = await session.get(Week, week_id)
    if week is None:
        raise NotFound()
    week.title_uz, week.title_ru = title_uz, title_ru
    await _audit(session, admin, request, "content.week.update", "week", week.id)
    await session.commit()
    return Response(
        status_code=204, headers={"X-Toast": quote(gettext(admin.lang, "common.saved"))}
    )


@router.get("/days/{day_id}", response_class=HTMLResponse)
async def day(day_id: int, request: Request, admin: Admin, session: Session) -> HTMLResponse:
    d = await session.scalar(
        select(Day)
        .where(Day.id == day_id)
        .options(
            selectinload(Day.exercises),
            selectinload(Day.week).selectinload(Week.program).selectinload(Program.goal),
        )
    )
    if d is None:
        raise NotFound()
    return templates.TemplateResponse(request, "content/day.html", {"day": d})


@router.post("/days/{day_id}")
async def update_day(
    day_id: int, request: Request, admin: Admin, session: Session, title_uz: Short, title_ru: Short
) -> Response:
    d = await session.get(Day, day_id)
    if d is None:
        raise NotFound()
    d.title_uz, d.title_ru = title_uz, title_ru
    await _audit(session, admin, request, "content.day.update", "day", d.id)
    await session.commit()
    return _saved(request, admin, f"/admin/content/days/{day_id}")


class ReorderIn(BaseModel):
    ids: list[int]


@router.post("/days/{day_id}/reorder")
async def reorder(
    day_id: int, body: ReorderIn, request: Request, admin: Admin, session: Session
) -> JSONResponse:
    exercises = {e.id: e for e in await ContentRepository(session).exercises_for_day(day_id)}
    if set(body.ids) != set(exercises):
        return JSONResponse({"error": "mismatch"}, status_code=422)
    for order, eid in enumerate(body.ids, start=1):
        exercises[eid].order = order
    await _audit(
        session, admin, request, "content.exercise.reorder", "day", day_id, {"ids": body.ids}
    )
    await session.commit()
    return JSONResponse({"ok": True})


@router.post("/days/{day_id}/exercises")
async def add_exercise(
    day_id: int, request: Request, admin: Admin, session: Session, title_uz: Short, title_ru: Short
) -> Response:
    existing = await ContentRepository(session).exercises_for_day(day_id)
    ex = Exercise(day_id=day_id, order=len(existing) + 1, title_uz=title_uz, title_ru=title_ru)
    session.add(ex)
    await session.flush()
    await _audit(session, admin, request, "content.exercise.create", "exercise", ex.id)
    await session.commit()
    return _saved(request, admin, f"/admin/content/exercises/{ex.id}")


@router.get("/exercises/{exercise_id}", response_class=HTMLResponse)
async def exercise(
    exercise_id: int, request: Request, admin: Admin, session: Session
) -> HTMLResponse:
    ex = await ContentRepository(session).exercise(exercise_id)
    if ex is None:
        raise NotFound()
    return templates.TemplateResponse(request, "content/exercise.html", {"ex": ex})


@router.post("/exercises/{exercise_id}")
async def update_exercise(
    exercise_id: int,
    request: Request,
    admin: Admin,
    session: Session,
    title_uz: Short,
    title_ru: Short,
    sets: Annotated[int, Form(ge=1, le=20)],
    reps: Annotated[str, Form(max_length=32)],
    rest_seconds: Annotated[int, Form(ge=0, le=900)],
    description_uz: Text = "",
    description_ru: Text = "",
    is_free: Annotated[bool, Form()] = False,
) -> Response:
    ex = await session.get(Exercise, exercise_id)
    if ex is None:
        raise NotFound()
    ex.title_uz, ex.title_ru = title_uz, title_ru
    ex.description_uz, ex.description_ru = description_uz, description_ru
    ex.sets, ex.reps, ex.rest_seconds, ex.is_free = sets, reps, rest_seconds, is_free
    await _audit(session, admin, request, "content.exercise.update", "exercise", ex.id)
    await session.commit()
    return _saved(request, admin, f"/admin/content/exercises/{exercise_id}")


@router.post("/exercises/{exercise_id}/delete")
async def delete_exercise(
    exercise_id: int, request: Request, admin: Admin, session: Session
) -> Response:
    ex = await session.get(Exercise, exercise_id)
    if ex is None:
        raise NotFound()
    day_id = ex.day_id
    await session.delete(ex)
    await _audit(session, admin, request, "content.exercise.delete", "exercise", exercise_id)
    await session.commit()
    return _saved(request, admin, f"/admin/content/days/{day_id}")
