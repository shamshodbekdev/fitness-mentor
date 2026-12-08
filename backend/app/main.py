"""ASGI entrypoint: Mini App API, web admin, Telegram webhook and protected media."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import health, media
from app.api.errors import install_error_handlers
from app.api.middleware import SecurityHeadersMiddleware
from app.api.v1.router import router as v1_router
from app.core.config import Settings, get_settings
from app.core.context import AppContext
from app.core.logging import get_logger, setup_logging
from app.core.redis import build_redis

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
        version="0.1.0",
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
    """Hook for routers that depend on optional subsystems (bot webhook, admin panel)."""


async def _startup_hooks(app: FastAPI, ctx: AppContext) -> None:
    return None


async def _shutdown_hooks(app: FastAPI, ctx: AppContext) -> None:
    return None
