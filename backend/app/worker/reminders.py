"""Workout reminders: users opt in from the Mini App and pick a local time and weekdays."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError

from app.bot.keyboards.common import webapp_kb
from app.core.context import AppContext
from app.core.logging import get_logger
from app.i18n import t
from app.models import Reminder
from app.repositories.users import ReminderRepository, UserRepository

log = get_logger("worker.reminders")


def is_due(r: Reminder, now_utc: datetime) -> bool:
    local = now_utc.astimezone(ZoneInfo(r.tz))
    if not r.days_mask & (1 << local.weekday()):
        return False
    if r.last_sent_on == local.date():
        return False
    minutes_now = local.hour * 60 + local.minute
    minutes_target = r.time_local.hour * 60 + r.time_local.minute
    # 10-minute grace window so a short worker restart does not skip the reminder.
    return 0 <= minutes_now - minutes_target < 10


async def send_reminders(ctx: AppContext, now_utc: datetime) -> int:
    bot = ctx.bot
    assert bot is not None
    sent = 0
    async with ctx.db.session() as s:
        repo = ReminderRepository(s)
        for reminder, user in await repo.due_candidates():
            if not is_due(reminder, now_utc):
                continue
            local_date = now_utc.astimezone(ZoneInfo(reminder.tz)).date()
            lang = user.lang.value
            try:
                await bot.send_message(
                    user.tg_id,
                    t(lang, "reminder.text"),
                    reply_markup=webapp_kb(lang, ctx.settings.public_url, "reminder.button"),
                )
                sent += 1
            except TelegramForbiddenError:
                await UserRepository(s).set_blocked(user.tg_id, True)
            except TelegramBadRequest as exc:
                log.warning("reminder_failed", user=user.id, error=str(exc))
            await repo.mark_sent(user.id, local_date)
        await s.commit()
    return sent
