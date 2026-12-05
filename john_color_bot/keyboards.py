"""Inline keyboards and URL helpers."""

from __future__ import annotations

from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from colors import all_slugs, label_for, popular_slugs

# --- callback data prefixes / constants ---
CB_MENU = "menu"
CB_CANCEL = "cancel"
CB_OPTION_PREFIX = "opt:"
CB_COLOR_PREFIX = "color:"
CB_SHOW_ALL = "colors:all"

# Every main menu entry leads into the same "pick a color -> shop" flow.
MAIN_OPTIONS: dict[str, str] = {
    "api-reset": "Api Reset",
    "withdrawal": "Withdrawal",
    "migration": "Migration",
    "staking-issues": "Staking Issues",
    "Claim rewards/bonuses": "Claim rewards/bonuses",
}


def _chunk(items: list[InlineKeyboardButton], per_row: int) -> list[list[InlineKeyboardButton]]:
    return [items[i : i + per_row] for i in range(0, len(items), per_row)]


def add_url_param(base_url: str, **params: str) -> str:
    """Return base_url with the given query params added/replaced."""
    parts = urlparse(base_url)
    query = [(k, v) for k, v in parse_qsl(parts.query) if k not in params]
    query.extend(params.items())
    return urlunparse(parts._replace(query=urlencode(query)))


def main_menu_keyboard() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(label, callback_data=f"{CB_OPTION_PREFIX}{slug}")]
        for slug, label in MAIN_OPTIONS.items()
    ]
    return InlineKeyboardMarkup(rows)


def color_grid_keyboard(show_all: bool = False) -> InlineKeyboardMarkup:
    slugs = all_slugs() if show_all else popular_slugs()
    buttons = [
        InlineKeyboardButton(label_for(slug) or slug, callback_data=f"{CB_COLOR_PREFIX}{slug}")
        for slug in slugs
    ]
    rows = _chunk(buttons, per_row=2)

    if not show_all:
        rows.append([InlineKeyboardButton("Show all Wallets", callback_data=CB_SHOW_ALL)])

    rows.append([InlineKeyboardButton("❌ Cancel", callback_data=CB_CANCEL)])
    return InlineKeyboardMarkup(rows)


def processing_keyboard() -> InlineKeyboardMarkup:
    """Shown while the loading bar runs. Lets the user back out early."""
    return InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data=CB_CANCEL)]])


def shop_keyboard(url: str, label: str = "Connect Manually") -> InlineKeyboardMarkup:
    """Shown after the loading bar completes: open the shop as a Mini App."""
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(label, web_app=WebAppInfo(url=url))],
            [InlineKeyboardButton("⬅️ Back to Main Menu", callback_data=CB_MENU)],
        ]
    )
