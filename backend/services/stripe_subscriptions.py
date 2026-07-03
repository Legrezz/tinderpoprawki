"""Stripe Subscriptions wrapper using the raw stripe library.

emergentintegrations only supports mode='payment'. For real auto-renewing subscriptions
with cancel_at_period_end, we use stripe.checkout.Session.create(mode='subscription')
directly.
"""
import os
from typing import Optional

import stripe


def _configure():
    api_key = os.environ.get("STRIPE_API_KEY")
    if not api_key:
        raise RuntimeError("STRIPE_API_KEY not set")
    stripe.api_key = api_key
    if "sk_test_emergent" in api_key:
        stripe.api_base = "https://integrations.emergentagent.com/stripe"


def create_subscription_checkout(
    *,
    success_url: str,
    cancel_url: str,
    amount_pln: float,
    interval: str = "month",
    metadata: Optional[dict] = None,
) -> dict:
    """Create a Checkout Session in subscription mode."""
    _configure()
    session = stripe.checkout.Session.create(
        mode="subscription",
        payment_method_types=["card"],
        line_items=[{
            "price_data": {
                "currency": "pln",
                "product_data": {"name": "AI Dating Coach — Premium Monthly"},
                "unit_amount": int(round(amount_pln * 100)),
                "recurring": {"interval": interval},
            },
            "quantity": 1,
        }],
        success_url=success_url,
        cancel_url=cancel_url,
        metadata=metadata or {},
        subscription_data={"metadata": metadata or {}},
    )
    return {"url": session.url, "session_id": session.id}


def create_one_off_checkout_with_discount(
    *,
    success_url: str,
    cancel_url: str,
    amount: float,
    currency: str,
    label: str,
    metadata: Optional[dict] = None,
    promotion_code_id: str,
) -> dict:
    """One-off payment Checkout Session with a Stripe promotion_code applied.

    Uses raw stripe SDK because emergentintegrations' CheckoutSessionRequest
    has no `discounts` field.
    """
    _configure()
    session = stripe.checkout.Session.create(
        mode="payment",
        payment_method_types=["card"],
        line_items=[{
            "price_data": {
                "currency": currency,
                "product_data": {"name": label or "AI Dating Coach"},
                "unit_amount": int(round(amount * 100)),
            },
            "quantity": 1,
        }],
        discounts=[{"promotion_code": promotion_code_id}],
        success_url=success_url,
        cancel_url=cancel_url,
        metadata=metadata or {},
    )
    return {"url": session.url, "session_id": session.id}


def get_session(session_id: str) -> dict:
    _configure()
    s = stripe.checkout.Session.retrieve(session_id)
    return {
        "id": s.id,
        "payment_status": s.payment_status,
        "status": s.status,
        "mode": s.mode,
        "customer": s.customer,
        "subscription": s.subscription,
        "metadata": dict(s.metadata or {}),
    }


def get_subscription(subscription_id: str) -> dict:
    _configure()
    s = stripe.Subscription.retrieve(subscription_id)
    return {
        "id": s.id,
        "status": s.status,
        "cancel_at_period_end": s.cancel_at_period_end,
        "current_period_end": s.current_period_end,
        "current_period_start": s.current_period_start,
        "customer": s.customer,
    }


def cancel_at_period_end(subscription_id: str) -> dict:
    _configure()
    s = stripe.Subscription.modify(subscription_id, cancel_at_period_end=True)
    return {
        "id": s.id,
        "status": s.status,
        "cancel_at_period_end": s.cancel_at_period_end,
        "current_period_end": s.current_period_end,
    }


def resume_subscription(subscription_id: str) -> dict:
    _configure()
    s = stripe.Subscription.modify(subscription_id, cancel_at_period_end=False)
    return {
        "id": s.id,
        "status": s.status,
        "cancel_at_period_end": s.cancel_at_period_end,
        "current_period_end": s.current_period_end,
    }
