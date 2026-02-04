from __future__ import annotations

from fastapi import Depends, Header
from fastapi.security import APIKeyHeader

from app.errors import unauthorized
from app.settings import settings


api_key_header = APIKeyHeader(name=settings.api_key_header, auto_error=False)


def _parse_authorization_api_key(authorization: str | None) -> str | None:
    """
    Accepts: Authorization: ApiKey <key>
    """
    if not authorization:
        return None
    parts = authorization.split(None, 1)
    if len(parts) != 2:
        return None
    scheme, token = parts[0], parts[1].strip()
    if scheme.lower() != "apikey" or not token:
        return None
    return token


def require_api_key(
    api_key: str | None = Depends(api_key_header),
    authorization: str | None = Header(default=None),
) -> None:
    token = api_key or _parse_authorization_api_key(authorization)
    if not token or token != settings.api_key:
        raise unauthorized("Invalid API key", code="invalid_api_key")
