"""arq worker: broadcasts, scheduled broadcasts and workout reminders.

Run: ``arq app.worker.main.WorkerSettings``
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, ClassVar

from arq import cron
from arq.connections import RedisSettings

from app.bot.factory import attach_bot
from app.core.config import get_settings
from app.core.context import AppContext
from app.core.logging import get_logger, setup_logging
from app.core.redis import build_redis
from app.repositories.admin import BroadcastRepository
from app.worker.broadcast import run_broadcast as _run_broadcast
from app.worker.reminders import send_reminders

log = get_logger("worker")
JobCtx = dict[str, Any]


async def startup(job_ctx: JobCtx) -> None:
    settings = get_settings()
    setup_logging(settings)
    app_ctx = AppContext.build(settings, build_redis(settings))
    await attach_bot(app_ctx)
    job_ctx["app"] = app_ctx
    log.info("worker_started")


async def shutdown(job_ctx: JobCtx) -> None:
    app_ctx: AppContext | None = job_ctx.get("app")
    if app_ctx is not None:
        await app_ctx.close()


async def run_broadcast(job_ctx: JobCtx, broadcast_id: int) -> dict[str, int]:
    return await _run_broadcast(job_ctx["app"], broadcast_id)


async def dispatch_scheduled(job_ctx: JobCtx) -> int:
    app_ctx: AppContext = job_ctx["app"]
    async with app_ctx.db.session() as s:
        due = await BroadcastRepository(s).due_scheduled(datetime.now(UTC))
        ids = [b.id for b in due]
    for bid in ids:
        await app_ctx.enqueue("run_broadcast", bid, job_id=f"broadcast:{bid}")
    return len(ids)


async def reminders_tick(job_ctx: JobCtx) -> int:
    return await send_reminders(job_ctx["app"], datetime.now(UTC))


class WorkerSettings:
    functions: ClassVar[list[Any]] = [run_broadcast]
    cron_jobs: ClassVar[list[Any]] = [
        cron(reminders_tick, second=5, run_at_startup=False),  # type: ignore[arg-type]
        cron(dispatch_scheduled, second=35, run_at_startup=True),  # type: ignore[arg-type]
    ]
    on_startup = startup
    on_shutdown = shutdown
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
    max_jobs = 4
    job_timeout = 60 * 60 * 3  # large broadcasts
    keep_result = 3600
    allow_abort_jobs = True
