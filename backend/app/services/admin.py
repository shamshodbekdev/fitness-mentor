"""Admin accounts: web login (bcrypt + optional TOTP), bot bootstrap, roles and user moderation."""

from __future__ import annotations

import hmac
from dataclasses import dataclass

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.security import hash_password, verify_password, verify_totp
from app.models import AdminUser, User
from app.models.enums import AdminRole, GrantSource
from app.repositories.admin import AdminRepository, AuditRepository
from app.repositories.settings import SettingsRepository
from app.repositories.users import UserRepository
from app.services.access import AccessService
from app.services.errors import Forbidden, NotFound, RateLimited
from app.services.rate_limit import RateLimiter

ROLE_RANK = {AdminRole.MODERATOR: 1, AdminRole.ADMIN: 2, AdminRole.SUPERADMIN: 3}
BOOTSTRAP_FLAG = "admin_bootstrap_used"


def has_role(admin: AdminUser, minimum: AdminRole) -> bool:
    return admin.is_active and ROLE_RANK[admin.role] >= ROLE_RANK[minimum]


@dataclass(slots=True)
class LoginResult:
    admin: AdminUser | None
    needs_totp: bool = False


class AdminService:
    def __init__(self, session: AsyncSession, redis: Redis | None, settings: Settings) -> None:
        self.session = session
        self.redis = redis
        self.settings = settings
        self.repo = AdminRepository(session)
        self.audit = AuditRepository(session)
        self.users = UserRepository(session)

    # --- bot admins ------------------------------------------------------------------------

    async def admin_for_tg(self, tg_id: int, first_name: str = "") -> AdminUser | None:
        admin = await self.repo.by_tg_id(tg_id)
        if admin is None and tg_id in self.settings.admin_ids:
            admin = await self.repo.add(
                AdminUser(role=AdminRole.SUPERADMIN, tg_id=tg_id, display_name=first_name)
            )
        return admin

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
