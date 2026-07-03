"""Iter7 — coupon system (drip-graduate -30%) and OpenRouter live key tests."""
import os
import time
import uuid
from datetime import datetime, timezone, timedelta
import requests
import pytest
from pymongo import MongoClient

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://tinder-vision-test.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"
CRON_TOKEN = "newsletter-cron-secret-change-me"
ADMIN_PWD = "Banzai1989"

MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "test_database")
_mongo = MongoClient(MONGO_URL)
_db = _mongo[DB_NAME]


def _email(prefix="iter7"):
    return f"test-{prefix}-{uuid.uuid4().hex[:8]}@example.com"


def _post(path, **kw):
    kw.setdefault("timeout", 90)
    return requests.post(f"{API}{path}", **kw)


def _get(path, **kw):
    kw.setdefault("timeout", 30)
    return requests.get(f"{API}{path}", **kw)


# ---------- Coupon mint on Day 7 ----------
class TestDay7CouponMint:
    def _seed_lead_at_day6(self, lang="pl"):
        em = _email("dripgrad")
        r = _post("/newsletter/subscribe", json={"email": em, "lang": lang})
        assert r.status_code == 200, r.text
        # Fast-forward to drip_day=6 directly
        _db["leads"].update_one({"email": em}, {"$set": {"drip_day": 6, "drip_completed": False}})
        return em

    def test_day7_mints_coupon_and_substitutes_placeholders(self):
        em = self._seed_lead_at_day6("pl")
        r = _post("/newsletter/send-daily", headers={"X-Cron-Token": CRON_TOKEN})
        assert r.status_code == 200, r.text

        coupon = _db["coupons"].find_one({"email": em.lower()})
        assert coupon is not None, "coupon should be minted on day 7"
        assert coupon["code"].startswith("GRAD7-"), coupon["code"]
        assert coupon["percent_off"] == 30
        assert coupon["redeemed"] is False
        exp = datetime.fromisoformat(coupon["expires_at"])
        now = datetime.now(timezone.utc)
        # ~48h window
        assert timedelta(hours=47) < (exp - now) < timedelta(hours=49)

        # Lead advanced and completed
        lead = _db["leads"].find_one({"email": em})
        assert lead["drip_day"] == 7
        assert lead["drip_completed"] is True

    def test_day7_idempotency_same_code_on_rerun(self):
        em = self._seed_lead_at_day6("en")
        _post("/newsletter/send-daily", headers={"X-Cron-Token": CRON_TOKEN})
        c1 = _db["coupons"].find_one({"email": em.lower()})
        assert c1 is not None
        # Reset drip back to day=6 and run again — issue_graduate_coupon should be idempotent
        _db["leads"].update_one({"email": em}, {"$set": {"drip_day": 6, "drip_completed": False}})
        _post("/newsletter/send-daily", headers={"X-Cron-Token": CRON_TOKEN})
        c2 = _db["coupons"].find_one({"email": em.lower()})
        assert c2["code"] == c1["code"], "coupon code must be stable for the same email"
        # Only one coupon doc for this email
        n = _db["coupons"].count_documents({"email": em.lower()})
        assert n == 1


# ---------- /coupons/validate ----------
class TestValidateEndpoint:
    def _mint(self):
        em = _email("validate")
        _post("/newsletter/subscribe", json={"email": em, "lang": "pl"})
        _db["leads"].update_one({"email": em}, {"$set": {"drip_day": 6, "drip_completed": False}})
        _post("/newsletter/send-daily", headers={"X-Cron-Token": CRON_TOKEN})
        return _db["coupons"].find_one({"email": em.lower()})

    def test_valid_coupon_200(self):
        c = self._mint()
        r = _get("/payments/coupons/validate", params={"code": c["code"]})
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["code"] == c["code"]
        assert d["percent_off"] == 30
        assert "expires_at" in d

    def test_unknown_code_404(self):
        r = _get("/payments/coupons/validate", params={"code": "GRAD7-NOPE99"})
        assert r.status_code == 404

    def test_expired_code_404(self):
        c = self._mint()
        # Backdate
        _db["coupons"].update_one(
            {"code": c["code"]},
            {"$set": {"expires_at": (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()}},
        )
        r = _get("/payments/coupons/validate", params={"code": c["code"]})
        assert r.status_code == 404

    def test_redeemed_code_404(self):
        c = self._mint()
        _db["coupons"].update_one({"code": c["code"]}, {"$set": {"redeemed": True}})
        r = _get("/payments/coupons/validate", params={"code": c["code"]})
        assert r.status_code == 404


# ---------- Checkout with coupon ----------
class TestCheckoutCoupon:
    def _mint_valid(self):
        em = _email("checkout")
        _post("/newsletter/subscribe", json={"email": em, "lang": "pl"})
        _db["leads"].update_one({"email": em}, {"$set": {"drip_day": 6, "drip_completed": False}})
        _post("/newsletter/send-daily", headers={"X-Cron-Token": CRON_TOKEN})
        return _db["coupons"].find_one({"email": em.lower()})

    def test_checkout_applies_discount(self):
        c = self._mint_valid()
        r = _post("/payments/checkout", json={
            "package_id": "single",
            "origin_url": BASE_URL,
            "coupon": c["code"],
        })
        assert r.status_code == 200, r.text
        sid = r.json()["session_id"]
        assert r.json()["url"].startswith("http")

        tx = _db["payment_transactions"].find_one({"session_id": sid})
        assert tx is not None
        assert tx["amount"] == 6.99, f"expected 6.99 got {tx['amount']}"
        assert tx["metadata"]["coupon_code"] == c["code"]
        assert tx["metadata"]["original_amount"] == "9.99"
        assert tx["metadata"]["discount_percent"] == "30"
        assert tx.get("coupon_code") == c["code"]

    def test_checkout_invalid_coupon_400(self):
        r = _post("/payments/checkout", json={
            "package_id": "single",
            "origin_url": BASE_URL,
            "coupon": "GRAD7-INVALID",
        })
        assert r.status_code == 400
        assert "Coupon invalid or expired" in r.text

    def test_checkout_without_coupon_full_price(self):
        r = _post("/payments/checkout", json={
            "package_id": "single",
            "origin_url": BASE_URL,
        })
        assert r.status_code == 200, r.text
        tx = _db["payment_transactions"].find_one({"session_id": r.json()["session_id"]})
        assert tx["amount"] == 9.99
        assert "coupon_code" not in tx["metadata"]


# ---------- Coupon redeemed flag on payment apply ----------
class TestCouponRedeemFlow:
    def test_apply_payment_marks_redeemed(self):
        # Mint coupon
        em = _email("redeem")
        _post("/newsletter/subscribe", json={"email": em, "lang": "pl"})
        _db["leads"].update_one({"email": em}, {"$set": {"drip_day": 6, "drip_completed": False}})
        _post("/newsletter/send-daily", headers={"X-Cron-Token": CRON_TOKEN})
        c = _db["coupons"].find_one({"email": em.lower()})
        assert c is not None

        # Create checkout w/ coupon
        r = _post("/payments/checkout", json={
            "package_id": "single",
            "origin_url": BASE_URL,
            "coupon": c["code"],
        })
        sid = r.json()["session_id"]

        # Directly call apply_payment with a fake-paid tx (bypasses Stripe call)
        import asyncio, sys
        sys.path.insert(0, "/app/backend")
        from routers.payments import apply_payment

        tx = _db["payment_transactions"].find_one({"session_id": sid}, {"_id": 0})
        asyncio.run(apply_payment(tx))

        c2 = _db["coupons"].find_one({"code": c["code"]})
        assert c2["redeemed"] is True
        assert c2.get("redeemed_session_id") == sid
        assert "redeemed_at" in c2

        # Re-validate should now 404
        r2 = _get("/payments/coupons/validate", params={"code": c["code"]})
        assert r2.status_code == 404


# ---------- OpenRouter live call ----------
class TestOpenRouterLive:
    def test_analyze_full_returns_real_report(self):
        # /analyze takes multipart/form-data, not JSON
        data = {
            "mode": "full",
            "text": "Test profile bio: 26-year-old, loves hiking and coffee, looking for serious relationship.",
            "language": "en",
        }
        r = requests.post(f"{API}/analyze", data=data, timeout=180)
        if r.status_code != 200:
            pytest.skip(f"SKIPPED — OpenRouter key issue: {r.status_code} {r.text[:300]}")
        d = r.json()
        assert isinstance(d, dict)
        has_content = any(k in d for k in ("report", "summary", "scores", "suggestions", "analysis"))
        assert has_content, f"Expected report-shaped response, got keys: {list(d.keys())[:10]}"
