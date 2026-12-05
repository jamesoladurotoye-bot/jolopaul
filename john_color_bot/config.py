"""Configuration loaded from environment variables / .env file."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from urllib.parse import urlparse

from dotenv import load_dotenv

load_dotenv()


class ConfigError(RuntimeError):
    """Raised when required configuration is missing or invalid."""


@dataclass(frozen=True)
class Settings:
    bot_token: str
    shop_url: str
    business_name: str
    website: str
    email: str
    phone: str
    log_level: str


def _require(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise ConfigError(f"Missing required environment variable: {name}")
    return value


def _require_https(name: str, value: str) -> str:
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ConfigError(
            f"{name} must be a valid HTTPS URL (Telegram Mini Apps require HTTPS). "
            f"Got: {value!r}"
        )
    return value


def load_settings() -> Settings:
    token = _require("BOT_TOKEN")
    if ":" not in token:
        raise ConfigError("BOT_TOKEN does not look like a valid Telegram bot token.")

    shop_url = _require_https("SHOP_URL", _require("SHOP_URL"))

    return Settings(
        bot_token=token,
        shop_url=shop_url,
        business_name=os.getenv("BUSINESS_NAME", "John Color Reset Portal").strip(),
        website=os.getenv("BUSINESS_WEBSITE", "").strip(),
        email=os.getenv("BUSINESS_EMAIL", "").strip(),
        phone=os.getenv("BUSINESS_PHONE", "").strip(),
        log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper(),
    )


def load_settings_or_exit() -> Settings:
    try:
        return load_settings()
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        print("Copy .env.example to .env and fill in the values.", file=sys.stderr)
        sys.exit(1)
