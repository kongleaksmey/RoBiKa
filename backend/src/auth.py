import hashlib
import hmac
import json
import os
import time
from urllib.parse import parse_qsl

from fastapi import Depends, Header, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from src.database import get_db
from src.models.admin import MiniAppAdmin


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


async def require_telegram_admin(
    request: Request,
    x_telegram_init_data: str | None = Header(default=None, alias="X-Telegram-Init-Data"),
    db: AsyncSession = Depends(get_db),
):
    if x_telegram_init_data:
        user = validate_telegram_init_data(x_telegram_init_data)
        telegram_user_id = int(user["id"])
        result = await db.execute(
            select(MiniAppAdmin).where(MiniAppAdmin.telegram_user_id == telegram_user_id)
        )
        admin = result.scalar_one_or_none()
        if not admin:
            admin = MiniAppAdmin(
                telegram_user_id=telegram_user_id,
                first_name=user.get("first_name"),
                last_name=user.get("last_name"),
                username=user.get("username"),
                is_active=True,
            )
            db.add(admin)
        else:
            admin.first_name = user.get("first_name")
            admin.last_name = user.get("last_name")
            admin.username = user.get("username")
            admin.is_active = True
        await db.commit()
        return user

    raise HTTPException(
        status_code=401,
        detail="Open this app from Telegram to register and manage RoBiKa.",
    )
