"""Iter 4 backend tests:
- Refactor smoke (server.py thin -> routes intact)
- JWT exp claim (24h) on login + guest
- Login rate-limit 5 per 15min per IP w/ Retry-After header + reset on success
- OPEN_ACCESS=true: previously protected endpoints respond 200 w/o auth header
- /api/leads insertion + token
- Stripe webhook: 5 event types + idempotency + recent endpoint + unknown event
- Premium streaming endpoint (SSE) — 402 without entitlement; with credits seeded
"""
import os
import json
import time
import uuid
import requests
import pytest
import jwt
from pymongo import MongoClient

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://tinder-vision-test.preview.emergentagent.com").rstrip("/")
ADMIN_PASSWORD = "Banzai1989"
JWT_SECRET = "dating-coach-jwt-secret-iter4-change-in-prod"
MONGO_URL = "mongodb://localhost:27017"
DB_NAME = "test_database"


@pytest.fixture(scope="session")
def db():
    cli = MongoClient(MONGO_URL)
    return cli[DB_NAME]


@pytest.fixture
def s():
    return requests.Session()


# ------------- Refactor smoke -------------

def test_root(s):
    r = s.get(f"{BASE_URL}/api/")
    assert r.status_code == 200
    assert r.json().get("ok") is True


@pytest.mark.parametrize("path", [
    "/api/payments/packages",
    "/api/payments/entitlements",
    "/api/stats",
    "/api/reports",
])
def test_previously_protected_open_access(s, path):
    """OPEN_ACCESS=true: all of these must return 200 without Authorization."""
    r = s.get(f"{BASE_URL}{path}")
    assert r.status_code == 200, f"{path} -> {r.status_code}: {r.text[:200]}"


# ------------- JWT exp claim -------------

def _decode_jwt_unverified(tok):
    return jwt.decode(tok, JWT_SECRET, algorithms=["HS256"])


def test_login_returns_token_with_24h_exp(s):
    r = s.post(f"{BASE_URL}/api/auth/login",
               json={"password": ADMIN_PASSWORD},
               headers={"X-Forwarded-For": "10.0.0.10"})
    assert r.status_code == 200
    data = r.json()
    assert "token" in data
    assert data.get("expires_in") == 86400
    payload = _decode_jwt_unverified(data["token"])
    assert "exp" in payload and "iat" in payload
    delta = payload["exp"] - payload["iat"]
    assert 86399 <= delta <= 86401, f"exp-iat delta={delta} not ~24h"


def test_guest_token(s):
    r = s.post(f"{BASE_URL}/api/auth/guest")
    assert r.status_code == 200
    data = r.json()
    assert "token" in data and data.get("expires_in") == 86400
    payload = _decode_jwt_unverified(data["token"])
    assert payload.get("sub") == "guest"
    assert (payload["exp"] - payload["iat"]) >= 86399


def test_verify_no_token_open_access(s):
    r = s.get(f"{BASE_URL}/api/auth/verify")
    assert r.status_code == 200
    body = r.json()
    assert body.get("ok") is True
    assert body.get("open_access") is True


# ------------- Login rate-limit -------------

def test_login_rate_limit_5_per_15min(s):
    ip = "10.0.0.99"
    statuses = []
    for i in range(6):
        r = s.post(f"{BASE_URL}/api/auth/login",
                   json={"password": "WRONG_PASSWORD"},
                   headers={"X-Forwarded-For": ip})
        statuses.append(r.status_code)
        if r.status_code == 429:
            assert r.headers.get("Retry-After"), "Missing Retry-After on 429"
    assert statuses[:5].count(401) == 5, f"first 5 should be 401, got {statuses}"
    assert statuses[5] == 429, f"6th should be 429, got {statuses}"


def test_login_rate_limit_resets_on_success(s):
    ip = "10.0.0.77"
    # Fail 3 times
    for _ in range(3):
        r = s.post(f"{BASE_URL}/api/auth/login",
                   json={"password": "BAD"},
                   headers={"X-Forwarded-For": ip})
        assert r.status_code == 401
    # success -> resets counter
    r = s.post(f"{BASE_URL}/api/auth/login",
               json={"password": ADMIN_PASSWORD},
               headers={"X-Forwarded-For": ip})
    assert r.status_code == 200
    # Another wrong should be 401 (not 429)
    r2 = s.post(f"{BASE_URL}/api/auth/login",
                json={"password": "STILLBAD"},
                headers={"X-Forwarded-For": ip})
    assert r2.status_code == 401


# ------------- Leads endpoint -------------

def test_leads_capture_inserts_and_returns_token(s, db):
    email = f"test_lead_{uuid.uuid4().hex[:8]}@example.com"
    r = s.post(f"{BASE_URL}/api/leads", json={"email": email})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body.get("ok") is True and "token" in body
    # Verify persistence
    doc = db.leads.find_one({"email": email})
    assert doc is not None
    assert doc.get("visits") == 1


# ------------- Stripe webhook -------------

def test_stripe_webhook_subscription_updated(s):
    eid = f"evt_TEST_upd_{uuid.uuid4().hex[:8]}"
    payload = {
        "id": eid,
        "type": "customer.subscription.updated",
        "data": {"object": {
            "id": "sub_TEST_iter4",
            "status": "active",
            "cancel_at_period_end": True,
            "current_period_end": 1900000000,
        }},
    }
    r = s.post(f"{BASE_URL}/api/webhook/stripe", data=json.dumps(payload),
               headers={"Content-Type": "application/json"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body.get("received") is True
    # Duplicate
    r2 = s.post(f"{BASE_URL}/api/webhook/stripe", data=json.dumps(payload),
                headers={"Content-Type": "application/json"})
    assert r2.status_code == 200
    assert r2.json().get("duplicate") is True


def test_stripe_webhook_payment_failed_and_recent(s):
    eid = f"evt_TEST_failed_{uuid.uuid4().hex[:8]}"
    payload = {"id": eid, "type": "invoice.payment_failed",
               "data": {"object": {"subscription": "sub_TEST_iter4"}}}
    r = s.post(f"{BASE_URL}/api/webhook/stripe", data=json.dumps(payload),
               headers={"Content-Type": "application/json"})
    assert r.status_code == 200
    # Recent endpoint
    r2 = s.get(f"{BASE_URL}/api/webhook/stripe/recent?limit=50")
    assert r2.status_code == 200
    ids = [e.get("event_id") for e in r2.json()]
    assert eid in ids


def test_stripe_webhook_subscription_deleted(s):
    eid = f"evt_TEST_del_{uuid.uuid4().hex[:8]}"
    payload = {"id": eid, "type": "customer.subscription.deleted",
               "data": {"object": {"id": "sub_TEST_iter4", "ended_at": 1900000000}}}
    r = s.post(f"{BASE_URL}/api/webhook/stripe", data=json.dumps(payload),
               headers={"Content-Type": "application/json"})
    assert r.status_code == 200


def test_stripe_webhook_payment_succeeded(s):
    eid = f"evt_TEST_succ_{uuid.uuid4().hex[:8]}"
    payload = {"id": eid, "type": "invoice.payment_succeeded",
               "data": {"object": {"subscription": "sub_TEST_iter4"}}}
    r = s.post(f"{BASE_URL}/api/webhook/stripe", data=json.dumps(payload),
               headers={"Content-Type": "application/json"})
    assert r.status_code == 200


def test_stripe_webhook_unknown_event_still_200(s):
    eid = f"evt_TEST_unknown_{uuid.uuid4().hex[:8]}"
    payload = {"id": eid, "type": "customer.created",
               "data": {"object": {"id": "cus_TEST"}}}
    r = s.post(f"{BASE_URL}/api/webhook/stripe", data=json.dumps(payload),
               headers={"Content-Type": "application/json"})
    assert r.status_code == 200
    assert r.json().get("received") is True


# ------------- Subscription mgmt -------------

def test_cancel_resume_400_when_no_sub_id(s, db):
    # Ensure no stripe_subscription_id present
    db.entitlements.update_one({"id": "admin"},
                               {"$unset": {"stripe_subscription_id": ""}})
    r = s.post(f"{BASE_URL}/api/payments/cancel-subscription")
    assert r.status_code == 400, r.text
    r2 = s.post(f"{BASE_URL}/api/payments/resume-subscription")
    assert r2.status_code == 400, r2.text


# ------------- Premium stream -------------

def test_premium_stream_402_without_entitlement(s, db):
    # ensure 0 credits + no active subscription
    db.entitlements.update_one(
        {"id": "admin"},
        {"$set": {"credits": 0},
         "$unset": {"stripe_subscription_id": "", "subscription_until": ""}},
        upsert=True,
    )
    r = s.post(f"{BASE_URL}/api/analyze/premium/stream",
               data={"mode": "full", "text": "x", "language": "pl"})
    assert r.status_code == 402, f"expected 402, got {r.status_code}: {r.text[:200]}"


def test_premium_stream_sse_events_with_credits(s, db):
    """With credits seeded, expect text/event-stream with start + section* + done.
    OpenRouter may fail with sk-emergent... key — in that case emit 'error' and
    refund credit. We mark SKIP in that case (per task instructions)."""
    db.entitlements.update_one({"id": "admin"},
                               {"$set": {"credits": 5}}, upsert=True)
    r = requests.post(f"{BASE_URL}/api/analyze/premium/stream",
                      data={"mode": "full", "contact_name": "Test",
                            "text": "Sample profile bio: 26yo, loves hiking, "
                                    "looking for serious relationship.",
                            "language": "pl"},
                      stream=True, timeout=180)
    assert r.status_code == 200
    assert "text/event-stream" in r.headers.get("Content-Type", "")
    events, current = [], {"event": None, "data": []}
    deadline = time.time() + 180
    for line in r.iter_lines(decode_unicode=True):
        if time.time() > deadline:
            break
        if line is None:
            continue
        if line == "":
            if current["event"] or current["data"]:
                events.append((current["event"], "\n".join(current["data"])))
                current = {"event": None, "data": []}
            continue
        if line.startswith("event:"):
            current["event"] = line[6:].strip()
        elif line.startswith("data:"):
            current["data"].append(line[5:].lstrip())
        if any(e[0] == "done" for e in events) or any(e[0] == "error" for e in events):
            break
    ev_types = [e[0] for e in events]
    if "error" in ev_types:
        pytest.skip(f"OpenRouter unavailable for sk-emergent key. events={ev_types}")
    assert "start" in ev_types, f"missing 'start' event. ev_types={ev_types}"
    assert ev_types.count("section") >= 2, f"expected multiple section events, got {ev_types}"
    assert "done" in ev_types, f"missing 'done'. ev_types={ev_types}"
    done_data = next(d for e, d in events if e == "done")
    report_id = json.loads(done_data).get("id")
    assert report_id
    r2 = requests.get(f"{BASE_URL}/api/reports/{report_id}")
    assert r2.status_code == 200
    assert r2.json().get("tier") == "premium"


# ------------- Standard stream regression -------------

def test_standard_stream_still_works(s):
    r = requests.post(f"{BASE_URL}/api/analyze/stream",
                      data={"mode": "profile", "text": "Hi, 28yo, into music",
                            "language": "pl"},
                      stream=True, timeout=120)
    assert r.status_code == 200
    assert "text/event-stream" in r.headers.get("Content-Type", "")
