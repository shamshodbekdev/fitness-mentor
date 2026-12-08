"""Energy and macro targets (Mifflin-St Jeor BMR × activity factor, goal adjustment)."""

from __future__ import annotations

from dataclasses import dataclass

from app.models.enums import Activity, Sex

ACTIVITY_FACTORS: dict[Activity, float] = {
    Activity.SEDENTARY: 1.2,
    Activity.LIGHT: 1.375,
    Activity.MODERATE: 1.55,
    Activity.ACTIVE: 1.725,
    Activity.VERY_ACTIVE: 1.9,
}

# kcal multiplier and protein g/kg per goal
GOAL_RULES: dict[str, tuple[float, float]] = {
    "mass": (1.15, 2.0),
    "loss": (0.80, 2.2),
    "farma": (1.0, 2.0),
}
FAT_SHARE = 0.25  # of total kcal
MIN_KCAL = {Sex.MALE: 1500, Sex.FEMALE: 1200}


@dataclass(frozen=True, slots=True)
class Targets:
    bmr: int
    tdee: int
    kcal: int
    protein_g: int
    fat_g: int
    carbs_g: int


def bmr_mifflin(sex: Sex, weight_kg: float, height_cm: float, age: int) -> float:
    base = 10 * weight_kg + 6.25 * height_cm - 5 * age
    return base + 5 if sex is Sex.MALE else base - 161


def calculate_targets(
    *, sex: Sex, age: int, height_cm: float, weight_kg: float, activity: Activity, goal: str
) -> Targets:
    bmr = bmr_mifflin(sex, weight_kg, height_cm, age)
    tdee = bmr * ACTIVITY_FACTORS[activity]
    factor, protein_per_kg = GOAL_RULES.get(goal, (1.0, 1.8))
    kcal = max(tdee * factor, MIN_KCAL[sex])
    protein = protein_per_kg * weight_kg
    fat = kcal * FAT_SHARE / 9
    carbs = max((kcal - protein * 4 - fat * 9) / 4, 0)
    return Targets(
        bmr=round(bmr),
        tdee=round(tdee),
        kcal=int(round(kcal / 10) * 10),
        protein_g=round(protein),
        fat_g=round(fat),
        carbs_g=round(carbs),
    )
