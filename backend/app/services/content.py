"""Goals, nutrition plans, shopping list, supplements and farma views."""

from __future__ import annotations

from collections import defaultdict

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Meal, User
from app.models.enums import FarmaSection, FarmaTier, GoalKind
from app.repositories.content import ContentRepository
from app.repositories.progress import ProgressRepository
from app.schemas.api import (
    FarmaOut,
    FarmaSectionOut,
    FarmaTierOut,
    GoalDetailOut,
    GoalOut,
    Macros,
    MealItemOut,
    MealOut,
    NutritionOut,
    PlanDayOut,
    Progress,
    SectionOut,
    ShoppingItemOut,
    ShoppingListOut,
    SupplementOut,
)
from app.services.access import AccessService
from app.services.errors import NotFound
from app.services.i18n_fields import loc

PREVIEW_DAYS = 1


def _meal_out(meal: Meal, lang: str) -> MealOut:
    items = [
        MealItemOut(
            food=loc(i, "food", lang),
            grams=i.grams,
            kcal=i.kcal,
            protein=i.protein_g,
            fat=i.fat_g,
            carbs=i.carbs_g,
        )
        for i in meal.items
    ]
    return MealOut(
        id=meal.id,
        name=loc(meal, "name", lang),
        time=meal.time_hint,
        totals=Macros(
            kcal=sum(i.kcal for i in items),
            protein=sum(i.protein for i in items),
            fat=sum(i.fat for i in items),
            carbs=sum(i.carbs for i in items),
        ),
        items=items,
    )


class ContentService:
    def __init__(self, session: AsyncSession, redis: Redis | None = None) -> None:
        self.session = session
        self.repo = ContentRepository(session)
        self.progress = ProgressRepository(session)
        self.access = AccessService(session, redis)

    async def goals(self, user: User) -> list[GoalOut]:
        paid = await self.access.has_full_access(user.id)
        lang = user.lang.value
        return [
            GoalOut(
                slug=g.slug,
                kind=g.kind.value,
                title=loc(g, "title", lang),
                subtitle=loc(g, "subtitle", lang),
                locked=(g.kind is GoalKind.FARMA and not paid),
            )
            for g in await self.repo.goals()
        ]

    async def goal_detail(self, user: User, slug: str, progress: Progress | None) -> GoalDetailOut:
        goal = await self.repo.goal_by_slug(slug)
        if goal is None or not goal.is_active:
            raise NotFound("goal_not_found")
        paid = await self.access.has_full_access(user.id)
        lang = user.lang.value
        sections: list[SectionOut] = []
        if goal.kind is GoalKind.PROGRAM:
            sections = [
                SectionOut(key="workout", locked=False, progress=progress),
                SectionOut(key="nutrition", locked=not paid),
                SectionOut(key="supplements", locked=False),
            ]
        return GoalDetailOut(
            slug=goal.slug,
            kind=goal.kind.value,
            title=loc(goal, "title", lang),
            subtitle=loc(goal, "subtitle", lang),
            locked=goal.kind is GoalKind.FARMA and not paid,
            progress=progress,
            sections=sections,
        )

    async def nutrition(self, user: User, slug: str) -> NutritionOut:
        goal = await self.repo.goal_by_slug(slug)
        if goal is None:
            raise NotFound("goal_not_found")
        plan = await self.repo.nutrition_plan(goal.id)
        if plan is None:
            raise NotFound("plan_not_found")
        paid = await self.access.has_full_access(user.id)
        lang = user.lang.value
        days = plan.days if paid else plan.days[:PREVIEW_DAYS]
        out_days: list[PlanDayOut] = []
        for d in days:
            mains = [m for m in d.meals if m.alternative_of_id is None]
            alts: dict[int, list[Meal]] = defaultdict(list)
            for m in d.meals:
                if m.alternative_of_id is not None:
                    alts[m.alternative_of_id].append(m)
            meals = []
            for m in mains:
                mo = _meal_out(m, lang)
                mo.alternatives = [_meal_out(a, lang) for a in alts.get(m.id, [])]
                meals.append(mo)
            out_days.append(
                PlanDayOut(
                    number=d.number,
                    totals=Macros(
                        kcal=sum(m.totals.kcal for m in meals),
                        protein=sum(m.totals.protein for m in meals),
                        fat=sum(m.totals.fat for m in meals),
                        carbs=sum(m.totals.carbs for m in meals),
                    ),
                    meals=meals,
                )
            )
        return NutritionOut(
            goal=goal.slug,
            title=loc(plan, "title", lang),
            description=loc(plan, "description", lang),
            target_kcal=plan.target_kcal,
            locked=not paid,
            days=out_days,
        )

    async def shopping_list(self, user: User, slug: str) -> ShoppingListOut:
        goal = await self.repo.goal_by_slug(slug)
        if goal is None:
            raise NotFound("goal_not_found")
        paid = await self.access.has_full_access(user.id)
        if not paid:
            return ShoppingListOut(goal=slug, locked=True, items=[])
        plan = await self.repo.nutrition_plan(goal.id)
        if plan is None:
            raise NotFound("plan_not_found")
        totals: dict[str, int] = defaultdict(int)
        for d in plan.days:
            for m in d.meals:
                if m.alternative_of_id is None:
                    for i in m.items:
                        totals[loc(i, "food", user.lang.value)] += i.grams
        items = [ShoppingItemOut(food=f, grams=g) for f, g in totals.items()]
        items.sort(key=lambda x: -x.grams)
        return ShoppingListOut(goal=slug, locked=False, items=items)

    async def supplements(self, user: User) -> list[SupplementOut]:
        lang = user.lang.value
        return [
            SupplementOut(
                slug=s.slug,
                icon=s.icon,
                title=loc(s, "title", lang),
                what=loc(s, "what", lang),
                when=loc(s, "when", lang),
                dose=loc(s, "dose", lang),
                notes=loc(s, "notes", lang),
            )
            for s in await self.repo.supplements()
        ]

    async def farma(self, user: User) -> FarmaOut:
        paid = await self.access.has_full_access(user.id)
        lang = user.lang.value
        courses = {(c.section, c.tier): c for c in await self.repo.farma()}
        sections: list[FarmaSectionOut] = []
        for section in FarmaSection:
            tiers: list[FarmaTierOut] = []
            for tier in FarmaTier:
                c = courses.get((section, tier))
                if c is None:
                    continue
                tiers.append(
                    FarmaTierOut(
                        tier=tier.value,
                        title=loc(c, "title", lang),
                        published=c.is_published,
                        body=loc(c, "body", lang) if paid else None,
                    )
                )
            sections.append(FarmaSectionOut(section=section.value, tiers=tiers))
        return FarmaOut(locked=not paid, sections=sections)
