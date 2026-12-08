from datetime import UTC, date, datetime, time

import pytest
from fakeredis import FakeAsyncRedis

from app.i18n import LOCALES, t
from app.models import Reminder
from app.models.enums import Activity, Sex
from app.services.nutrition_calc import bmr_mifflin, calculate_targets
from app.services.rate_limit import RateLimiter
from app.services.users import compute_streak
from app.worker.reminders import is_due


def test_bmr_mifflin_reference_values() -> None:
    assert bmr_mifflin(Sex.MALE, 80, 180, 30) == pytest.approx(1780)
    assert bmr_mifflin(Sex.FEMALE, 60, 165, 30) == pytest.approx(1320.25)


def test_targets_mass_vs_loss() -> None:
    mass = calculate_targets(
        sex=Sex.MALE, age=25, height_cm=180, weight_kg=75, activity=Activity.MODERATE, goal="mass"
    )
    loss = calculate_targets(
        sex=Sex.MALE, age=25, height_cm=180, weight_kg=75, activity=Activity.MODERATE, goal="loss"
    )
    assert mass.kcal > mass.tdee > loss.kcal
    assert mass.kcal % 10 == 0
    assert loss.protein_g == 165  # 2.2 g/kg
    total = loss.protein_g * 4 + loss.fat_g * 9 + loss.carbs_g * 4
    assert abs(total - loss.kcal) < 25


def test_targets_floor_for_small_people() -> None:
    tgt = calculate_targets(
        sex=Sex.FEMALE,
        age=70,
        height_cm=145,
        weight_kg=40,
        activity=Activity.SEDENTARY,
        goal="loss",
    )
    assert tgt.kcal >= 1200


def test_streak() -> None:
    today = date(2026, 1, 10)
    assert compute_streak([], today) == 0
    assert compute_streak([date(2026, 1, 10), date(2026, 1, 9), date(2026, 1, 7)], today) == 2
    assert (
        compute_streak([date(2026, 1, 9), date(2026, 1, 8)], today) == 2
    )  # still alive until tonight
    assert compute_streak([date(2026, 1, 5)], today) == 0


def test_i18n_locales_have_same_keys_and_placeholders() -> None:
    assert set(LOCALES["uz"]) == set(LOCALES["ru"])
    import string

    for key in LOCALES["uz"]:
        fields = lambda s: {f for _, f, _, _ in string.Formatter().parse(s) if f}  # noqa: E731
        assert fields(LOCALES["uz"][key]) == fields(LOCALES["ru"][key]), key
    assert t("ru", "receipt.prompt", price="1") != t("uz", "receipt.prompt", price="1")
    assert t("xx", "cmd.help") == LOCALES["uz"]["cmd.help"]


def test_reminder_due_window() -> None:
    r = Reminder(
        user_id=1, enabled=True, time_local=time(18, 0), tz="Asia/Tashkent", days_mask=0b1111111
    )
    at = lambda h, m: datetime(2026, 1, 5, h, m, tzinfo=UTC)  # noqa: E731  (Monday; Tashkent = UTC+5)
    assert is_due(r, at(13, 0))
    assert is_due(r, at(13, 9))
    assert not is_due(r, at(13, 10))
    assert not is_due(r, at(12, 59))
    r.last_sent_on = date(2026, 1, 5)
    assert not is_due(r, at(13, 1))
    r.last_sent_on = None
    r.days_mask = 0b0000010  # Tuesday only
    assert not is_due(r, at(13, 0))


async def test_rate_limiter() -> None:
    rl = RateLimiter(FakeAsyncRedis(decode_responses=True))
    results = [await rl.hit("k", 3, 60) for _ in range(5)]
    assert results == [True, True, True, False, False]
    await rl.reset("k")
    assert await rl.hit("k", 3, 60)
