"""Dedicated Stripe webhook handler.

Handles subscription lifecycle events (renew / cancel / payment_failed / etc.) **and**
keeps the existing one-off checkout flow working through emergentintegrations.

Signature verification:
- If ``STRIPE_WEBHOOK_SECRET`` is set, we use ``stripe.Webhook.construct_event`` to
  verify the ``Stripe-Signature`` header. Failure -> HTTP 400.
- If it's empty, we fall back to **unverified** parsing (only safe in dev/preview)
  and emit a loud warning in the logs.

Handled event types:
- ``checkout.session.completed``        — apply credits / activate subscription
- ``customer.subscription.updated``     — renew, cancel_at_period_end toggle
- ``customer.subscription.deleted``     — subscription canceled (immediate end)
- ``invoice.payment_succeeded``         — subscription renewal succeeded
- ``invoice.payment_failed``            — flag entitlement as past_due

We use a ``stripe_webhook_events`` collection to make the handler idempotent
(skip duplicates by event id).
"""
import asyncio
import json
import logging
from datetime import datetime, timezone

import stripe
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from core.config import (
    ENTITLEMENT_OWNER, STRIPE_API_KEY, STRIPE_WEBHOOK_SECRET,
)
from core.db import entitlements_col, payments_col, webhook_events_col
from routers.payments import apply_payment, stripe_client
from services import stripe_subscriptions as subs
from services.openrouter_client import _log_debug

router = APIRouter()
logger = logging.getLogger("stripe-webhook")


# ---------- Helpers ----------

async def _already_processed(event_id: str) -> bool:
    if not event_id:
        return False
    existing = await webhook_events_col.find_one({"event_id": event_id}, {"_id": 0})
    return bool(existing)


async def _mark_processed(event_id: str, event_type: str, payload_keys: list) -> None:
    if not event_id:
        return
    await webhook_events_col.insert_one({
        "event_id": event_id,
        "event_type": event_type,
        "payload_keys": payload_keys,
        "received_at": datetime.now(timezone.utc).isoformat(),
    })


def _verify_and_parse(payload: bytes, signature: str) -> dict:
    """Returns the parsed Stripe event dict.

    Uses stripe.Webhook.construct_event when STRIPE_WEBHOOK_SECRET is configured,
    otherwise falls back to JSON parsing (dev mode).
    """
    if STRIPE_WEBHOOK_SECRET:
        # Real signature verification
        try:
            event = stripe.Webhook.construct_event(
                payload=payload,
                sig_header=signature,
                secret=STRIPE_WEBHOOK_SECRET,
            )
            return event if isinstance(event, dict) else event.to_dict_recursive()
        except stripe.error.SignatureVerificationError as e:  # type: ignore
            raise HTTPException(status_code=400, detail=f"Invalid signature: {e}")
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid payload: {e}")
    # ---- DEV MODE: parse without verifying ----
    logger.warning(
        "stripe-webhook: STRIPE_WEBHOOK_SECRET is empty — accepting UNVERIFIED webhook. "
        "Set the secret in production."
    )
    try:
        return json.loads(payload.decode("utf-8"))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Bad JSON: {e}")


# ---------- Handlers per event type ----------

async def _on_checkout_completed(event: dict, request: Request) -> None:
    obj = event["data"]["object"]
    session_id = obj.get("id")
    if not session_id:
        return
    tx = await payments_col.find_one({"session_id": session_id}, {"_id": 0})
    if not tx:
        # Could be a session we didn't create (e.g. portal). Skip.
        _log_debug(f"[webhook] checkout.completed for unknown session_id={session_id}")
        return
    await payments_col.update_one(
        {"session_id": session_id},
        {"$set": {
            "payment_status": "paid",
            "webhook_event_id": event.get("id"),
            "webhook_received_at": datetime.now(timezone.utc).isoformat(),
        }},
    )
    tx2 = await payments_col.find_one({"session_id": session_id}, {"_id": 0})
    await apply_payment(tx2)


async def _on_subscription_updated(event: dict) -> None:
    """Triggered on cancel_at_period_end toggle, plan change, renewal."""
    sub = event["data"]["object"]
    sub_id = sub.get("id")
    if not sub_id:
        return
    update = {
        "cancel_at_period_end": bool(sub.get("cancel_at_period_end")),
        "subscription_status": sub.get("status"),
    }
    cpe = sub.get("current_period_end")
    if cpe:
        update["subscription_until"] = datetime.fromtimestamp(
            int(cpe), tz=timezone.utc
        ).isoformat()
    # Only update the row whose stripe_subscription_id matches (single-tenant safe).
    # Fallback: if no row carries this sub_id yet (webhook arrived before checkout
    # completed wrote it), update the singleton 'admin' row and tag it.
    res = await entitlements_col.update_one(
        {"id": ENTITLEMENT_OWNER, "stripe_subscription_id": sub_id},
        {"$set": update},
    )
    if res.matched_count == 0:
        await entitlements_col.update_one(
            {"id": ENTITLEMENT_OWNER},
            {"$set": {**update, "stripe_subscription_id": sub_id}},
            upsert=True,
        )
    _log_debug(f"[webhook] subscription.updated sub_id={sub_id} -> {update}")


async def _on_subscription_deleted(event: dict) -> None:
    sub = event["data"]["object"]
    sub_id = sub.get("id")
    if not sub_id:
        return
    # Subscription fully ended. Keep stripe_subscription_id for audit but mark inactive.
    update = {
        "cancel_at_period_end": False,
        "subscription_status": "canceled",
    }
    # subscription_until = ended_at if available, else now
    end = sub.get("ended_at") or sub.get("current_period_end")
    if end:
        update["subscription_until"] = datetime.fromtimestamp(
            int(end), tz=timezone.utc
        ).isoformat()
    await entitlements_col.update_one(
        {"id": ENTITLEMENT_OWNER, "stripe_subscription_id": sub_id},
        {"$set": update},
    )
    _log_debug(f"[webhook] subscription.deleted sub_id={sub_id}")


async def _on_invoice_payment_succeeded(event: dict) -> None:
    """Subscription was renewed (or initial invoice paid). Refresh period_end from Stripe."""
    invoice = event["data"]["object"]
    sub_id = invoice.get("subscription")
    if not sub_id:
        return
    update = {
        "last_invoice_status": "paid",
        "last_invoice_at": datetime.now(timezone.utc).isoformat(),
        "last_invoice_amount": invoice.get("amount_paid"),
        "last_invoice_currency": invoice.get("currency"),
    }
    try:
        sub = await asyncio.to_thread(subs.get_subscription, sub_id)
        cpe = sub.get("current_period_end")
        if cpe:
            update["subscription_until"] = datetime.fromtimestamp(
                int(cpe), tz=timezone.utc
            ).isoformat()
        update["cancel_at_period_end"] = bool(sub.get("cancel_at_period_end"))
        update["subscription_status"] = sub.get("status")
    except Exception as e:
        _log_debug(f"[webhook] invoice.paid: fetch sub failed: {e}")
    await entitlements_col.update_one(
        {"id": ENTITLEMENT_OWNER, "stripe_subscription_id": sub_id},
        {"$set": update},
    )
    _log_debug(f"[webhook] invoice.payment_succeeded sub_id={sub_id}")


async def _on_invoice_payment_failed(event: dict) -> None:
    """Renewal failed. Stripe will retry; we mark entitlement as past_due."""
    invoice = event["data"]["object"]
    sub_id = invoice.get("subscription")
    if not sub_id:
        return
    update = {
        "last_invoice_status": "failed",
        "last_invoice_at": datetime.now(timezone.utc).isoformat(),
        "subscription_status": "past_due",
        "last_invoice_failure_reason": (
            invoice.get("last_finalization_error", {}) or {}
        ).get("message") or "payment_failed",
    }
    await entitlements_col.update_one(
        {"id": ENTITLEMENT_OWNER, "stripe_subscription_id": sub_id},
        {"$set": update},
    )
    _log_debug(f"[webhook] invoice.payment_failed sub_id={sub_id}")


# ---------- Main endpoint ----------

@router.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    body = await request.body()
    signature = request.headers.get("Stripe-Signature", "")

    try:
        event = _verify_and_parse(body, signature)
    except HTTPException:
        raise
    except Exception as e:
        _log_debug(f"[stripe webhook] parse failed: {e}")
        return JSONResponse({"received": False, "error": "parse"}, status_code=400)

    event_id = event.get("id") or ""
    event_type = event.get("type") or ""

    if await _already_processed(event_id):
        return {"received": True, "duplicate": True, "event_id": event_id}

    handled = True
    try:
        if event_type == "checkout.session.completed":
            await _on_checkout_completed(event, request)
        elif event_type == "customer.subscription.updated":
            await _on_subscription_updated(event)
        elif event_type == "customer.subscription.deleted":
            await _on_subscription_deleted(event)
        elif event_type == "invoice.payment_succeeded":
            await _on_invoice_payment_succeeded(event)
        elif event_type == "invoice.payment_failed":
            await _on_invoice_payment_failed(event)
        else:
            # Fallback: try emergentintegrations parser for legacy event shapes
            await _fallback_emergent_handle(body, signature, request)
            handled = False  # unknown but acknowledged
    except Exception as e:
        _log_debug(f"[stripe webhook] handler error event_type={event_type}: {e}")
        # Do NOT 500 to Stripe — return 200 to avoid endless retries on bugs.
        # But persist the event so we know it occurred.
        await _mark_processed(event_id, event_type, list((event.get("data", {}) or {}).keys()))
        return {"received": True, "handler_error": str(e)}

    await _mark_processed(event_id, event_type, list((event.get("data", {}) or {}).keys()))
    return {"received": True, "handled": handled, "event_type": event_type}


async def _fallback_emergent_handle(body: bytes, signature: str, request: Request) -> None:
    """For one-off checkout events that emergentintegrations forwards (legacy shape)."""
    try:
        client = stripe_client(request)
        evt = await client.handle_webhook(body, signature)
    except Exception as e:
        _log_debug(f"[webhook fallback] emergent parse failed: {e}")
        return
    session_id = getattr(evt, "session_id", None)
    if getattr(evt, "payment_status", None) == "paid" and session_id:
        tx = await payments_col.find_one({"session_id": session_id}, {"_id": 0})
        if tx:
            await payments_col.update_one(
                {"session_id": session_id},
                {"$set": {"payment_status": "paid",
                          "webhook_event_id": getattr(evt, "event_id", None)}},
            )
            tx2 = await payments_col.find_one({"session_id": session_id}, {"_id": 0})
            await apply_payment(tx2)


# Test/dev introspection
@router.get("/webhook/stripe/recent")
async def recent_webhook_events(limit: int = 20):
    cur = webhook_events_col.find({}, {"_id": 0}).sort("received_at", -1).limit(min(int(limit), 100))
    return [e async for e in cur]
