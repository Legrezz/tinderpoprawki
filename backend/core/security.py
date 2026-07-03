"""JWT issue / verify + auth dependency.

Behaviour:
- ``require_auth`` returns the subject string.
- If ``OPEN_ACCESS=true`` it accepts all requests, even with an invalid/stale token.
- If ``OPEN_ACCESS=false`` it requires a valid Bearer JWT token.
"""

from datetime import datetime, timezone, timedelta
from typing import Annotated, Optional

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from .config import JWT_SECRET, JWT_ALGO, JWT_EXP_HOURS, OPEN_ACCESS, ENTITLEMENT_OWNER

security = HTTPBearer(auto_error=False)


def create_token(sub: str = ENTITLEMENT_OWNER) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": sub,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=JWT_EXP_HOURS)).timestamp()),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGO)


def decode_token(token: str) -> dict:
    return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGO])


def require_auth(
    creds: Annotated[Optional[HTTPAuthorizationCredentials], Depends(security)],
) -> str:
    """Validate JWT. In OPEN_ACCESS mode, accept all requests."""
    if OPEN_ACCESS:
        return ENTITLEMENT_OWNER

    if creds is None:
        raise HTTPException(status_code=401, detail="Missing token")

    try:
        payload = decode_token(creds.credentials)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

    return payload.get("sub") or ENTITLEMENT_OWNER