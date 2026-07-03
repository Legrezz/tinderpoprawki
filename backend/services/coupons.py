"""Local coupon registry for drip-course graduates.

We deliberately DON'T use Stripe's Coupon/PromotionCode API — the emergent Stripe
proxy doesn't forward those endpoints. Instead we mint our own coupon code,
persist it in ``db.coupons``, and at checkout time we simply reduce the
``amount`` we send to Stripe.

After a successful payment we mark the coupon ``redeemed``.
"""
import logging
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from core.db import db

logger = logging.getLogger("coupons")

coupons_col = db["coupons"]


def _gen_code() -> str:
    """Human-friendly coupon code, e.g. GRAD7-XYZ123."""
    return f"GRAD7-{secrets.token_hex(3).upper()}"


async def issue_graduate_coupon(email: str, percent_off: int = 30, ttl_hours: int = 48) -> Optional[dict]:
    """Idempotently mint a local coupon for a drip graduate.

    Returns ``{code, percent_off, expires_at, ...}`` or the existing (still valid)
    coupon.
    """
    existing = await coupons_col.find_one(
        {"email": email.lower(), "kind": "drip-graduate"}, {"_id": 0}
    )
    if existing:
        try:
            exp = datetime.fromisoformat(existing["expires_at"])
            if exp > datetime.now(timezone.utc) and not existing.get("redeemed"):
                return existing
        except Exception:
            pass

    code = _gen_code()
    # Avoid collision on the off-chance two `secrets.token_hex(3)` clash
    while await coupons_col.find_one({"code": code}, {"_id": 1}):
        code = _gen_code()

    doc = {
        "email": email.lower(),
        "kind": "drip-graduate",
        "code": code,
        "percent_off": int(percent_off),
        "ttl_hours": int(ttl_hours),
        "issued_at": datetime.now(timezone.utc).isoformat(),
        "expires_at": (datetime.now(timezone.utc) + timedelta(hours=ttl_hours)).isoformat(),
        "redeemed": False,
    }
    await coupons_col.update_one(
        {"email": email.lower(), "kind": "drip-graduate"},
        {"$set": doc}, upsert=True,
    )
    logger.info("[coupon] issued %s -> %s (%d%% off, %dh)", email, code, percent_off, ttl_hours)
    return doc


async def resolve_promotion_code(code: str) -> Optional[dict]:
    """Validate a user-supplied code. Returns the matching coupons_col doc or None."""
    if not code:
        return None
    doc = await coupons_col.find_one({"code": code.strip().upper()}, {"_id": 0})
    if not doc:
        return None
    try:
        if datetime.fromisoformat(doc["expires_at"]) < datetime.now(timezone.utc):
            return None
    except Exception:
        return None
    if doc.get("redeemed"):
        return None
    return doc


async def mark_redeemed(code: str, session_id: str) -> None:
    await coupons_col.update_one(
        {"code": code.strip().upper()},
        {"$set": {"redeemed": True,
                  "redeemed_at": datetime.now(timezone.utc).isoformat(),
                  "redeemed_session_id": session_id}},
    )


def apply_discount(amount: float, coupon_doc: dict) -> float:
    """Return the price after applying the coupon's percent_off, rounded to .01."""
    pct = int(coupon_doc.get("percent_off") or 0)
    if pct <= 0:
        return amount
    return round(amount * (100 - pct) / 100.0, 2)


def build_checkout_url(public_base_url: str, promo_code: Optional[str] = None,
                       package_id: str = "single") -> str:
    """Deep link the email can use to start checkout pre-filled with the coupon.

    Frontend route: /premium?coupon=<code>&package=<id>
    """
    base = (public_base_url or "").rstrip("/")
    url = f"{base}/premium?package={package_id}"
    if promo_code:
        url += f"&coupon={promo_code}"
    return url
