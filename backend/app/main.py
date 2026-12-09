"""ASGI entrypoint: Mini App API, web admin, Telegram webhook and protected media."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.admin import install_admin
from app.api import health, media, webhook
from app.api.errors import install_error_handlers
from app.api.middleware import SecurityHeadersMiddleware
from app.api.v1.router import router as v1_router
from app.bot.factory import (
    attach_bot,
    build_dispatcher,
    make_error_reporter,
    setup_bot_profile,
    setup_webhook,
    sync_admin_commands,
)
from app.core.config import BotMode, Settings, get_settings
from app.core.context import AppContext
from app.core.logging import get_logger, setup_logging
from app.core.redis import build_redis
from app.services.admin import AdminService

log = get_logger("main")


def create_app(settings: Settings | None = None, ctx: AppContext | None = None) -> FastAPI:
    settings = settings or get_settings()
    setup_logging(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        context = ctx or AppContext.build(settings, build_redis(settings))
        app.state.ctx = context
        await _startup_hooks(app, context)
        log.info("api_started", env=settings.environment.value)
        try:
            yield
        finally:
            await _shutdown_hooks(app, context)
            if ctx is None:
                await context.close()
            log.info("api_stopped")

    app = FastAPI(
        title=f"{settings.app_name} API",
        version="0.2.0",
        lifespan=lifespan,
        docs_url=None if settings.is_prod else "/api/docs",
        redoc_url=None,
        openapi_url=None if settings.is_prod else "/api/openapi.json",
    )
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
        max_age=600,
    )
    install_error_handlers(app)
    app.include_router(health.router)
    app.include_router(v1_router)
    app.include_router(media.router)
    _mount_optional(app, settings)
    return app


def _mount_optional(app: FastAPI, settings: Settings) -> None:
    app.include_router(webhook.router)
    install_admin(app)


async def sync_superadmins(ctx: AppContext) -> None:
    """SUPERADMIN_IDS always win: (re)create them as active superadmins on every start."""
    if not ctx.settings.superadmin_ids:
        return
    try:
        async with ctx.db.session() as s:
            await AdminService(s, ctx.redis, ctx.settings).sync_superadmins()
            await s.commit()
    except Exception:
        log.exception("superadmin_sync_failed")


async def _startup_hooks(app: FastAPI, ctx: AppContext) -> None:
    await sync_superadmins(ctx)
    if ctx.bot is not None or ctx.bot_disabled:
        return
    try:
        await attach_bot(ctx)
    except Exception:
        log.exception("bot_attach_failed")  # API keeps serving; notifications are skipped
        return
    assert ctx.bot is not None
    ctx.dispatcher = build_dispatcher(ctx)
    app.state.error_reporter = make_error_reporter(ctx)
    if ctx.settings.bot_mode is BotMode.WEBHOOK:
        lock = await ctx.redis.set("fm:lock:bot_setup", "1", ex=60, nx=True)
        if lock:  # only one worker process talks to setWebhook/setMyCommands
            try:
                await setup_bot_profile(ctx.bot, ctx.settings)
                await sync_admin_commands(ctx)
                await setup_webhook(ctx.bot, ctx.settings)
            except Exception:
                log.exception("bot_setup_failed")


async def _shutdown_hooks(app: FastAPI, ctx: AppContext) -> None:
    await webhook.drain()
