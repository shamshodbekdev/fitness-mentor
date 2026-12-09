"""Admin accounts: web login (bcrypt + optional TOTP), bot bootstrap, roles and user moderation."""

from __future__ import annotations

import hmac
from dataclasses import dataclass

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.logging import get_logger
from app.core.names import clip
from app.core.security import (
    InitDataError,
    hash_password,
    validate_init_data,
    verify_password,
    verify_totp,
)
from app.models import AdminUser, User
from app.models.enums import AdminRole, GrantSource
from app.repositories.admin import AdminRepository, AuditRepository
from app.repositories.settings import SettingsRepository
from app.repositories.users import UserRepository
from app.services.access import AccessService
from app.services.errors import Forbidden, Invalid, NotFound, RateLimited
from app.services.rate_limit import RateLimiter

ROLE_RANK = {AdminRole.MODERATOR: 1, AdminRole.ADMIN: 2, AdminRole.SUPERADMIN: 3}
BOOTSTRAP_FLAG = "admin_bootstrap_used"
INIT_DATA_SEEN = "fm:adm:tginit:"
log = get_logger("admin")


def has_role(admin: AdminUser, minimum: AdminRole) -> bool:
    return admin.is_active and ROLE_RANK[admin.role] >= ROLE_RANK[minimum]


@dataclass(slots=True)
class LoginResult:
    admin: AdminUser | None
    needs_totp: bool = False


class WebAppLoginDenied(Forbidden):
    """Telegram WebApp login refused; ``reason`` is for logs and tests, never shown to users."""

    def __init__(self, reason: str) -> None:
        super().__init__("webapp_login_denied")
        self.reason = reason


class AdminService:
    def __init__(self, session: AsyncSession, redis: Redis | None, settings: Settings) -> None:
        self.session = session
        self.redis = redis
        self.settings = settings
        self.repo = AdminRepository(session)
        self.audit = AuditRepository(session)
        self.users = UserRepository(session)

    # --- bot admins ------------------------------------------------------------------------

    def is_pinned(self, admin: AdminUser) -> bool:
        """SUPERADMIN_IDS always win: these admins cannot be demoted or deactivated."""
        return admin.tg_id is not None and admin.tg_id in self.settings.superadmin_ids

    async def sync_superadmins(self) -> list[AdminUser]:
        admins = [await self.repo.upsert_superadmin(i) for i in self.settings.superadmin_ids]
        await self.session.flush()
        return admins

    async def admin_for_tg(self, tg_id: int, first_name: str = "") -> AdminUser | None:
        admin = await self.repo.by_tg_id(tg_id)
        pinned = tg_id in self.settings.superadmin_ids
        if pinned and (admin is None or admin.role is not AdminRole.SUPERADMIN):
            admin = await self.repo.upsert_superadmin(tg_id)
        if admin is not None and first_name and admin.display_name in ("", str(tg_id)):
            admin.display_name = clip(first_name, 128)
        return admin

    def check_change(self, target: AdminUser, *, role: AdminRole, active: bool) -> None:
        if self.is_pinned(target) and (role is not AdminRole.SUPERADMIN or not active):
            raise Invalid("superadmin_pinned")

    async def webapp_login(self, raw: str, ip: str, user_agent: str) -> AdminUser:
        """Log an admin in with Telegram WebApp ``initData`` (Telegram identity is the factor).

        Order matters: the signature is checked first, then the hash is burned (one-time use
        within its validity window) before the admin lookup, so a replay never gets further.
        """
        if self.redis is not None and not await RateLimiter(self.redis).hit(
            f"tglogin:ip:{ip}", 20, 900
        ):
            raise RateLimited()
        max_age = self.settings.admin_init_data_max_age_seconds
        try:
            data = validate_init_data(
                raw, self.settings.bot_token.get_secret_value(), max_age_seconds=max_age
            )
        except InitDataError as exc:
            log.info("webapp_login_invalid", reason=str(exc), ip=ip)
            raise WebAppLoginDenied("invalid") from exc
        tg_id = data.user.id
        meta = {"telegram_id": tg_id, "user_agent": user_agent[:256]}
        if self.redis is not None:
            fresh = await self.redis.set(f"{INIT_DATA_SEEN}{data.hash}", tg_id, ex=max_age, nx=True)
            if not fresh:
                await self._audit_denied(meta, "replay", ip)
                raise WebAppLoginDenied("replay")
        admin = await self.admin_for_tg(tg_id, data.user.first_name)
        if admin is None or not admin.is_active:
            await self._audit_denied(meta, "not_admin", ip)
            raise WebAppLoginDenied("not_admin")
        await self.repo.touch_login(admin.id)
        await self.audit.add(
            admin_id=admin.id,
            action="admin.login_webapp",
            entity="admin",
            entity_id=admin.id,
            data=meta,
            channel="webapp",
            ip=ip,
        )
        return admin

    async def _audit_denied(self, meta: dict[str, object], reason: str, ip: str) -> None:
        await self.audit.add(
            admin_id=None,
            action="admin.login_webapp_denied",
            entity="admin",
            data={**meta, "reason": reason},
            channel="webapp",
            ip=ip,
        )

    async def redeem_bootstrap(self, tg_id: int, display_name: str, code: str) -> AdminUser:
        if self.redis is not None and not await RateLimiter(self.redis).hit(
            f"bootstrap:{tg_id}", 5, 3600
        ):
            raise RateLimited()
        configured = self.settings.admin_bootstrap_code
        settings_repo = SettingsRepository(self.session)
        used = (await settings_repo.get_all()).get(BOOTSTRAP_FLAG)
        if (
            configured is None
            or used
            or not code
            or not hmac.compare_digest(code.strip(), configured.get_secret_value())
        ):
            raise Forbidden("bootstrap_invalid")
        admin = await self.repo.by_tg_id(tg_id)
        if admin is None:
            admin = await self.repo.add(
                AdminUser(role=AdminRole.SUPERADMIN, tg_id=tg_id, display_name=display_name)
            )
        else:
            admin.role = AdminRole.SUPERADMIN
        await settings_repo.upsert(BOOTSTRAP_FLAG, True)
        await self.audit.add(
            admin_id=admin.id,
            action="admin.bootstrap",
            entity="admin",
            entity_id=admin.id,
            channel="bot",
        )
        return admin

    async def error_chat_id(self) -> int | None:
        if self.settings.error_chat_id:
            return self.settings.error_chat_id
        if self.settings.superadmin_ids:
            return self.settings.superadmin_ids[0]
        for admin in await self.repo.bot_admins():
            if admin.role is AdminRole.SUPERADMIN:
                return admin.tg_id
        return None

    # --- web admins ------------------------------------------------------------------------

    async def create_or_reset_web_admin(
        self, username: str, password: str, role: AdminRole = AdminRole.SUPERADMIN
    ) -> AdminUser:
        admin = await self.repo.by_username(username)
        if admin is None:
            admin = await self.repo.add(
                AdminUser(username=username, role=role, display_name=username)
            )
        admin.password_hash = hash_password(password)
        admin.role = role
        admin.is_active = True
        await self.session.flush()
        return admin

    async def login(self, username: str, password: str, totp: str | None, ip: str) -> LoginResult:
        if self.redis is not None:
            limiter = RateLimiter(self.redis)
            if not await limiter.hit(f"login:ip:{ip}", 10, 900) or not await limiter.hit(
                f"login:user:{username.lower()}", 8, 900
            ):
                raise RateLimited()
        admin = await self.repo.by_username(username)
        # Always run bcrypt to keep timing uniform for unknown users.
        stored = admin.password_hash if admin and admin.password_hash else _DUMMY_HASH
        ok = verify_password(password, stored)
        if not admin or not ok or not admin.is_active or not admin.password_hash:
            await self.audit.add(
                admin_id=None,
                action="admin.login_failed",
                entity="admin",
                data={"username": username[:64]},
                ip=ip,
            )
            return LoginResult(None)
        if admin.totp_secret:
            if not totp:
                return LoginResult(None, needs_totp=True)
            if not verify_totp(admin.totp_secret, totp):
                await self.audit.add(
                    admin_id=admin.id, action="admin.totp_failed", entity="admin", ip=ip
                )
                return LoginResult(None, needs_totp=True)
        await self.repo.touch_login(admin.id)
        await self.audit.add(admin_id=admin.id, action="admin.login", entity="admin", ip=ip)
        return LoginResult(admin)

    # --- moderation ------------------------------------------------------------------------

    async def _user(self, user_id: int) -> User:
        user = await self.users.get(user_id)
        if user is None:
            raise NotFound("user_not_found")
        return user

    async def set_banned(
        self, admin: AdminUser, user_id: int, banned: bool, channel: str, ip: str | None = None
    ) -> User:
        user = await self._user(user_id)
        user.is_banned = banned
        await self.audit.add(
            admin_id=admin.id,
            action="user.ban" if banned else "user.unban",
            entity="user",
            entity_id=user.id,
            channel=channel,
            ip=ip,
        )
        return user

    async def set_access(
        self, admin: AdminUser, user_id: int, grant: bool, channel: str, ip: str | None = None
    ) -> User:
        user = await self._user(user_id)
        access = AccessService(self.session, self.redis)
        if grant:
            await access.grant(user.id, GrantSource.MANUAL, admin_id=admin.id)
        else:
            await access.revoke(user.id, f"revoked by admin #{admin.id}")
        await self.audit.add(
            admin_id=admin.id,
            action="access.grant" if grant else "access.revoke",
            entity="user",
            entity_id=user.id,
            channel=channel,
            ip=ip,
        )
        return user


_DUMMY_HASH = hash_password("timing-equaliser-not-a-real-password")
