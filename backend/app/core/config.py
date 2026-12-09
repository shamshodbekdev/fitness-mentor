"""Application settings loaded from environment variables and the project ``.env`` file."""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Environment(StrEnum):
    DEV = "dev"
    PROD = "prod"
    TEST = "test"


class BotMode(StrEnum):
    POLLING = "polling"
    WEBHOOK = "webhook"


class PaymentMode(StrEnum):
    DEMO = "demo"
    LIVE = "live"


class MediaAccel(StrEnum):
    NONE = "none"
    LITESPEED = "litespeed"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Fitness Mentor"
    environment: Environment = Environment.DEV
    log_level: str = "INFO"
    public_url: str = "http://localhost:5173"

    bot_token: SecretStr
    bot_mode: BotMode = BotMode.POLLING
    webhook_path_secret: SecretStr = SecretStr("dev-webhook-path")
    webhook_secret_token: SecretStr = SecretStr("dev-webhook-token")
    superadmin_ids_raw: str = Field(default="", alias="SUPERADMIN_IDS")
    admin_ids_raw: str = Field(default="", alias="ADMIN_IDS")  # legacy alias of SUPERADMIN_IDS
    admin_bootstrap_code: SecretStr | None = None
    error_chat_id: int | None = None

    database_url: str = "postgresql+asyncpg://localhost/fitness_mentor"
    db_pool_size: int = 10
    db_max_overflow: int = 5
    db_schema: str | None = None  # used by tests to isolate a run in its own schema
    redis_url: str = "redis://127.0.0.1:6381/0"

    media_root: Path = Path("/var/lib/fitness-mentor/media")
    media_accel: MediaAccel = MediaAccel.NONE

    jwt_secret: SecretStr
    jwt_ttl_seconds: int = 900
    init_data_max_age_seconds: int = 86_400
    admin_init_data_max_age_seconds: int = 3_600
    media_signing_key: SecretStr
    media_url_ttl_seconds: int = 900
    admin_session_secret: SecretStr

    api_host: str = "127.0.0.1"
    api_port: int = 8010

    payment_mode: PaymentMode = PaymentMode.DEMO

    @field_validator("error_chat_id", mode="before")
    @classmethod
    def _empty_to_none(cls, v: object) -> object:
        return None if v in ("", None) else v

    @property
    def superadmin_ids(self) -> list[int]:
        """Pinned superadmins (SUPERADMIN_IDS plus the legacy ADMIN_IDS), in declaration order."""
        ids: list[int] = []
        for raw in (self.superadmin_ids_raw, self.admin_ids_raw):
            for part in raw.replace(" ", "").split(","):
                if part.lstrip("-").isdigit() and int(part) not in ids:
                    ids.append(int(part))
        return ids

    @property
    def is_prod(self) -> bool:
        return self.environment is Environment.PROD

    @property
    def webhook_path(self) -> str:
        return f"/tg/webhook/{self.webhook_path_secret.get_secret_value()}"

    @property
    def webhook_url(self) -> str:
        return f"{self.public_url.rstrip('/')}{self.webhook_path}"

    @property
    def cors_origins(self) -> list[str]:
        return [self.public_url.rstrip("/")]


@lru_cache
def get_settings() -> Settings:
    return Settings()
