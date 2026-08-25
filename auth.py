# -*- coding: utf-8 -*-
"""Авторизация: Telegram Mini App и гостевой вход с сайта."""

import hashlib
import hmac
import json
import os
import re
import time
import urllib.parse


GUEST_KEY_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")

INIT_DATA_MAX_AGE = 24 * 60 * 60


def bot_token():
    return os.getenv("TELEGRAM_BOT_TOKEN", "").strip()


def dev_mode():
    return os.getenv("DEV_MODE", "0").strip() in ("1", "true", "yes", "on")


def check_init_data(init_data, token=None, max_age=INIT_DATA_MAX_AGE):
    """Проверяет подпись initData из Telegram.

    Возвращает словарь с данными пользователя или None, если подпись неверная.
    Алгоритм описан в документации Telegram Mini Apps.
    """
    token = token or bot_token()

    if not init_data or not token:
        return None

    pairs = urllib.parse.parse_qsl(init_data, keep_blank_values=True)
    data = dict(pairs)

    received_hash = data.pop("hash", None)

    if not received_hash:
        return None

    check_string = "\n".join(
        f"{key}={value}" for key, value in sorted(data.items())
    )

    secret_key = hmac.new(
        b"WebAppData",
        token.encode("utf-8"),
        hashlib.sha256,
    ).digest()

    calculated_hash = hmac.new(
        secret_key,
        check_string.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(calculated_hash, received_hash):
        return None

    auth_date = int(data.get("auth_date", 0) or 0)

    if max_age and auth_date and time.time() - auth_date > max_age:
        return None

    user_raw = data.get("user")

    if not user_raw:
        return None

    try:
        user = json.loads(user_raw)
    except (TypeError, ValueError):
        return None

    if not user.get("id"):
        return None

    return user


def parse_init_data_unsafe(init_data):
    """Читает пользователя БЕЗ проверки подписи. Только для DEV_MODE."""
    if not init_data:
        return None

    data = dict(urllib.parse.parse_qsl(init_data, keep_blank_values=True))
    user_raw = data.get("user")

    if not user_raw:
        return None

    try:
        user = json.loads(user_raw)
    except (TypeError, ValueError):
        return None

    if not user.get("id"):
        return None

    return user


def profile_from_user(user):
    first_name = (user.get("first_name") or "").strip()
    last_name = (user.get("last_name") or "").strip()

    name = " ".join(part for part in (first_name, last_name) if part)

    return {
        "username": user.get("username"),
        "first_name": name or user.get("username") or "Фермер",
        "photo_url": user.get("photo_url"),
    }


def valid_guest_key(guest_key):
    if not guest_key:
        return False

    return bool(GUEST_KEY_RE.match(guest_key))
