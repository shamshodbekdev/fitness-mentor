"""4-week demo programs. Each day is a list of (exercise_key, sets, reps, rest_seconds)."""

from typing import NamedTuple

Row = tuple[str, int, str, int]


class DayTpl(NamedTuple):
    title_uz: str
    title_ru: str
    rows: list[Row]


class ProgramTpl(NamedTuple):
    goal_slug: str
    title_uz: str
    title_ru: str
    description_uz: str
    description_ru: str
    week_titles: list[tuple[str, str]]
    days_a: list[DayTpl]  # weeks 1-2
    days_b: list[DayTpl]  # weeks 3-4
    sets_delta: list[int]  # per week
    rest_delta: list[int]  # per week (seconds)


MASS = ProgramTpl(
    goal_slug="mass",
    title_uz="Massa olish: 4 haftalik dastur",
    title_ru="Набор массы: 4-недельная программа",
    description_uz="Haftasiga 4 ta mashg'ulot: split, progressiv yuklama va to'liq tiklanish.",
    description_ru=(
        "4 тренировки в неделю: сплит, прогрессия нагрузки и полноценное восстановление."
    ),
    week_titles=[
        ("Moslashuv", "Адаптация"),
        ("Hajm", "Объём"),
        ("Kuch", "Сила"),
        ("Cho'qqi", "Пик"),
    ],
    days_a=[
        DayTpl(
            "Ko'krak va tritseps",
            "Грудь и трицепс",
            [
                ("bench_press", 4, "8–10", 120),
                ("incline_db_press", 3, "10", 90),
                ("db_fly", 3, "12", 60),
                ("dips_chest", 3, "10", 90),
                ("cable_crossover", 3, "15", 60),
                ("close_grip_bench", 3, "10", 90),
                ("french_press", 3, "12", 60),
                ("triceps_pushdown", 3, "15", 45),
            ],
        ),
        DayTpl(
            "Orqa va bitseps",
            "Спина и бицепс",
            [
                ("deadlift", 4, "6", 180),
                ("pullups", 4, "6–10", 120),
                ("barbell_row", 4, "8", 90),
                ("lat_pulldown", 3, "12", 60),
                ("seated_row", 3, "12", 60),
                ("barbell_curl", 3, "10", 60),
                ("hammer_curl", 3, "12", 60),
                ("hyperext", 3, "15", 45),
            ],
        ),
        DayTpl(
            "Oyoqlar",
            "Ноги",
            [
                ("squat", 4, "8", 180),
                ("leg_press", 4, "12", 120),
                ("rdl", 3, "10", 120),
                ("lunges", 3, "10", 90),
                ("leg_ext", 3, "15", 60),
                ("leg_curl", 3, "12", 60),
                ("calf_raise", 4, "15", 45),
                ("plank", 3, "45 s", 45),
                ("hanging_leg_raise", 3, "12", 60),
            ],
        ),
        DayTpl(
            "Yelka va press",
            "Плечи и пресс",
            [
                ("ohp", 4, "8", 120),
                ("db_shoulder_press", 3, "10", 90),
                ("lateral_raise", 4, "15", 45),
                ("rear_delt_fly", 3, "15", 45),
                ("face_pull", 3, "15", 45),
                ("shrugs", 3, "12", 60),
                ("hanging_leg_raise", 3, "12", 60),
                ("crunch", 3, "20", 45),
                ("plank", 3, "60 s", 45),
            ],
        ),
    ],
    days_b=[
        DayTpl(
            "Ko'krak va tritseps",
            "Грудь и трицепс",
            [
                ("incline_bench", 4, "8", 120),
                ("bench_press", 3, "6–8", 150),
                ("cable_crossover", 3, "15", 60),
                ("dips_chest", 3, "12", 90),
                ("pushups", 3, "15–20", 60),
                ("close_grip_bench", 3, "8", 90),
                ("overhead_db_ext", 3, "12", 60),
                ("triceps_pushdown", 3, "15", 45),
            ],
        ),
        DayTpl(
            "Orqa va bitseps",
            "Спина и бицепс",
            [
                ("pullups", 4, "8–10", 120),
                ("barbell_row", 4, "6–8", 120),
                ("db_row", 3, "10", 90),
                ("lat_pulldown", 3, "12", 60),
                ("seated_row", 3, "12", 60),
                ("hyperext", 3, "15", 45),
                ("incline_db_curl", 3, "10", 60),
                ("preacher_curl", 3, "12", 60),
                ("hammer_curl", 2, "15", 45),
            ],
        ),
        DayTpl(
            "Oyoqlar",
            "Ноги",
            [
                ("squat", 5, "5", 180),
                ("bulgarian", 3, "10", 90),
                ("rdl", 3, "8", 120),
                ("hip_thrust", 3, "10", 90),
                ("leg_press", 3, "15", 90),
                ("leg_curl", 3, "12", 60),
                ("leg_ext", 3, "15", 60),
                ("calf_raise", 4, "12", 45),
                ("cable_crunch", 3, "15", 45),
            ],
        ),
        DayTpl(
            "Yelka va press",
            "Плечи и пресс",
            [
                ("db_shoulder_press", 4, "10", 90),
                ("ohp", 3, "6", 150),
                ("upright_row", 3, "12", 60),
                ("lateral_raise", 4, "15", 45),
                ("rear_delt_fly", 3, "15", 45),
                ("face_pull", 3, "15", 45),
                ("shrugs", 3, "12", 60),
                ("russian_twist", 3, "20", 45),
                ("side_plank", 2, "40 s", 30),
            ],
        ),
    ],
    sets_delta=[0, 0, 1, 1],
    rest_delta=[0, 0, 0, 0],
)

LOSS = ProgramTpl(
    goal_slug="loss",
    title_uz="Ozish: 4 haftalik dastur",
    title_ru="Похудение: 4-недельная программа",
    description_uz="Kuch + metabolik mashg'ulotlar: mushakni saqlagan holda yog' yoqish.",
    description_ru="Силовые + метаболические тренировки: сжигаем жир, сохраняя мышцы.",
    week_titles=[
        ("Start", "Старт"),
        ("Temp", "Темп"),
        ("Intensiv", "Интенсив"),
        ("Final", "Финиш"),
    ],
    days_a=[
        DayTpl(
            "Butun tana A",
            "Всё тело A",
            [
                ("goblet_squat", 3, "15", 60),
                ("pushups", 3, "12", 45),
                ("db_row", 3, "12", 60),
                ("walking_lunges", 3, "12", 60),
                ("db_shoulder_press", 3, "12", 60),
                ("rdl", 3, "12", 60),
                ("plank", 3, "40 s", 30),
                ("mountain_climbers", 3, "30 s", 30),
                ("incline_walk", 1, "15 min", 0),
            ],
        ),
        DayTpl(
            "HIIT va kor",
            "HIIT и кор",
            [
                ("jumping_jacks", 3, "40 s", 20),
                ("burpees", 4, "10", 40),
                ("kb_swing", 4, "15", 45),
                ("jump_squat", 3, "12", 45),
                ("mountain_climbers", 3, "40 s", 30),
                ("battle_ropes", 4, "30 s", 30),
                ("bicycle_crunch", 3, "20", 30),
                ("russian_twist", 3, "20", 30),
                ("side_plank", 2, "30 s", 20),
            ],
        ),
        DayTpl(
            "Butun tana B",
            "Всё тело B",
            [
                ("leg_press", 3, "15", 60),
                ("lat_pulldown", 3, "12", 60),
                ("incline_db_press", 3, "12", 60),
                ("step_ups", 3, "12", 45),
                ("seated_row", 3, "12", 60),
                ("lateral_raise", 3, "15", 45),
                ("hip_thrust", 3, "15", 60),
                ("crunch", 3, "20", 30),
                ("bike_intervals", 1, "10 min", 0),
            ],
        ),
        DayTpl(
            "Metabolik sxema",
            "Метаболическая круговая",
            [
                ("thrusters", 4, "12", 60),
                ("rowing_machine", 4, "250 m", 60),
                ("kb_swing", 4, "15", 45),
                ("walking_lunges", 3, "16", 45),
                ("pushups", 3, "15", 45),
                ("jump_rope", 4, "60 s", 30),
                ("hanging_leg_raise", 3, "12", 45),
                ("treadmill_intervals", 1, "12 min", 0),
            ],
        ),
    ],
    days_b=[],  # same exercises; intensity grows via sets/rest deltas
    sets_delta=[0, 0, 1, 1],
    rest_delta=[0, -5, -10, -15],
)

PROGRAMS = [MASS, LOSS]
