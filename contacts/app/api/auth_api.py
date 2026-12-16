import hmac

from fastapi import Header, HTTPException

from app.core.config_core import get_settings


def require_token(authorization: str = Header(default="")) -> None:
    expected = get_settings().SERVICE_TOKEN
    given = authorization.removeprefix("Bearer ")
    if not expected or not hmac.compare_digest(given.encode(), expected.encode()):
        raise HTTPException(401, "missing or wrong service token")
