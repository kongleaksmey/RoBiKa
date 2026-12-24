import hashlib
import hmac
import json
import os
import time
from urllib.parse import parse_qsl

from fastapi import Header, HTTPException, Request


def telegram_admin_ids() -> set[int]:
    values = os.getenv("TELEGRAM_ADMIN_IDS", os.getenv("ADMIN_TELEGRAM_IDS", ""))
    return {int(value.strip()) for value in values.split(",") if value.strip().isdigit()}


def validate_telegram_init_data(init_data: str) -> dict:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise HTTPException(status_code=500, detail="TELEGRAM_BOT_TOKEN is not configured")

    values = parse_qsl(init_data, keep_blank_values=True)
    supplied = dict(values)
    supplied_hash = supplied.pop("hash", None)
    if not supplied_hash:
        raise HTTPException(status_code=401, detail="Telegram initData hash is missing")

    data_check_string = "\n".join(
        f"{key}={value}"
        for key, value in sorted(supplied.items())
        if key != "hash"
    )
    secret_key = hmac.new(
        b"WebAppData",
        token.encode(),
        hashlib.sha256,
    ).digest()
    calculated_hash = hmac.new(
        secret_key,
        data_check_string.encode(),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(calculated_hash, supplied_hash):
        raise HTTPException(status_code=401, detail="Invalid Telegram initData")

    try:
        auth_date = int(supplied.get("auth_date", "0"))
    except ValueError:
        auth_date = 0
    max_age = int(os.getenv("TELEGRAM_INIT_DATA_MAX_AGE", "86400"))
    if not auth_date or time.time() - auth_date > max_age:
        raise HTTPException(status_code=401, detail="Telegram login has expired")

    try:
        user = json.loads(supplied.get("user", "{}"))
    except json.JSONDecodeError:
        raise HTTPException(status_code=401, detail="Telegram user data is invalid")
    if not isinstance(user, dict) or not user.get("id"):
        raise HTTPException(status_code=401, detail="Telegram user data is missing")
    return user


def require_telegram_admin(
    request: Request,
    x_telegram_init_data: str | None = Header(default=None, alias="X-Telegram-Init-Data"),
):
    if x_telegram_init_data:
        user = validate_telegram_init_data(x_telegram_init_data)
        allowed_ids = telegram_admin_ids()
        if not allowed_ids:
            raise HTTPException(
                status_code=403,
                detail="No Telegram admin IDs configured",
            )
        if int(user["id"]) not in allowed_ids:
            raise HTTPException(status_code=403, detail="Telegram user is not an admin")
        return user

    configured_key = os.getenv("ADMIN_API_KEY")
    x_admin_key = request.headers.get("x-admin-key")
    if configured_key and x_admin_key == configured_key:
        return {"id": None, "legacy_api_key": True}

    raise HTTPException(status_code=401, detail="Telegram Mini App login required")
