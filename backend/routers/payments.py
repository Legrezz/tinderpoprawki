"""Payments router: packages, entitlements, checkout, status, subscription mgmt.

Webhook handling lives in routers/webhooks.py to keep this file focused on
user-facing read/write operations and to keep the Stripe webhook signature flow
isolated.
"""
import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from core.config import (
    ENTITLEMENT_OWNER, PACKAGES, STRIPE_API_KEY,
)
from core.db import entitlements_col, payments_col, reports_col
from core.domain import get_entitlements, has_active_subscription
from core.security import require_auth

from emergentintegrations.payments.stripe.checkout import (
    StripeCheckout, CheckoutSessionRequest,
)
from services import stripe_subscriptions as subs
from services.openrouter_client import _log_debug

router = APIRouter()
logger = logging.getLogger("payments")


class CheckoutCreateRequest(BaseModel):
    package_id: str
    origin_url: str
    with_crypto: bool = False
    report_id: Optional[str] = None
    coupon: Optional[str] = None  # promotion code (e.g. GRAD7-XYZ123)


def stripe_client(request: Request) -> StripeCheckout:
    host_url = str(request.base_url).rstrip("/")
    webhook_url = f"{host_url}/api/webhook/stripe"
    return StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)


@router.get("/payments/coupons/validate")
async def validate_coupon(code: str, _: str = Depends(require_auth)):
    """Frontend pre-flight: is this coupon code valid (unused + not expired)?"""
    from services.coupons import resolve_promotion_code
    doc = await resolve_promotion_code(code)
    if not doc:
        raise HTTPException(status_code=404, detail="Invalid or expired coupon")
    return {
        "code": doc["code"],
        "percent_off": doc["percent_off"],
        "expires_at": doc["expires_at"],
    }


@router.get("/payments/packages")
async def list_packages(_: str = Depends(require_auth)):
    return {
        "packages": [
            {"id": pid, **{k: v for k, v in p.items() if k != "kind"}, "kind": p["kind"]}
            for pid, p in PACKAGES.items()
        ]
    }


@router.get("/payments/entitlements")
async def get_my_entitlements(_: str = Depends(require_auth)):
    ent = await get_entitlements()
    return {
        "credits": int(ent.get("credits") or 0),
        "subscription_until": ent.get("subscription_until"),
        "subscription_active": has_active_subscription(ent),
        "cancel_at_period_end": bool(ent.get("cancel_at_period_end") or False),
        "has_stripe_subscription": bool(ent.get("stripe_subscription_id")),
        "last_invoice_status": ent.get("last_invoice_status"),
        "last_invoice_at": ent.get("last_invoice_at"),
    }


@router.post("/payments/cancel-subscription")
async def cancel_subscription(_: str = Depends(require_auth)):
    ent = await get_entitlements()
    sub_id = ent.get("stripe_subscription_id")
    if not sub_id:
        raise HTTPException(status_code=400, detail="No active Stripe subscription")
    try:
        info = await asyncio.to_thread(subs.cancel_at_period_end, sub_id)
    except Exception as e:
        _log_debug(f"[cancel-sub] failed: {e}")
        raise HTTPException(status_code=502, detail="Stripe error")
    await entitlements_col.update_one(
        {"id": ENTITLEMENT_OWNER},
        {"$set": {"cancel_at_period_end": True}},
    )
    return {
        "cancel_at_period_end": True,
        "subscription_status": info.get("status"),
        "current_period_end": info.get("current_period_end"),
    }


@router.post("/payments/resume-subscription")
async def resume_subscription(_: str = Depends(require_auth)):
    ent = await get_entitlements()
    sub_id = ent.get("stripe_subscription_id")
    if not sub_id:
        raise HTTPException(status_code=400, detail="No Stripe subscription")
    try:
        info = await asyncio.to_thread(subs.resume_subscription, sub_id)
    except Exception as e:
        _log_debug(f"[resume-sub] failed: {e}")
        raise HTTPException(status_code=502, detail="Stripe error")
    await entitlements_col.update_one(
        {"id": ENTITLEMENT_OWNER},
        {"$set": {"cancel_at_period_end": False}},
    )
    return {
        "cancel_at_period_end": False,
        "subscription_status": info.get("status"),
        "current_period_end": info.get("current_period_end"),
    }


@router.post("/payments/checkout")
async def create_checkout(
    body: CheckoutCreateRequest, request: Request, _: str = Depends(require_auth),
):
    pkg = PACKAGES.get(body.package_id)
    if not pkg:
        raise HTTPException(status_code=400, detail="Unknown package")

    origin = body.origin_url.rstrip("/")
    success_url = f"{origin}/billing/success?session_id={{CHECKOUT_SESSION_ID}}"
    cancel_url = f"{origin}/premium"

    metadata = {"package_id": body.package_id, "owner": ENTITLEMENT_OWNER}
    if body.report_id and body.package_id == "single":
        metadata["report_id"] = body.report_id

    # Resolve optional coupon → Stripe promotion_code id (validates expiry, unused, etc.)
    coupon_doc = None
    if body.coupon:
        from services.coupons import resolve_promotion_code
        coupon_doc = await resolve_promotion_code(body.coupon)
        if not coupon_doc:
            raise HTTPException(status_code=400, detail="Coupon invalid or expired")
        metadata["coupon_code"] = coupon_doc["code"]

    # ---- Monthly = real recurring subscription ----
    if pkg["kind"] == "subscription_month":
        if body.with_crypto:
            raise HTTPException(status_code=400, detail="Crypto not supported for subscription. Use card.")
        try:
            session = await asyncio.to_thread(
                subs.create_subscription_checkout,
                success_url=success_url, cancel_url=cancel_url,
                amount_pln=float(pkg["amount"]), interval="month",
                metadata=metadata,
            )
        except Exception as e:
            _log_debug(f"[checkout subscription] failed: {e}")
            raise HTTPException(status_code=502, detail="Stripe subscription create failed")

        await payments_col.insert_one({
            "session_id": session["session_id"],
            "package_id": body.package_id,
            "amount": float(pkg["amount"]), "currency": "pln",
            "metadata": metadata, "payment_status": "initiated",
            "mode": "subscription", "with_crypto": False,
            "report_id": metadata.get("report_id"),
            "applied": False,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        return {"url": session["url"], "session_id": session["session_id"]}

    # ---- Credit packs = one-off payment ----
    amount = float(pkg["amount"])
    currency = pkg["currency"]
    payment_methods = ["card"]
    if body.with_crypto:
        payment_methods = ["card", "crypto"]
        usd_map = {"single": 2.49, "pack10": 9.99}
        amount = usd_map.get(body.package_id, amount)
        currency = "usd"

    # Apply local coupon discount (no Stripe Coupon API — works through proxies too).
    original_amount = amount
    if coupon_doc:
        from services.coupons import apply_discount
        amount = apply_discount(amount, coupon_doc)
        metadata["original_amount"] = f"{original_amount:.2f}"
        metadata["discount_percent"] = str(coupon_doc.get("percent_off") or 0)

    stripe = stripe_client(request)
    checkout_req = CheckoutSessionRequest(
        amount=amount, currency=currency,
        success_url=success_url, cancel_url=cancel_url,
        metadata=metadata, payment_methods=payment_methods,
    )
    session = await stripe.create_checkout_session(checkout_req)

    await payments_col.insert_one({
        "session_id": session.session_id,
        "package_id": body.package_id,
        "amount": amount, "currency": currency,
        "metadata": metadata, "payment_status": "initiated",
        "mode": "payment", "with_crypto": body.with_crypto,
        "report_id": metadata.get("report_id"),
        "coupon_code": (coupon_doc or {}).get("code"),
        "applied": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    return {"url": session.url, "session_id": session.session_id}


# ---- Apply entitlement after payment (shared with webhook) ----
async def apply_payment(tx: dict) -> None:
    """Idempotently apply entitlement granted by a paid session."""
    if tx.get("applied"):
        return
    pkg = PACKAGES.get(tx.get("package_id"))
    if not pkg:
        return
    await get_entitlements()
    if pkg["kind"] == "credit":
        await entitlements_col.update_one(
            {"id": ENTITLEMENT_OWNER}, {"$inc": {"credits": int(pkg["credits"])}}
        )
    elif pkg["kind"] == "subscription_month":
        update = {}
        try:
            sess = await asyncio.to_thread(subs.get_session, tx["session_id"])
            sub_id = sess.get("subscription")
            if sub_id:
                sub = await asyncio.to_thread(subs.get_subscription, sub_id)
                until = datetime.fromtimestamp(sub["current_period_end"], tz=timezone.utc)
                update["subscription_until"] = until.isoformat()
                update["stripe_subscription_id"] = sub_id
                update["stripe_customer_id"] = sess.get("customer")
                update["cancel_at_period_end"] = bool(sub.get("cancel_at_period_end"))
        except Exception as e:
            _log_debug(f"[apply_payment subscription] fallback to 31d: {e}")
        if "subscription_until" not in update:
            until = datetime.now(timezone.utc) + timedelta(days=int(pkg["days"]))
            update["subscription_until"] = until.isoformat()
        await entitlements_col.update_one(
            {"id": ENTITLEMENT_OWNER}, {"$set": update}
        )
    rep_id = tx.get("report_id")
    if rep_id and pkg["kind"] == "credit":
        await reports_col.update_one(
            {"id": rep_id},
            {"$set": {"premium_unlocked_by": tx.get("session_id")}},
        )
    # Mark coupon as redeemed if one was applied
    if tx.get("coupon_code"):
        from services.coupons import mark_redeemed
        try:
            await mark_redeemed(tx["coupon_code"], tx["session_id"])
        except Exception as e:
            _log_debug(f"[apply_payment] mark_redeemed failed: {e}")
    await payments_col.update_one(
        {"session_id": tx["session_id"]},
        {"$set": {"applied": True,
                  "applied_at": datetime.now(timezone.utc).isoformat()}},
    )


@router.get("/payments/status/{session_id}")
async def payment_status(session_id: str, request: Request, _: str = Depends(require_auth)):
    tx = await payments_col.find_one({"session_id": session_id}, {"_id": 0})
    if not tx:
        raise HTTPException(status_code=404, detail="Unknown session")
    stripe = stripe_client(request)
    status = await stripe.get_checkout_status(session_id)
    update = {
        "payment_status": status.payment_status,
        "status": status.status,
        "last_check": datetime.now(timezone.utc).isoformat(),
    }
    await payments_col.update_one({"session_id": session_id}, {"$set": update})
    if status.payment_status == "paid":
        tx2 = await payments_col.find_one({"session_id": session_id}, {"_id": 0})
        await apply_payment(tx2)
    ent = await get_entitlements()
    return {
        "session_id": session_id,
        "payment_status": status.payment_status,
        "status": status.status,
        "package_id": tx.get("package_id"),
        "applied": (await payments_col.find_one(
            {"session_id": session_id}, {"_id": 0, "applied": 1}
        ) or {}).get("applied", False),
        "entitlements": {
            "credits": int(ent.get("credits") or 0),
            "subscription_until": ent.get("subscription_until"),
            "subscription_active": has_active_subscription(ent),
        },
    }
