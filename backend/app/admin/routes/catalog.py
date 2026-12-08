"""Nutrition plans, supplements and farma editors."""

from __future__ import annotations

from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Form, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.admin.i18n import gettext
from app.admin.session import Admin
from app.admin.templating import templates
from app.api.deps import Session, client_ip
from app.models import FarmaCourse, Goal, Meal, MealItem, NutritionPlan, PlanDay, SupplementGuide
from app.repositories.admin import AuditRepository
from app.repositories.content import ContentRepository
from app.services.errors import NotFound

router = APIRouter()
Short = Annotated[str, Form(max_length=160)]
Text = Annotated[str, Form(max_length=8000)]


def _toast(admin: Admin) -> dict[str, str]:
    return {"X-Toast": quote(gettext(admin.lang, "common.saved"))}


async def _audit(
    session: Session, admin: Admin, request: Request, action: str, entity: str, eid: int
) -> None:
    await AuditRepository(session).add(
        admin_id=admin.admin.id, action=action, entity=entity, entity_id=eid, ip=client_ip(request)
    )


# --- nutrition ------------------------------------------------------------------------------


@router.get("/nutrition", response_class=HTMLResponse)
async def plans(request: Request, admin: Admin, session: Session) -> HTMLResponse:
    rows = (
        await session.execute(
            select(NutritionPlan, Goal)
            .join(Goal, Goal.id == NutritionPlan.goal_id)
            .order_by(Goal.order)
        )
    ).all()
    return templates.TemplateResponse(request, "nutrition/plans.html", {"rows": rows})


@router.get("/nutrition/{plan_id}", response_class=HTMLResponse)
async def plan(
    plan_id: int,
    request: Request,
    admin: Admin,
    session: Session,
    day: Annotated[int, Query(ge=1, le=7)] = 1,
) -> HTMLResponse:
    p = await session.scalar(
        select(NutritionPlan)
        .where(NutritionPlan.id == plan_id)
        .options(
            selectinload(NutritionPlan.days).selectinload(PlanDay.meals).selectinload(Meal.items)
        )
    )
    if p is None:
        raise NotFound()
    current = next((d for d in p.days if d.number == day), None)
    return templates.TemplateResponse(
        request, "nutrition/plan.html", {"plan": p, "day": current, "day_no": day}
    )


@router.post("/nutrition/{plan_id}")
async def update_plan(
    plan_id: int,
    request: Request,
    admin: Admin,
    session: Session,
    title_uz: Short,
    title_ru: Short,
    target_kcal: Annotated[int, Form(ge=0, le=20000)],
    description_uz: Text = "",
    description_ru: Text = "",
) -> Response:
    p = await session.get(NutritionPlan, plan_id)
    if p is None:
        raise NotFound()
    p.title_uz, p.title_ru, p.description_uz, p.description_ru, p.target_kcal = (
        title_uz,
        title_ru,
        description_uz,
        description_ru,
        target_kcal,
    )
    await _audit(session, admin, request, "nutrition.plan.update", "nutrition_plan", p.id)
    await session.commit()
    return RedirectResponse(f"/admin/nutrition/{plan_id}", status_code=303, headers=_toast(admin))


@router.post("/nutrition/meals/{meal_id}")
async def update_meal(
    meal_id: int,
    request: Request,
    admin: Admin,
    session: Session,
    name_uz: Short,
    name_ru: Short,
    time_hint: Annotated[str, Form(max_length=16)] = "",
) -> Response:
    m = await session.get(Meal, meal_id)
    if m is None:
        raise NotFound()
    m.name_uz, m.name_ru, m.time_hint = name_uz, name_ru, time_hint
    await _audit(session, admin, request, "nutrition.meal.update", "meal", m.id)
    await session.commit()
    return Response(status_code=204, headers=_toast(admin))


@router.post("/nutrition/items/{item_id}")
async def update_item(
    item_id: int,
    request: Request,
    admin: Admin,
    session: Session,
    food_uz: Short,
    food_ru: Short,
    grams: Annotated[int, Form(ge=0, le=5000)],
    kcal: Annotated[int, Form(ge=0, le=10000)],
    protein_g: Annotated[int, Form(ge=0, le=1000)],
    fat_g: Annotated[int, Form(ge=0, le=1000)],
    carbs_g: Annotated[int, Form(ge=0, le=1000)],
) -> Response:
    i = await session.get(MealItem, item_id)
    if i is None:
        raise NotFound()
    i.food_uz, i.food_ru, i.grams, i.kcal, i.protein_g, i.fat_g, i.carbs_g = (
        food_uz,
        food_ru,
        grams,
        kcal,
        protein_g,
        fat_g,
        carbs_g,
    )
    await _audit(session, admin, request, "nutrition.item.update", "meal_item", i.id)
    await session.commit()
    return Response(status_code=204, headers=_toast(admin))


# --- supplements ----------------------------------------------------------------------------


@router.get("/supplements", response_class=HTMLResponse)
async def supplements(request: Request, admin: Admin, session: Session) -> HTMLResponse:
    rows = (await session.scalars(select(SupplementGuide).order_by(SupplementGuide.order))).all()
    return templates.TemplateResponse(request, "supplements.html", {"rows": rows})


@router.post("/supplements/{sid}")
async def update_supplement(
    sid: int,
    request: Request,
    admin: Admin,
    session: Session,
    title_uz: Short,
    title_ru: Short,
    what_uz: Text = "",
    what_ru: Text = "",
    when_uz: Text = "",
    when_ru: Text = "",
    dose_uz: Text = "",
    dose_ru: Text = "",
    notes_uz: Text = "",
    notes_ru: Text = "",
    icon: Annotated[str, Form(max_length=16)] = "",
    is_active: Annotated[bool, Form()] = False,
) -> Response:
    s = await session.get(SupplementGuide, sid)
    if s is None:
        raise NotFound()
    for k, v in {
        "title_uz": title_uz,
        "title_ru": title_ru,
        "what_uz": what_uz,
        "what_ru": what_ru,
        "when_uz": when_uz,
        "when_ru": when_ru,
        "dose_uz": dose_uz,
        "dose_ru": dose_ru,
        "notes_uz": notes_uz,
        "notes_ru": notes_ru,
        "icon": icon,
        "is_active": is_active,
    }.items():
        setattr(s, k, v)
    await _audit(session, admin, request, "supplement.update", "supplement", s.id)
    await session.commit()
    return RedirectResponse(f"/admin/supplements#s{sid}", status_code=303, headers=_toast(admin))


# --- farma ----------------------------------------------------------------------------------


@router.get("/farma", response_class=HTMLResponse)
async def farma(request: Request, admin: Admin, session: Session) -> HTMLResponse:
    rows = await ContentRepository(session).farma()
    return templates.TemplateResponse(request, "farma.html", {"rows": rows})


@router.post("/farma/{cid}")
async def update_farma(
    cid: int,
    request: Request,
    admin: Admin,
    session: Session,
    title_uz: Short,
    title_ru: Short,
    body_uz: Text = "",
    body_ru: Text = "",
    is_published: Annotated[bool, Form()] = False,
) -> Response:
    c = await session.get(FarmaCourse, cid)
    if c is None:
        raise NotFound()
    c.title_uz, c.title_ru, c.body_uz, c.body_ru, c.is_published = (
        title_uz,
        title_ru,
        body_uz,
        body_ru,
        is_published,
    )
    await _audit(session, admin, request, "farma.update", "farma_course", c.id)
    await session.commit()
    return RedirectResponse(f"/admin/farma#c{cid}", status_code=303, headers=_toast(admin))
