"""Auth + leads (open access) router.

The app is publicly accessible (``OPEN_ACCESS=true``). The ``/auth/login`` endpoint
still works for backwards compat (admin password) but is no longer required.
``/leads`` collects emails from the landing page.
"""
import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr

from core.config import ADMIN_PASSWORD, OPEN_ACCESS
from core.db import leads_col
from core.rate_limit import check_login_rate_limit, reset_login_rate_limit
from core.security import create_token, require_auth

router = APIRouter()
logger = logging.getLogger("auth")


class LoginRequest(BaseModel):
    password: str


class LoginResponse(BaseModel):
    token: str
    expires_in: int  # seconds


class LeadRequest(BaseModel):
    email: EmailStr
    source: Optional[str] = "landing"


class LeadResponse(BaseModel):
    ok: bool
    token: str


@router.post("/auth/login", response_model=LoginResponse)
async def login(body: LoginRequest, request: Request):
    """Admin login. Rate-limited to LOGIN_RATE_LIMIT_MAX per LOGIN_RATE_LIMIT_WINDOW_SEC."""
    ip = check_login_rate_limit(request)
    if body.password != ADMIN_PASSWORD:
        logger.warning("auth: failed login from ip=%s at %s", ip, datetime.now(timezone.utc).isoformat())
        raise HTTPException(status_code=401, detail="Invalid password")
    reset_login_rate_limit(ip)
    from core.config import JWT_EXP_HOURS
    return LoginResponse(token=create_token(), expires_in=JWT_EXP_HOURS * 3600)


@router.get("/auth/verify")
async def verify(_: str = Depends(require_auth)):
    return {"ok": True, "open_access": OPEN_ACCESS}


@router.post("/auth/guest", response_model=LoginResponse)
async def guest_token():
    """Issue a JWT with no password — only available when OPEN_ACCESS=true.

    Frontend calls this on first page load so it always has a valid Bearer header
    that travels with subsequent requests (incl. our rate-limited endpoints)."""
    if not OPEN_ACCESS:
        raise HTTPException(status_code=403, detail="Open access disabled")
    from core.config import JWT_EXP_HOURS
    return LoginResponse(token=create_token(sub="guest"), expires_in=JWT_EXP_HOURS * 3600)


@router.post("/leads", response_model=LeadResponse)
async def capture_lead(body: LeadRequest):
    """Capture an email lead from the landing page.

    Returns an access token so the user can immediately start using the app
    without seeing any auth wall (matches the 'open access' design choice).
    """
    email = body.email.lower().strip()
    existing = await leads_col.find_one({"email": email}, {"_id": 0, "email": 1})
    if existing:
        await leads_col.update_one(
            {"email": email},
            {"$set": {"last_seen_at": datetime.now(timezone.utc).isoformat()},
             "$inc": {"visits": 1}},
        )
    else:
        await leads_col.insert_one({
            "email": email,
            "source": body.source or "landing",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "last_seen_at": datetime.now(timezone.utc).isoformat(),
            "visits": 1,
        })
    token = create_token(sub=f"lead:{email}")
    return LeadResponse(ok=True, token=token)
