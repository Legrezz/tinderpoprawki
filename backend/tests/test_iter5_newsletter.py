"""Iter 5 backend tests — Newsletter system.

Covers:
- POST /api/newsletter/subscribe (new + duplicate, lang default & validation, DB persistence)
- GET  /api/newsletter/unsubscribe (HTML render PL/EN, invalid token 404, DB flip)
- GET  /api/newsletter/stats (counts + pool sizes 8/8)
- POST /api/newsletter/send-daily (cron token auth: missing/wrong/valid, dry-run mode)
- POST /api/newsletter/admin/send-test (admin JWT required, guest/lead 403)
- POST /api/newsletter/admin/send-daily (admin JWT required)
- Tip rotation: two consecutive sends pick different tip IDs (pool fallback path)
- Regression: /api/leads + /api/auth/login still work
"""
import os
import uuid
import json
import requests
import pytest
from pymongo import MongoClient

BASE_URL = os.environ.get(
    "REACT_APP_BACKEND_URL",
    "https://tinder-vision-test.preview.emergentagent.com",
).rstrip("/")
ADMIN_PASSWORD = "Banzai1989"
CRON_TOKEN = "newsletter-cron-secret-change-me"
MONGO_URL = "mongodb://localhost:27017"
DB_NAME = "test_database"


@pytest.fixture(scope="session")
def db():
    return MongoClient(MONGO_URL)[DB_NAME]


@pytest.fixture
def s():
    return requests.Session()


@pytest.fixture(scope="session")
def admin_token():
    # Use unique IP to avoid rate-limit pollution
    r = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"password": ADMIN_PASSWORD},
        headers={"X-Forwarded-For": f"10.5.0.{uuid.uuid4().int % 250 + 1}"},
    )
    assert r.status_code == 200, r.text
    return r.json()["token"]


@pytest.fixture(scope="session")
def guest_token():
    r = requests.post(f"{BASE_URL}/api/auth/guest")
    assert r.status_code == 200
    return r.json()["token"]


def _uniq_email(prefix="testnl"):
    return f"{prefix}_{uuid.uuid4().hex[:10]}@example.com"


# ============== SUBSCRIBE ==============

class TestSubscribe:
    def test_new_subscriber_returns_ok(self, s, db):
        email = _uniq_email()
        r = s.post(f"{BASE_URL}/api/newsletter/subscribe",
                   json={"email": email, "lang": "pl"})
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["ok"] is True
        assert body["already_subscribed"] is False
        assert "unsubscribe_url" in body
        assert "/api/newsletter/unsubscribe?token=" in body["unsubscribe_url"]
        # DB
        doc = db.leads.find_one({"email": email})
        assert doc is not None
        assert doc.get("newsletter_subscribed") is True
        assert doc.get("newsletter_lang") == "pl"
        assert doc.get("unsubscribe_token", "").startswith("u_")

    def test_duplicate_subscribe_returns_already(self, s):
        email = _uniq_email()
        r1 = s.post(f"{BASE_URL}/api/newsletter/subscribe", json={"email": email, "lang": "pl"})
        assert r1.status_code == 200 and r1.json()["already_subscribed"] is False
        r2 = s.post(f"{BASE_URL}/api/newsletter/subscribe", json={"email": email, "lang": "pl"})
        assert r2.status_code == 200
        assert r2.json()["already_subscribed"] is True
        # Same unsubscribe URL returned
        assert r1.json()["unsubscribe_url"] == r2.json()["unsubscribe_url"]

    def test_lang_en(self, s, db):
        email = _uniq_email("en")
        r = s.post(f"{BASE_URL}/api/newsletter/subscribe", json={"email": email, "lang": "en"})
        assert r.status_code == 200
        doc = db.leads.find_one({"email": email})
        assert doc.get("newsletter_lang") == "en"

    def test_lang_invalid_defaults_to_pl(self, s, db):
        email = _uniq_email("badlang")
        r = s.post(f"{BASE_URL}/api/newsletter/subscribe",
                   json={"email": email, "lang": "fr"})
        assert r.status_code == 200
        doc = db.leads.find_one({"email": email})
        assert doc.get("newsletter_lang") == "pl"

    def test_lang_missing_defaults_to_pl(self, s, db):
        email = _uniq_email("nolang")
        r = s.post(f"{BASE_URL}/api/newsletter/subscribe", json={"email": email})
        assert r.status_code == 200
        doc = db.leads.find_one({"email": email})
        assert doc.get("newsletter_lang") == "pl"

    def test_invalid_email_422(self, s):
        r = s.post(f"{BASE_URL}/api/newsletter/subscribe",
                   json={"email": "not-an-email", "lang": "pl"})
        assert r.status_code == 422


# ============== UNSUBSCRIBE ==============

class TestUnsubscribe:
    def test_unsubscribe_pl_html(self, s, db):
        email = _uniq_email("unsubpl")
        sub = s.post(f"{BASE_URL}/api/newsletter/subscribe",
                     json={"email": email, "lang": "pl"}).json()
        token = sub["unsubscribe_url"].split("token=")[1]
        r = s.get(f"{BASE_URL}/api/newsletter/unsubscribe", params={"token": token})
        assert r.status_code == 200
        assert "text/html" in r.headers.get("Content-Type", "")
        assert "Wypisano" in r.text
        # DB flip
        doc = db.leads.find_one({"email": email})
        assert doc.get("newsletter_subscribed") is False
        assert doc.get("unsubscribed_at")

    def test_unsubscribe_en_html(self, s):
        email = _uniq_email("unsuben")
        sub = s.post(f"{BASE_URL}/api/newsletter/subscribe",
                     json={"email": email, "lang": "en"}).json()
        token = sub["unsubscribe_url"].split("token=")[1]
        r = s.get(f"{BASE_URL}/api/newsletter/unsubscribe", params={"token": token})
        assert r.status_code == 200
        assert "Unsubscribed" in r.text

    def test_unsubscribe_invalid_token_404(self, s):
        r = s.get(f"{BASE_URL}/api/newsletter/unsubscribe",
                  params={"token": "u_invalid_xxxxxxxxxxxx"})
        assert r.status_code == 404
        assert "text/html" in r.headers.get("Content-Type", "")


# ============== STATS ==============

class TestStats:
    def test_stats_shape(self, s):
        # ensure at least one subscriber exists
        s.post(f"{BASE_URL}/api/newsletter/subscribe",
               json={"email": _uniq_email("statseed"), "lang": "pl"})
        r = s.get(f"{BASE_URL}/api/newsletter/stats")
        assert r.status_code == 200, r.text
        body = r.json()
        assert "subscribed_count" in body
        assert "total_leads" in body
        assert "last_send" in body
        assert body["pool_size_pl"] == 8
        assert body["pool_size_en"] == 8
        assert isinstance(body["subscribed_count"], int)
        assert body["subscribed_count"] >= 1


# ============== SEND-DAILY (cron) ==============

class TestSendDailyCron:
    def test_missing_token_401(self, s):
        r = s.post(f"{BASE_URL}/api/newsletter/send-daily")
        assert r.status_code == 401

    def test_wrong_token_401(self, s):
        r = s.post(f"{BASE_URL}/api/newsletter/send-daily",
                   headers={"X-Cron-Token": "totally-wrong"})
        assert r.status_code == 401

    def test_valid_token_runs_dry_run(self, s, db):
        # ensure at least 1 PL + 1 EN subscriber exist
        s.post(f"{BASE_URL}/api/newsletter/subscribe",
               json={"email": _uniq_email("cronpl"), "lang": "pl"})
        s.post(f"{BASE_URL}/api/newsletter/subscribe",
               json={"email": _uniq_email("cronen"), "lang": "en"})

        r = s.post(f"{BASE_URL}/api/newsletter/send-daily",
                   headers={"X-Cron-Token": CRON_TOKEN}, timeout=60)
        assert r.status_code == 200, r.text
        body = r.json()
        assert "date" in body
        assert "tips" in body
        assert "pl" in body["tips"] and "en" in body["tips"]
        for lang in ("pl", "en"):
            t = body["tips"][lang]
            assert t.get("id")
            assert t.get("title")
            assert t.get("topic")
            assert t.get("source") in {"ai", "pool"}
        assert "summary" in body
        # iter6: summary now nests under .regular.{lang} (drip leads are excluded)
        reg = body["summary"].get("regular", body["summary"])
        assert reg["pl"]["sent"] + body["summary"].get("drip", {}).get("sent", 0) >= 1
        assert reg["en"]["sent"] + body["summary"].get("drip", {}).get("sent", 0) >= 1
        assert body.get("total_attempts", 0) >= 2
        # DB: newsletter_log doc exists with today's date
        log = db.newsletter_log.find_one(sort=[("ran_at", -1)])
        assert log is not None
        assert log.get("date") == body["date"]
        # DB: newsletter_sends has dry-run records
        dry = db.newsletter_sends.count_documents({"status": "dry-run"})
        assert dry >= 2


# ============== TIP ROTATION ==============

class TestTipRotation:
    def test_two_sends_different_tip_ids(self, s, db):
        # seed at least 1 PL subscriber
        s.post(f"{BASE_URL}/api/newsletter/subscribe",
               json={"email": _uniq_email("rotpl"), "lang": "pl"})
        r1 = s.post(f"{BASE_URL}/api/newsletter/send-daily",
                    headers={"X-Cron-Token": CRON_TOKEN}, timeout=60)
        assert r1.status_code == 200
        tip1_pl = r1.json()["tips"]["pl"]["id"]
        r2 = s.post(f"{BASE_URL}/api/newsletter/send-daily",
                    headers={"X-Cron-Token": CRON_TOKEN}, timeout=60)
        assert r2.status_code == 200
        tip2_pl = r2.json()["tips"]["pl"]["id"]
        # If both fell back to pool, they MUST differ (rotation skips last-30 used)
        # If AI returned (different ids each time), they should also differ.
        assert tip1_pl != tip2_pl, f"Tip rotation broken: both runs returned {tip1_pl}"


# ============== ADMIN ENDPOINTS ==============

class TestAdminEndpoints:
    def test_send_test_requires_admin_no_header(self, s):
        r = s.post(f"{BASE_URL}/api/newsletter/admin/send-test",
                   json={"to": "x@y.com", "lang": "pl"})
        assert r.status_code in (401, 403)

    def test_send_test_rejects_guest_jwt(self, s, guest_token):
        r = s.post(f"{BASE_URL}/api/newsletter/admin/send-test",
                   json={"to": "x@y.com", "lang": "pl"},
                   headers={"Authorization": f"Bearer {guest_token}"})
        assert r.status_code in (401, 403)

    def test_send_test_rejects_lead_jwt(self, s):
        # get a lead JWT
        email = _uniq_email("leadjwt")
        lr = s.post(f"{BASE_URL}/api/leads", json={"email": email})
        assert lr.status_code == 200
        lead_tok = lr.json().get("token")
        assert lead_tok
        r = s.post(f"{BASE_URL}/api/newsletter/admin/send-test",
                   json={"to": "x@y.com", "lang": "pl"},
                   headers={"Authorization": f"Bearer {lead_tok}"})
        assert r.status_code in (401, 403)

    def test_send_test_admin_ok(self, s, admin_token, db):
        target = _uniq_email("adminsend")
        r = s.post(f"{BASE_URL}/api/newsletter/admin/send-test",
                   json={"to": target, "lang": "pl"},
                   headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200, r.text
        body = r.json()
        assert body.get("tip_id")
        assert body.get("tip_title")
        assert body.get("status") == "dry-run"  # RESEND_API_KEY empty
        # DB: dry-run record for that recipient
        rec = db.newsletter_sends.find_one({"to": target})
        assert rec is not None
        assert rec.get("status") == "dry-run"

    def test_admin_send_daily_requires_admin(self, s):
        r = s.post(f"{BASE_URL}/api/newsletter/admin/send-daily")
        assert r.status_code in (401, 403)

    def test_admin_send_daily_ok(self, s, admin_token):
        # seed at least one
        s.post(f"{BASE_URL}/api/newsletter/subscribe",
               json={"email": _uniq_email("adminday"), "lang": "pl"})
        r = s.post(f"{BASE_URL}/api/newsletter/admin/send-daily",
                   headers={"Authorization": f"Bearer {admin_token}"},
                   timeout=60)
        assert r.status_code == 200, r.text
        body = r.json()
        assert "tips" in body and "summary" in body
        assert body["tips"]["pl"]["id"]


# ============== REGRESSION ==============

class TestRegression:
    def test_leads_still_works(self, s, db):
        email = _uniq_email("regr_lead")
        r = s.post(f"{BASE_URL}/api/leads", json={"email": email})
        assert r.status_code == 200
        body = r.json()
        assert body.get("ok") is True
        assert "token" in body
        assert db.leads.find_one({"email": email}) is not None

    def test_login_still_works(self, s):
        r = s.post(f"{BASE_URL}/api/auth/login",
                   json={"password": ADMIN_PASSWORD},
                   headers={"X-Forwarded-For": f"10.6.0.{uuid.uuid4().int % 250 + 1}"})
        assert r.status_code == 200
        assert r.json().get("expires_in") == 86400

    def test_root_still_works(self, s):
        r = s.get(f"{BASE_URL}/api/")
        assert r.status_code == 200
        assert r.json().get("ok") is True
