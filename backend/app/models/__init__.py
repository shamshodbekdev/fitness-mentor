"""ORM models. Importing this package registers every table on ``Base.metadata``."""

from app.models.admin import AdminUser, AuditLog, Broadcast, FunnelEvent, Setting, SupportMessage
from app.models.base import Base
from app.models.content import (
    Day,
    Exercise,
    ExerciseProgress,
    FarmaCourse,
    Goal,
    Program,
    SupplementGuide,
    Video,
    Week,
)
from app.models.nutrition import Meal, MealItem, NutritionPlan, PlanDay
from app.models.payment import AccessGrant, Payment, PaymentReceipt
from app.models.user import Reminder, User, UserProfile, WeightLog

__all__ = [
    "AccessGrant",
    "AdminUser",
    "AuditLog",
    "Base",
    "Broadcast",
    "Day",
    "Exercise",
    "ExerciseProgress",
    "FarmaCourse",
    "FunnelEvent",
    "Goal",
    "Meal",
    "MealItem",
    "NutritionPlan",
    "Payment",
    "PaymentReceipt",
    "PlanDay",
    "Program",
    "Reminder",
    "Setting",
    "SupplementGuide",
    "SupportMessage",
    "User",
    "UserProfile",
    "Video",
    "Week",
    "WeightLog",
]
