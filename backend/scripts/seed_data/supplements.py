"""Generic, widely accepted sports supplement guidance (no prescription substances)."""

from typing import NamedTuple


class Supp(NamedTuple):
    slug: str
    icon: str
    title_uz: str
    title_ru: str
    what_uz: str
    what_ru: str
    when_uz: str
    when_ru: str
    dose_uz: str
    dose_ru: str
    notes_uz: str
    notes_ru: str


SUPPLEMENTS = [
    Supp(
        "whey",
        "🥛",
        "Zardob oqsili (whey protein)",
        "Сывороточный протеин",
        "Tez hazm bo'ladigan sut oqsili. Kunlik oqsil me'yoriga yetishni osonlashtiradi.",
        "Быстроусвояемый молочный белок. Помогает добрать дневную норму белка.",
        "Mashg'ulotdan keyin yoki ovqatlar orasida.",
        "После тренировки или между приёмами пищи.",
        "Bir porsiya: 25–30 g. Ovqat o'rnini bosmaydi, faqat to'ldiradi.",
        "Порция: 25–30 г. Не заменяет еду, а дополняет рацион.",
        "Laktoza ko'tara olmasangiz, izolyat tanlang.",
        "При непереносимости лактозы выбирайте изолят.",
    ),
    Supp(
        "creatine",
        "⚡",
        "Kreatin monogidrat",
        "Креатин моногидрат",
        "Eng ko'p o'rganilgan qo'shimcha. Kuch va qisqa portlovchi ish samaradorligini oshiradi.",
        "Самая изученная добавка. Повышает силу и эффективность коротких взрывных нагрузок.",
        "Har kuni, istalgan vaqtda. Muntazamlik vaqtdan muhimroq.",
        "Ежедневно, в любое время. Регулярность важнее времени приёма.",
        "Kuniga 3–5 g. «Yuklama» fazasi shart emas.",
        "3–5 г в день. Фаза «загрузки» не обязательна.",
        "Yetarli suv iching. Buyrak kasalliklari bo'lsa, shifokor bilan maslahatlashing.",
        "Пейте достаточно воды. При заболеваниях почек проконсультируйтесь с врачом.",
    ),
    Supp(
        "caffeine",
        "☕",
        "Kofein (mashg'ulot oldidan)",
        "Кофеин (перед тренировкой)",
        "Diqqat va chidamlilikni oshiradi, charchoq hissini kamaytiradi.",
        "Повышает концентрацию и выносливость, снижает ощущение усталости.",
        "Mashg'ulotdan 30–45 daqiqa oldin. Soat 16:00 dan keyin ichmang.",
        "За 30–45 минут до тренировки. Не принимайте после 16:00.",
        "Bir martada 100–200 mg (1–2 chashka qahva). Kuniga 400 mg dan oshirmang.",
        "100–200 мг за раз (1–2 чашки кофе). Не более 400 мг в сутки.",
        "Yurak yoki bosim muammolari bo'lsa, ishlatmang.",
        "Не используйте при проблемах с сердцем или давлением.",
    ),
    Supp(
        "omega3",
        "🐟",
        "Omega-3 (baliq moyi)",
        "Омега-3 (рыбий жир)",
        "Yurak, bo'g'imlar va umumiy sog'liq uchun foydali yog' kislotalari.",
        "Полезные жирные кислоты для сердца, суставов и общего здоровья.",
        "Ovqat bilan birga.",
        "Во время еды.",
        "Kuniga 1–2 g EPA+DHA (yorliqqa qarang).",
        "1–2 г EPA+DHA в день (смотрите этикетку).",
        "Haftada 2 marta yog'li baliq yesangiz, ehtiyoj kamayadi.",
        "Если едите жирную рыбу 2 раза в неделю, потребность ниже.",
    ),
    Supp(
        "vitamin_d",
        "☀️",
        "D3 vitamini",
        "Витамин D3",
        "Suyaklar, immunitet va mushak faoliyati uchun muhim. Qishda ko'pincha yetishmaydi.",
        "Важен для костей, иммунитета и работы мышц. Зимой часто не хватает.",
        "Ertalab, yog'li ovqat bilan.",
        "Утром, с пищей, содержащей жиры.",
        "Odatda kuniga 1000–2000 XB. Aniq dozani tahlil asosida shifokor belgilaydi.",
        "Обычно 1000–2000 МЕ в день. Точную дозу определяет врач по анализам.",
        "Yuqori dozalarni nazoratsiz qabul qilmang.",
        "Не принимайте высокие дозы без контроля.",
    ),
    Supp(
        "multivitamin",
        "💊",
        "Multivitamin",
        "Мультивитамины",
        "Ratsiondagi kichik bo'shliqlarni to'ldirish uchun «sug'urta».",
        "«Страховка» для восполнения небольших пробелов в рационе.",
        "Nonushta bilan.",
        "Во время завтрака.",
        "Yorliqdagi dozaga amal qiling.",
        "Следуйте дозировке на этикетке.",
        "To'g'ri ovqatlanish o'rnini bosmaydi.",
        "Не заменяет полноценное питание.",
    ),
    Supp(
        "electrolytes",
        "💧",
        "Elektrolitlar",
        "Электролиты",
        "Natriy, kaliy va magniy: ko'p terlashda suv-tuz balansini tiklaydi.",
        "Натрий, калий и магний: восстанавливают водно-солевой баланс при сильном потоотделении.",
        "Uzoq yoki issiq havodagi mashg'ulot paytida.",
        "Во время длительных тренировок или в жару.",
        "Yorliqqa ko'ra, 500–750 ml suvga.",
        "По этикетке, на 500–750 мл воды.",
        "Oddiy mashg'ulotlarda suv yetarli.",
        "Для обычных тренировок достаточно воды.",
    ),
]
