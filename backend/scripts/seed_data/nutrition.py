"""Demo nutrition plans. Macros are computed from a per-100 g food table, so totals stay consistent.

Values are typical reference values for cooked/ready-to-eat foods unless noted (dry).
"""

from typing import NamedTuple


class Food(NamedTuple):
    uz: str
    ru: str
    kcal: float
    protein: float
    fat: float
    carbs: float


FOODS: dict[str, Food] = {
    "oats": Food("Suli yormasi (quruq)", "Овсяные хлопья (сухие)", 370, 13, 7, 60),
    "milk": Food("Sut 2,5%", "Молоко 2,5%", 52, 3, 2.5, 4.7),
    "banana": Food("Banan", "Банан", 89, 1.1, 0.3, 23),
    "eggs": Food("Tovuq tuxumi", "Яйца куриные", 155, 13, 11, 1.1),
    "egg_whites": Food("Tuxum oqi", "Яичный белок", 52, 11, 0.2, 0.7),
    "bread": Food("To'liq donli non", "Цельнозерновой хлеб", 250, 9, 3.5, 43),
    "lavash": Food("Lavash", "Лаваш", 275, 9, 1.2, 56),
    "chicken": Food("Tovuq ko'kragi (pishirilgan)", "Куриная грудка (отварная)", 165, 31, 3.6, 0),
    "turkey": Food("Kurka go'shti (pishirilgan)", "Индейка (запечённая)", 135, 29, 2, 0),
    "beef": Food("Mol go'shti, yog'siz (dimlangan)", "Говядина постная (тушёная)", 220, 30, 10, 0),
    "salmon": Food("Losos (pishirilgan)", "Лосось (запечённый)", 206, 22, 13, 0),
    "tuna": Food("Tunets (o'z sharbatida)", "Тунец в собственном соку", 116, 26, 1, 0),
    "rice": Food("Guruch (qaynatilgan)", "Рис отварной", 130, 2.7, 0.3, 28),
    "buckwheat": Food("Grechka (qaynatilgan)", "Гречка отварная", 110, 4.2, 1.1, 21),
    "pasta": Food(
        "Makaron, qattiq bug'doy (qaynatilgan)", "Макароны (отварные)", 150, 5.5, 0.9, 30
    ),
    "potato": Food("Kartoshka (qaynatilgan)", "Картофель отварной", 87, 2, 0.1, 20),
    "mung": Food("Mosh (qaynatilgan)", "Маш (отварной)", 105, 7, 0.4, 19),
    "plov": Food("Osh (palov)", "Плов", 180, 6, 8, 22),
    "cottage": Food("Tvorog 5%", "Творог 5%", 121, 17, 5, 3),
    "yogurt": Food("Grek yogurti", "Греческий йогурт", 97, 9, 5, 4),
    "kefir": Food("Kefir 1%", "Кефир 1%", 40, 3, 1, 4),
    "cheese": Food("Qattiq pishloq", "Сыр твёрдый", 350, 26, 27, 2),
    "whey": Food("Zardob oqsili (protein)", "Сывороточный протеин", 400, 80, 6, 8),
    "peanut_butter": Food("Yeryong'oq pastasi", "Арахисовая паста", 588, 25, 50, 20),
    "walnuts": Food("Yong'oq", "Грецкий орех", 654, 15, 65, 14),
    "almonds": Food("Bodom", "Миндаль", 579, 21, 50, 22),
    "olive_oil": Food("Zaytun moyi", "Оливковое масло", 884, 0, 100, 0),
    "salad": Food("Sabzavotli salat", "Овощной салат", 25, 1.2, 0.2, 4.5),
    "broccoli": Food("Brokkoli (bug'da)", "Брокколи (на пару)", 35, 2.8, 0.4, 7),
    "apple": Food("Olma", "Яблоко", 52, 0.3, 0.2, 14),
    "honey": Food("Asal", "Мёд", 304, 0.3, 0, 82),
    "raisins": Food("Mayiz", "Изюм", 299, 3, 0.5, 79),
    "dates": Food("Xurmo", "Финики", 282, 2.5, 0.4, 75),
}

Item = tuple[str, int]  # (food key, grams)


class MealTpl(NamedTuple):
    name_uz: str
    name_ru: str
    time_hint: str
    options: list[list[Item]]  # option[day % len] is the main meal; the next one is the alternative


class PlanTpl(NamedTuple):
    goal_slug: str
    title_uz: str
    title_ru: str
    description_uz: str
    description_ru: str
    target_kcal: int
    meals: list[MealTpl]


MASS_PLAN = PlanTpl(
    goal_slug="mass",
    title_uz="Massa uchun ovqatlanish (~5000 kkal)",
    title_ru="Питание для набора массы (~5000 ккал)",
    description_uz="Kuniga 6 mahal. Har kuni bir xil vaqtda ovqatlaning va 3–4 l suv iching.",
    description_ru="6 приёмов пищи в день. Ешьте в одно и то же время и пейте 3–4 л воды.",
    target_kcal=5000,
    meals=[
        MealTpl(
            "Nonushta",
            "Завтрак",
            "07:30",
            [
                [
                    ("oats", 150),
                    ("milk", 300),
                    ("banana", 150),
                    ("peanut_butter", 30),
                    ("eggs", 120),
                ],
                [
                    ("eggs", 200),
                    ("bread", 150),
                    ("cheese", 40),
                    ("salad", 150),
                    ("honey", 30),
                    ("milk", 200),
                ],
                [("buckwheat", 300), ("eggs", 180), ("milk", 300), ("bread", 80), ("walnuts", 15)],
            ],
        ),
        MealTpl(
            "Tushlikdan oldin",
            "Второй завтрак",
            "10:30",
            [
                [("cottage", 250), ("honey", 30), ("walnuts", 30), ("banana", 150)],
                [("yogurt", 250), ("oats", 60), ("raisins", 40), ("almonds", 30)],
                [("lavash", 120), ("chicken", 150), ("cheese", 30), ("salad", 100)],
            ],
        ),
        MealTpl(
            "Tushlik",
            "Обед",
            "13:30",
            [
                [("rice", 350), ("chicken", 250), ("salad", 200), ("olive_oil", 15), ("bread", 60)],
                [("pasta", 350), ("beef", 220), ("salad", 200), ("olive_oil", 10)],
                [("plov", 450), ("salad", 250), ("bread", 60)],
                [("buckwheat", 400), ("beef", 220), ("salad", 200), ("bread", 60)],
            ],
        ),
        MealTpl(
            "Mashg'ulotdan oldin",
            "Перед тренировкой",
            "16:30",
            [
                [("oats", 80), ("milk", 300), ("banana", 120), ("whey", 30)],
                [("bread", 90), ("peanut_butter", 30), ("banana", 150), ("milk", 300)],
                [("rice", 250), ("turkey", 150), ("apple", 150)],
            ],
        ),
        MealTpl(
            "Kechki ovqat",
            "Ужин",
            "19:30",
            [
                [("potato", 350), ("salmon", 200), ("broccoli", 200), ("bread", 80)],
                [("rice", 300), ("beef", 200), ("salad", 200), ("olive_oil", 10)],
                [("mung", 350), ("chicken", 220), ("salad", 200), ("bread", 80)],
                [("pasta", 350), ("tuna", 180), ("cheese", 30), ("salad", 150)],
            ],
        ),
        MealTpl(
            "Uyqudan oldin",
            "Перед сном",
            "22:00",
            [
                [("cottage", 250), ("almonds", 30), ("kefir", 250)],
                [("yogurt", 250), ("walnuts", 30), ("dates", 50)],
                [("kefir", 400), ("cottage", 200), ("honey", 20)],
            ],
        ),
    ],
)

CUT_PLAN = PlanTpl(
    goal_slug="loss",
    title_uz="Ozish uchun ovqatlanish (~1900 kkal)",
    title_ru="Питание для похудения (~1900 ккал)",
    description_uz="Kaloriya defitsiti, yuqori oqsil. Kechki ovqat uyqudan 3 soat oldin.",
    description_ru="Дефицит калорий, много белка. Ужин за 3 часа до сна.",
    target_kcal=1900,
    meals=[
        MealTpl(
            "Nonushta",
            "Завтрак",
            "08:00",
            [
                [("oats", 60), ("milk", 200), ("egg_whites", 150), ("apple", 120)],
                [("eggs", 120), ("bread", 50), ("salad", 200), ("cheese", 20)],
                [("cottage", 200), ("oats", 40), ("banana", 100)],
            ],
        ),
        MealTpl(
            "Tushlik",
            "Обед",
            "13:00",
            [
                [("chicken", 180), ("buckwheat", 200), ("salad", 250), ("olive_oil", 7)],
                [("turkey", 180), ("rice", 220), ("broccoli", 200)],
                [("beef", 150), ("potato", 300), ("salad", 250)],
                [("tuna", 150), ("mung", 250), ("salad", 250), ("olive_oil", 7)],
            ],
        ),
        MealTpl(
            "Tushdan keyin",
            "Полдник",
            "16:30",
            [
                [("yogurt", 200), ("almonds", 15)],
                [("kefir", 300), ("apple", 150), ("almonds", 15)],
                [("whey", 30), ("banana", 100), ("milk", 150)],
            ],
        ),
        MealTpl(
            "Kechki ovqat",
            "Ужин",
            "19:30",
            [
                [("salmon", 150), ("potato", 150), ("broccoli", 250), ("salad", 150)],
                [("chicken", 200), ("bread", 40), ("salad", 300), ("olive_oil", 7)],
                [("cottage", 250), ("bread", 40), ("salad", 200), ("walnuts", 10)],
            ],
        ),
    ],
)

PLANS = [MASS_PLAN, CUT_PLAN]


def item_macros(key: str, grams: int) -> tuple[int, int, int, int]:
    f = FOODS[key]
    k = grams / 100
    return round(f.kcal * k), round(f.protein * k), round(f.fat * k), round(f.carbs * k)
