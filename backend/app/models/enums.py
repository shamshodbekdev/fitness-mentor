from enum import StrEnum


class Lang(StrEnum):
    UZ = "uz"
    RU = "ru"


class Theme(StrEnum):
    SYSTEM = "system"
    LIGHT = "light"
    DARK = "dark"


class Sex(StrEnum):
    MALE = "male"
    FEMALE = "female"


class Activity(StrEnum):
    SEDENTARY = "sedentary"
    LIGHT = "light"
    MODERATE = "moderate"
    ACTIVE = "active"
    VERY_ACTIVE = "very_active"


class Experience(StrEnum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class GoalKind(StrEnum):
    PROGRAM = "program"
    FARMA = "farma"


class VideoStatus(StrEnum):
    PLACEHOLDER = "placeholder"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


class FarmaSection(StrEnum):
    MASS = "mass"
    LOSS = "loss"
    PKT = "pkt"


class FarmaTier(StrEnum):
    PREMIUM = "premium"
    ECONOMY = "economy"


class PaymentStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class PaymentProviderName(StrEnum):
    MANUAL_CARD = "manual_card"
    CLICK = "click"
    PAYME = "payme"


class GrantSource(StrEnum):
    PAYMENT = "payment"
    MANUAL = "manual"


class AdminRole(StrEnum):
    SUPERADMIN = "superadmin"
    ADMIN = "admin"
    MODERATOR = "moderator"


class BroadcastStatus(StrEnum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    RUNNING = "running"
    DONE = "done"
    CANCELLED = "cancelled"
    FAILED = "failed"


class BroadcastSegment(StrEnum):
    ALL = "all"
    PAID = "paid"
    UNPAID = "unpaid"
    LANG_UZ = "lang_uz"
    LANG_RU = "lang_ru"


class MediaKind(StrEnum):
    NONE = "none"
    PHOTO = "photo"
    VIDEO = "video"


class FunnelStep(StrEnum):
    START = "start"
    APP_OPEN = "app_open"
    PAYWALL = "paywall"
    RECEIPT = "receipt"
    PAID = "paid"
