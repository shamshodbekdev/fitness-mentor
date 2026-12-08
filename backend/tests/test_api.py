from typing import Any

import httpx

from app.core.config import Settings
from tests.conftest import init_data_for


async def test_health(client: httpx.AsyncClient) -> None:
    r = await client.get("/api/health")
    assert r.status_code == 200 and r.json()["db"] == "ok"
    assert r.headers["x-content-type-options"] == "nosniff"


async def test_auth_rejects_bad_and_stale_init_data(
    client: httpx.AsyncClient, settings: Settings
) -> None:
    good = init_data_for(settings, 5_000_001)
    r = await client.post("/api/v1/auth/telegram", json={"init_data": good.replace("Test", "Evil")})
    assert r.status_code == 401 and r.json()["error"] == "init_data_invalid"
    stale = init_data_for(settings, 5_000_001, auth_date=1_000_000_000)
    assert (
        await client.post("/api/v1/auth/telegram", json={"init_data": stale})
    ).status_code == 401
    assert (await client.post("/api/v1/auth/telegram", json={"init_data": "x"})).status_code == 422


async def test_requires_bearer_token(client: httpx.AsyncClient) -> None:
    assert (await client.get("/api/v1/me")).status_code == 401
    r = await client.get("/api/v1/me", headers={"Authorization": "Bearer nope"})
    assert r.json()["error"] == "token_invalid"


async def test_me_and_preferences(client: httpx.AsyncClient, auth: dict[str, Any]) -> None:
    me = (await client.get("/api/v1/me", headers=auth["headers"])).json()
    assert (
        me["has_access"] is False and me["onboarded"] is False and me["bot_username"] == "test_bot"
    )
    r = await client.patch(
        "/api/v1/me", headers=auth["headers"], json={"lang": "ru", "theme": "dark"}
    )
    assert r.json()["lang"] == "ru" and r.json()["theme"] == "dark"
    goals = (await client.get("/api/v1/goals", headers=auth["headers"])).json()
    assert goals[0]["title"] == "Набор массы"


async def test_free_user_program_gating(client: httpx.AsyncClient, auth: dict[str, Any]) -> None:
    h = auth["headers"]
    prog = (await client.get("/api/v1/programs/mass", headers=h)).json()
    assert [w["open"] for w in prog["weeks"]] == [True, False, False, False]
    day = (await client.get("/api/v1/programs/mass/weeks/1/days/1", headers=h)).json()
    first, second = day["exercises"][0], day["exercises"][1]
    assert first["state"] == "current" and first["is_free"]
    assert second["lock"] == "paywall"
    assert (await client.get(f"/api/v1/exercises/{second['id']}", headers=h)).json()[
        "error"
    ] == "paywall"
    r = await client.post(f"/api/v1/exercises/{second['id']}/complete", headers=h)
    assert r.status_code == 403
    done = (await client.post(f"/api/v1/exercises/{first['id']}/complete", headers=h)).json()
    assert done["state"] == "done" and done["day_complete"] is False
    assert (await client.get("/api/v1/programs/mass/weeks/2/days/1", headers=h)).json()[
        "open"
    ] is False
    assert (await client.get("/api/v1/programs/mass/weeks/9", headers=h)).status_code == 404
    assert (await client.get("/api/v1/programs/farma", headers=h)).status_code == 404


async def test_watch_progress_completes_at_90_percent(
    client: httpx.AsyncClient, auth: dict[str, Any]
) -> None:
    h = auth["headers"]
    day = (await client.get("/api/v1/programs/loss/weeks/1/days/1", headers=h)).json()
    ex = day["exercises"][0]["id"]
    r = (
        await client.post(f"/api/v1/exercises/{ex}/progress", headers=h, json={"watched_pct": 50})
    ).json()
    assert r["state"] == "current"
    r = (
        await client.post(f"/api/v1/exercises/{ex}/progress", headers=h, json={"watched_pct": 92})
    ).json()
    assert r["state"] == "done"
    detail = (await client.get(f"/api/v1/exercises/{ex}", headers=h)).json()
    assert (
        detail["watched_pct"] == 92 and detail["next_id"] is not None and detail["prev_id"] is None
    )


async def test_content_endpoints_for_free_user(
    client: httpx.AsyncClient, auth: dict[str, Any]
) -> None:
    h = auth["headers"]
    n = (await client.get("/api/v1/nutrition/mass", headers=h)).json()
    assert n["locked"] is True and len(n["days"]) == 1 and n["days"][0]["meals"][0]["alternatives"]
    assert (await client.get("/api/v1/nutrition/mass/shopping-list", headers=h)).json()[
        "locked"
    ] is True
    assert len((await client.get("/api/v1/supplements", headers=h)).json()) == 7
    farma = (await client.get("/api/v1/farma", headers=h)).json()
    assert farma["locked"] and all(t["body"] is None for s in farma["sections"] for t in s["tiers"])
    detail = (await client.get("/api/v1/goals/mass", headers=h)).json()
    assert {s["key"]: s["locked"] for s in detail["sections"]} == {
        "workout": False,
        "nutrition": True,
        "supplements": False,
    }
    assert (await client.get("/api/v1/goals/nope", headers=h)).status_code == 404
    assert (await client.get("/api/v1/nutrition/nope", headers=h)).status_code == 404


async def test_profile_weight_and_reminders(
    client: httpx.AsyncClient, auth: dict[str, Any]
) -> None:
    h = auth["headers"]
    body = {
        "goal": "loss",
        "sex": "female",
        "age": 30,
        "height_cm": 165,
        "weight_kg": 62,
        "activity": "light",
        "experience": "beginner",
    }
    p = (await client.put("/api/v1/me/profile", headers=h, json=body)).json()
    assert p["target_kcal"] and p["protein_g"] == round(62 * 2.2)
    assert (
        await client.put("/api/v1/me/profile", headers=h, json={**body, "age": 5})
    ).status_code == 422
    assert (await client.get("/api/v1/me", headers=h)).json()["onboarded"] is True
    logs = (await client.get("/api/v1/me/weight-logs", headers=h)).json()
    assert len(logs) == 1 and logs[0]["weight_kg"] == 62
    w = (
        await client.post(
            "/api/v1/me/weight-logs", headers=h, json={"weight_kg": 61.4, "logged_on": "2026-01-01"}
        )
    ).json()
    assert (await client.delete(f"/api/v1/me/weight-logs/{w['id']}", headers=h)).status_code == 204
    assert (await client.delete(f"/api/v1/me/weight-logs/{w['id']}", headers=h)).status_code == 404
    assert (await client.get("/api/v1/me/reminders", headers=h)).json()["enabled"] is False
    r = await client.put(
        "/api/v1/me/reminders", headers=h, json={"enabled": True, "time": "07:30", "days_mask": 31}
    )
    assert r.json() == {"enabled": True, "time": "07:30", "days_mask": 31}
    assert (
        await client.put("/api/v1/me/reminders", headers=h, json={"enabled": True, "time": "25:00"})
    ).status_code == 422
    stats = (await client.get("/api/v1/me/stats", headers=h)).json()
    assert set(stats["goals"]) == {"mass", "loss"}


async def test_paywall_checkout_and_events(client: httpx.AsyncClient, auth: dict[str, Any]) -> None:
    h = auth["headers"]
    pw = (await client.get("/api/v1/paywall", headers=h)).json()
    assert pw == {
        "price": 220000,
        "old_price": None,
        "currency": "UZS",
        "has_access": False,
        "demo": True,
    }
    co = (await client.get("/api/v1/payments/checkout", headers=h)).json()
    assert co["receipt_link"] == "https://t.me/test_bot?start=receipt" and len(co["cards"]) >= 1
    assert (await client.get("/api/v1/payments/status", headers=h)).json() is None
    assert (
        await client.post("/api/v1/events", headers=h, json={"step": "app_open"})
    ).status_code == 204
    assert (
        await client.post("/api/v1/events", headers=h, json={"step": "paid"})
    ).status_code == 422


async def test_banned_user_is_blocked(
    client: httpx.AsyncClient, auth: dict[str, Any], session: Any
) -> None:
    from app.models import User

    user = await session.get(User, auth["user_id"])
    user.is_banned = True
    await session.commit()
    r = await client.get("/api/v1/me", headers=auth["headers"])
    assert r.status_code == 403 and r.json()["error"] == "banned"


async def test_webhook_requires_both_secrets(client: httpx.AsyncClient, settings: Settings) -> None:
    path = settings.webhook_path
    assert (await client.post("/tg/webhook/wrong", json={})).status_code == 404
    assert (await client.post(path, json={})).status_code == 404
    r = await client.post(path, json={}, headers={"X-Telegram-Bot-Api-Secret-Token": "nope"})
    assert r.status_code == 404
    r = await client.post(
        path,
        json={},
        headers={
            "X-Telegram-Bot-Api-Secret-Token": settings.webhook_secret_token.get_secret_value()
        },
    )
    assert r.status_code == 503  # bot disabled in tests, but the secrets were accepted
