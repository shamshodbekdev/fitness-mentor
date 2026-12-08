"""Load realistic demo content: goals, 4-week programs, nutrition, supplements, farma skeleton.

Usage:
    python -m scripts.seed            # seed only if no content exists yet
    python -m scripts.seed --force    # wipe content tables (and progress) and reseed
"""

from __future__ import annotations

import argparse
import asyncio

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.db import Database
from app.models import (
    Day,
    Exercise,
    FarmaCourse,
    Goal,
    Meal,
    MealItem,
    NutritionPlan,
    PlanDay,
    Program,
    SupplementGuide,
    Week,
)
from app.models.enums import FarmaSection, FarmaTier, GoalKind
from app.services.app_settings import AppSettingsService
from scripts.seed_data import uz
from scripts.seed_data.exercises import LIBRARY
from scripts.seed_data.farma import PLACEHOLDER_RU, PLACEHOLDER_UZ, SECTION_TITLES, TIER_TITLES
from scripts.seed_data.nutrition import FOODS, PLANS, item_macros
from scripts.seed_data.programs import PROGRAMS, ProgramTpl
from scripts.seed_data.supplements import SUPPLEMENTS

GOALS = [
    (
        "mass",
        GoalKind.PROGRAM,
        "Massa olish",
        "Набор массы",
        "Kuch va mushak hajmi",
        "Сила и мышечный объём",
    ),
    (
        "loss",
        GoalKind.PROGRAM,
        "Ozish",
        "Похудение",
        "Yog' yoqish va relyef",
        "Жиросжигание и рельеф",
    ),
    (
        "farma",
        GoalKind.FARMA,
        "Farma",
        "Фарма",
        "Murabbiy kurslari",
        "Курсы от тренера",
    ),
]


async def _wipe(session: AsyncSession) -> None:
    for model in (FarmaCourse, SupplementGuide, NutritionPlan, Program, Goal):
        await session.execute(delete(model))


async def _seed_program(session: AsyncSession, goal: Goal, tpl: ProgramTpl) -> int:
    program = Program(
        goal_id=goal.id,
        title_uz=uz(tpl.title_uz),
        title_ru=tpl.title_ru,
        description_uz=uz(tpl.description_uz),
        description_ru=tpl.description_ru,
    )
    session.add(program)
    await session.flush()
    count = 0
    for w in range(4):
        week = Week(
            program_id=program.id,
            number=w + 1,
            title_uz=uz(tpl.week_titles[w][0]),
            title_ru=tpl.week_titles[w][1],
        )
        session.add(week)
        await session.flush()
        days = tpl.days_b if (w >= 2 and tpl.days_b) else tpl.days_a
        for d, day_tpl in enumerate(days):
            day = Day(
                week_id=week.id,
                number=d + 1,
                title_uz=uz(day_tpl.title_uz),
                title_ru=day_tpl.title_ru,
            )
            session.add(day)
            await session.flush()
            for order, (key, sets, reps, rest) in enumerate(day_tpl.rows, start=1):
                ex = LIBRARY[key]
                session.add(
                    Exercise(
                        day_id=day.id,
                        order=order,
                        title_uz=uz(ex.uz),
                        title_ru=ex.ru,
                        description_uz=uz(ex.tip_uz),
                        description_ru=ex.tip_ru,
                        sets=min(sets + tpl.sets_delta[w], 6) if sets > 1 else sets,
                        reps=reps,
                        rest_seconds=max(rest + tpl.rest_delta[w], 15) if rest else 0,
                        is_free=(w == 0 and d == 0 and order == 1),
                    )
                )
                count += 1
    return count


async def _seed_nutrition(session: AsyncSession, goals: dict[str, Goal]) -> None:
    for tpl in PLANS:
        plan = NutritionPlan(
            goal_id=goals[tpl.goal_slug].id,
            title_uz=uz(tpl.title_uz),
            title_ru=tpl.title_ru,
            description_uz=uz(tpl.description_uz),
            description_ru=tpl.description_ru,
            target_kcal=tpl.target_kcal,
        )
        session.add(plan)
        await session.flush()
        for d in range(7):
            pday = PlanDay(plan_id=plan.id, number=d + 1)
            session.add(pday)
            await session.flush()
            for order, mtpl in enumerate(tpl.meals, start=1):
                main_opt = mtpl.options[d % len(mtpl.options)]
                alt_opt = mtpl.options[(d + 1) % len(mtpl.options)]
                main = Meal(
                    plan_day_id=pday.id,
                    order=order,
                    name_uz=uz(mtpl.name_uz),
                    name_ru=mtpl.name_ru,
                    time_hint=mtpl.time_hint,
                )
                session.add(main)
                await session.flush()
                alt = Meal(
                    plan_day_id=pday.id,
                    order=order,
                    name_uz=uz(mtpl.name_uz),
                    name_ru=mtpl.name_ru,
                    time_hint=mtpl.time_hint,
                    alternative_of_id=main.id,
                )
                session.add(alt)
                await session.flush()
                for meal, opt in ((main, main_opt), (alt, alt_opt)):
                    for i, (food_key, grams) in enumerate(opt, start=1):
                        kcal, p, f, c = item_macros(food_key, grams)
                        food = FOODS[food_key]
                        session.add(
                            MealItem(
                                meal_id=meal.id,
                                order=i,
                                food_uz=uz(food.uz),
                                food_ru=food.ru,
                                grams=grams,
                                kcal=kcal,
                                protein_g=p,
                                fat_g=f,
                                carbs_g=c,
                            )
                        )


async def seed(force: bool) -> None:
    db = Database(get_settings())
    try:
        async with db.session() as session:
            await AppSettingsService(session).ensure_defaults()
            existing = await session.scalar(select(func.count()).select_from(Goal))
            if existing and not force:
                await session.commit()
                print("Content already present; settings defaults ensured. Use --force to reseed.")
                return
            if force:
                await _wipe(session)

            goals: dict[str, Goal] = {}
            for order, (slug, kind, t_uz, t_ru, s_uz, s_ru) in enumerate(GOALS, start=1):
                goal = Goal(
                    slug=slug,
                    kind=kind,
                    title_uz=uz(t_uz),
                    title_ru=t_ru,
                    subtitle_uz=uz(s_uz),
                    subtitle_ru=s_ru,
                    order=order,
                )
                session.add(goal)
                goals[slug] = goal
            await session.flush()

            total = 0
            for tpl in PROGRAMS:
                total += await _seed_program(session, goals[tpl.goal_slug], tpl)
            await _seed_nutrition(session, goals)

            for order, s in enumerate(SUPPLEMENTS, start=1):
                fields = {k: uz(v) if k.endswith("_uz") else v for k, v in s._asdict().items()}
                session.add(SupplementGuide(order=order, **fields))

            for section in FarmaSection:
                for tier in FarmaTier:
                    s_uz, s_ru = SECTION_TITLES[section]
                    t_uz, t_ru = TIER_TITLES[tier]
                    session.add(
                        FarmaCourse(
                            section=section,
                            tier=tier,
                            title_uz=uz(f"{s_uz}: {t_uz}"),
                            title_ru=f"{s_ru}: {t_ru}",
                            body_uz=uz(PLACEHOLDER_UZ),
                            body_ru=PLACEHOLDER_RU,
                            is_published=False,
                        )
                    )
            await session.commit()
            print(f"Seeded {len(goals)} goals, {total} exercises, {len(PLANS)} nutrition plans.")
    finally:
        await db.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="wipe content and reseed")
    args = parser.parse_args()
    asyncio.run(seed(args.force))


if __name__ == "__main__":
    main()
