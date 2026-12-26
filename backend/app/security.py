"""Only our own website may call the API.

Node equivalent: an Express middleware that checks a header before the route runs.
This identifies the website, not a person. Staff login is a later step.
"""

import secrets
from typing import Annotated

from fastapi import Header, HTTPException, status

from app.config import get_settings


def require_service_key(x_api_key: Annotated[str | None, Header()] = None) -> None:
    expected = get_settings().service_api_key.get_secret_value()
    if not expected:  # Allowed in development only; config.py enforces that.
        return
    # compare_digest takes the same time for any wrong key, so timing reveals nothing.
    if not secrets.compare_digest((x_api_key or "").encode(), expected.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing or wrong X-API-Key header")
