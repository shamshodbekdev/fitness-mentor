from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from app.i18n import t
from app.models.enums import BroadcastSegment

REASON_KEYS = ["adm.reason.1", "adm.reason.2", "adm.reason.3", "adm.reason.4"]


def panel_kb(lang: str, url: str) -> InlineKeyboardMarkup:
    button = InlineKeyboardButton(text=t(lang, "adm.btn.panel"), web_app=WebAppInfo(url=url))
    return InlineKeyboardMarkup(inline_keyboard=[[button]])


def menu_kb(lang: str, web_url: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardButton
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [b(text=t(lang, "adm.btn.stats"), callback_data="adm:stats")],
            [b(text=t(lang, "adm.btn.pending"), callback_data="adm:pending")],
            [b(text=t(lang, "adm.btn.broadcast"), callback_data="adm:bc")],
            [b(text=t(lang, "adm.btn.find"), callback_data="adm:find")],
            [b(text=t(lang, "adm.btn.web"), web_app=WebAppInfo(url=web_url))],
        ]
    )


def payment_kb(lang: str, payment_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, "adm.approve"), callback_data=f"pay:ok:{payment_id}"
                ),
                InlineKeyboardButton(
                    text=t(lang, "adm.reject"), callback_data=f"pay:no:{payment_id}"
                ),
            ]
        ]
    )


def reasons_kb(lang: str, payment_id: int) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=t(lang, k), callback_data=f"pay:rj:{payment_id}:{i}")]
        for i, k in enumerate(REASON_KEYS)
    ]
    rows.append(
        [
            InlineKeyboardButton(
                text=t(lang, "adm.reason.custom"), callback_data=f"pay:rc:{payment_id}"
            )
        ]
    )
    rows.append(
        [
            InlineKeyboardButton(
                text=t(lang, "adm.reason.back"), callback_data=f"pay:back:{payment_id}"
            )
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def user_kb(lang: str, user_id: int, *, paid: bool, banned: bool) -> InlineKeyboardMarkup:
    b = InlineKeyboardButton
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                b(text=t(lang, "adm.revoke"), callback_data=f"usr:revoke:{user_id}")
                if paid
                else b(text=t(lang, "adm.grant"), callback_data=f"usr:grant:{user_id}")
            ],
            [
                b(text=t(lang, "adm.unban"), callback_data=f"usr:unban:{user_id}")
                if banned
                else b(text=t(lang, "adm.ban"), callback_data=f"usr:ban:{user_id}")
            ],
        ]
    )


def skip_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, "adm.bc.skip"), callback_data="bc:skip")]
        ]
    )


def segment_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, f"adm.seg.{s.value}"), callback_data=f"bc:seg:{s.value}"
                )
            ]
            for s in BroadcastSegment
        ]
    )


def confirm_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=t(lang, "adm.bc.send"), callback_data="bc:send"),
                InlineKeyboardButton(text=t(lang, "adm.bc.cancel"), callback_data="bc:cancel"),
            ]
        ]
    )


def button_markup(text: str | None, url: str | None) -> InlineKeyboardMarkup | None:
    if not text or not url:
        return None
    if url.startswith("webapp:"):
        btn = InlineKeyboardButton(text=text, web_app=WebAppInfo(url=url[7:]))
    else:
        btn = InlineKeyboardButton(text=text, url=url)
    return InlineKeyboardMarkup(inline_keyboard=[[btn]])
