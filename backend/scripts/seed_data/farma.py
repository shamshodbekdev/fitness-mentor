"""Farma section skeleton. Intentionally contains NO substance names, dosages or protocols:
all real content is written by the trainer in the admin panel."""

from app.models.enums import FarmaSection, FarmaTier

SECTION_TITLES = {
    FarmaSection.MASS: ("Massa uchun kurs", "Курс на массу"),
    FarmaSection.LOSS: ("Ozish uchun kurs", "Курс на похудение"),
    FarmaSection.PKT: ("PKT (tiklanish)", "ПКТ (восстановление)"),
}
TIER_TITLES = {
    FarmaTier.PREMIUM: ("Premium", "Премиум"),
    FarmaTier.ECONOMY: ("Ekonom", "Эконом"),
}
PLACEHOLDER_UZ = "Bu bo'lim tarkibi murabbiy tomonidan tez orada qo'shiladi."
PLACEHOLDER_RU = "Содержание этого раздела скоро добавит тренер."
