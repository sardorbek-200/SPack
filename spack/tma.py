from __future__ import annotations

import hashlib
import hmac
import json
import os
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl

try:
    from aiogram import Bot, Dispatcher, F, Router, types
except ImportError:
    Bot = None  # type: ignore[assignment]
    Dispatcher = None  # type: ignore[assignment]
    Router = None  # type: ignore[assignment]
    types = None  # type: ignore[assignment]
    F = None  # type: ignore[assignment]

__all__ = [
    "Bot",
    "Dispatcher",
    "Router",
    "types",
    "F",
    "verify_init_data",
    "get_bot_token",
    "get_webapp_url",
]


def _load_dotenv(env_path: Path = Path(".env")) -> None:
    if not env_path.is_file():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        k, v = stripped.split("=", 1)
        key = k.strip()
        val = v.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val


def get_bot_token(bot: Any = None) -> str:
    """Return bot.token if provided, otherwise read BOT_TOKEN from .env / environment."""
    if bot is not None:
        token = getattr(bot, "token", None)
        if token:
            return str(token)
    _load_dotenv()
    return os.environ.get("BOT_TOKEN", "")


def get_webapp_url() -> str:
    """Return WEBAPP_URL from .env / environment, defaulting to http://127.0.0.1:8000."""
    _load_dotenv()
    url = os.environ.get("WEBAPP_URL", "").strip()
    return url or "http://127.0.0.1:8000"


def verify_init_data(init_data: str, bot_token: str) -> dict[str, Any] | None:
    """Verify Telegram WebApp initData HMAC-SHA256 signature and return user dict if valid."""
    if not init_data or not bot_token:
        return None
    try:
        pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    except Exception:
        return None

    received_hash = pairs.pop("hash", None)
    if not received_hash:
        return None

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    calculated_hash = hmac.new(
        secret_key, data_check_string.encode("utf-8"), hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(calculated_hash, received_hash):
        return None

    user_raw = pairs.get("user")
    if not user_raw:
        return None
    try:
        user_data = json.loads(user_raw)
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(user_data, dict):
        return None
    return {
        "id": user_data.get("id"),
        "first_name": user_data.get("first_name"),
        "username": user_data.get("username"),
        "language_code": user_data.get("language_code"),
    }
