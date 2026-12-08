from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import Ctx, CurrentUser, Session, rate_limit
from app.schemas.api import (
    CompleteOut,
    DayDetailOut,
    ExerciseDetailOut,
    FarmaOut,
    GoalDetailOut,
    GoalOut,
    NutritionOut,
    ProgramOut,
    Progress,
    ProgressIn,
    ShoppingListOut,
    SupplementOut,
    WeekDetailOut,
)
from app.services.content import ContentService
from app.services.errors import NotFound
from app.services.program import ProgramService

router = APIRouter(tags=["content"])


@router.get("/goals", response_model=list[GoalOut])
async def goals(user: CurrentUser, ctx: Ctx, session: Session) -> list[GoalOut]:
    items = await ContentService(session, ctx.redis).goals(user)
    programs = ProgramService(session, ctx.redis)
    for g in items:
        if g.kind == "program":
            lp = await programs.load(user, g.slug)
            g.progress = Progress(done=lp.evaluation.done, total=lp.evaluation.total)
    return items


@router.get("/goals/{slug}", response_model=GoalDetailOut)
async def goal_detail(slug: str, user: CurrentUser, ctx: Ctx, session: Session) -> GoalDetailOut:
    progress = None
    try:
        lp = await ProgramService(session, ctx.redis).load(user, slug)
        progress = Progress(done=lp.evaluation.done, total=lp.evaluation.total)
    except NotFound:
        progress = None
    return await ContentService(session, ctx.redis).goal_detail(user, slug, progress)


@router.get("/programs/{slug}", response_model=ProgramOut)
async def program(slug: str, user: CurrentUser, ctx: Ctx, session: Session) -> ProgramOut:
    return await ProgramService(session, ctx.redis, ctx.media).program_view(user, slug)


@router.get("/programs/{slug}/weeks/{week}", response_model=WeekDetailOut)
async def week(
    slug: str, week: int, user: CurrentUser, ctx: Ctx, session: Session
) -> WeekDetailOut:
    return await ProgramService(session, ctx.redis, ctx.media).week_view(user, slug, week)


@router.get("/programs/{slug}/weeks/{week}/days/{day}", response_model=DayDetailOut)
async def day(
    slug: str, week: int, day: int, user: CurrentUser, ctx: Ctx, session: Session
) -> DayDetailOut:
    return await ProgramService(session, ctx.redis, ctx.media).day_view(user, slug, week, day)


@router.get("/exercises/{exercise_id}", response_model=ExerciseDetailOut)
async def exercise(
    exercise_id: int, user: CurrentUser, ctx: Ctx, session: Session
) -> ExerciseDetailOut:
    return await ProgramService(session, ctx.redis, ctx.media).exercise_view(user, exercise_id)


@router.post(
    "/exercises/{exercise_id}/progress",
    response_model=CompleteOut,
    dependencies=[Depends(rate_limit("progress", 120, 60))],
)
async def exercise_progress(
    exercise_id: int, body: ProgressIn, user: CurrentUser, ctx: Ctx, session: Session
) -> CompleteOut:
    out = await ProgramService(session, ctx.redis).record(
        user, exercise_id, watched_pct=body.watched_pct
    )
    await session.commit()
    return out


@router.post(
    "/exercises/{exercise_id}/complete",
    response_model=CompleteOut,
    dependencies=[Depends(rate_limit("complete", 60, 60))],
)
async def exercise_complete(
    exercise_id: int, user: CurrentUser, ctx: Ctx, session: Session
) -> CompleteOut:
    out = await ProgramService(session, ctx.redis).record(
        user, exercise_id, watched_pct=100, mark_done=True
    )
    await session.commit()
    return out


@router.get("/nutrition/{slug}", response_model=NutritionOut)
async def nutrition(slug: str, user: CurrentUser, ctx: Ctx, session: Session) -> NutritionOut:
    return await ContentService(session, ctx.redis).nutrition(user, slug)


@router.get("/nutrition/{slug}/shopping-list", response_model=ShoppingListOut)
async def shopping_list(
    slug: str, user: CurrentUser, ctx: Ctx, session: Session
) -> ShoppingListOut:
    return await ContentService(session, ctx.redis).shopping_list(user, slug)


@router.get("/supplements", response_model=list[SupplementOut])
async def supplements(user: CurrentUser, ctx: Ctx, session: Session) -> list[SupplementOut]:
    return await ContentService(session, ctx.redis).supplements(user)


@router.get("/farma", response_model=FarmaOut)
async def farma(user: CurrentUser, ctx: Ctx, session: Session) -> FarmaOut:
    return await ContentService(session, ctx.redis).farma(user)
