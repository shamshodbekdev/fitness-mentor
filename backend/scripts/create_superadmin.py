"""Create or reset a web admin account (password stored as a bcrypt hash only).

python -m scripts.create_superadmin --username shamshodbek            # generates a password
python -m scripts.create_superadmin --username alice --role admin --password-stdin
"""

from __future__ import annotations

import argparse
import asyncio
import secrets
import string
import sys

from app.core.config import get_settings
from app.core.db import Database
from app.models.enums import AdminRole
from app.services.admin import AdminService


def generate_password(length: int = 20) -> str:
    alphabet = string.ascii_letters + string.digits + "-_.!@#%"
    while True:
        pw = "".join(secrets.choice(alphabet) for _ in range(length))
        if (
            any(c.isdigit() for c in pw)
            and any(c.isupper() for c in pw)
            and any(c.islower() for c in pw)
        ):
            return pw


async def run(username: str, role: AdminRole, password: str) -> None:
    db = Database(get_settings())
    try:
        async with db.session() as session:
            admin = await AdminService(session, None, get_settings()).create_or_reset_web_admin(
                username, password, role
            )
            await session.commit()
            print(f"Admin '{admin.username}' ({admin.role.value}) saved.")
    finally:
        await db.dispose()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--username", required=True)
    p.add_argument("--role", default="superadmin", choices=[r.value for r in AdminRole])
    p.add_argument("--password-stdin", action="store_true", help="read the password from stdin")
    a = p.parse_args()
    if a.password_stdin:
        password = sys.stdin.readline().rstrip("\n")
        if len(password) < 12:
            sys.exit("password must be at least 12 characters")
        generated = False
    else:
        password, generated = generate_password(), True
    asyncio.run(run(a.username.strip(), AdminRole(a.role), password))
    if generated:
        print(f"Generated password (shown once): {password}")


if __name__ == "__main__":
    main()
