"""Print a signed Telegram ``initData`` / launch hash for local testing and screenshots.

Never use in production. Example:
    python -m scripts.dev_init_data --tg-id 700000001 --name Aziz --lang uz --hash
"""

from __future__ import annotations

import argparse
import json
import time
from urllib.parse import quote

from app.core.config import get_settings
from app.core.security import sign_init_data


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tg-id", type=int, required=True)
    p.add_argument("--name", default="Demo")
    p.add_argument("--username", default=None)
    p.add_argument("--lang", default="uz", choices=["uz", "ru"])
    p.add_argument("--hash", action="store_true", help="print a full #tgWebApp… launch hash")
    p.add_argument("--dark", action="store_true")
    a = p.parse_args()
    user = {"id": a.tg_id, "first_name": a.name, "language_code": a.lang}
    if a.username:
        user["username"] = a.username
    data = sign_init_data(
        {"auth_date": str(int(time.time())), "query_id": "dev", "user": json.dumps(user)},
        get_settings().bot_token.get_secret_value(),
    )
    if not a.hash:
        print(data)
        return
    theme = (
        {"bg_color": "#0b0d10", "text_color": "#f4f6f8", "button_color": "#c6ff3d"}
        if a.dark
        else {"bg_color": "#ffffff", "text_color": "#0b0d10", "button_color": "#c6ff3d"}
    )
    print(
        "#tgWebAppData="
        + quote(data, safe="")
        + "&tgWebAppVersion=8.0&tgWebAppPlatform=web&tgWebAppThemeParams="
        + quote(json.dumps(theme), safe="")
    )


if __name__ == "__main__":
    main()
