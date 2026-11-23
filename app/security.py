import os
import secrets

from fastapi import Header, HTTPException


def require_api_key(x_api_key: str | None = Header(default=None, alias="X-API-Key")) -> None:
    """Проверка ключа. Ключ задаётся через API_KEY, по умолчанию только для локального запуска."""
    expected = os.getenv("API_KEY", "dev-key-change-me")
    if not x_api_key or not secrets.compare_digest(x_api_key, expected):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
