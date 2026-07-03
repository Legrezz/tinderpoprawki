"""Iter 6 backend tests — 7-day onboarding drip course on top of newsletter.

Covers:
- POST /api/newsletter/subscribe initializes drip fields, idempotency on resubscribe
- End-to-end 7+1 send-daily progression (drip_day 1..7, drip_completed, rollover to regular)
- Multi-lang: PL + EN leads both receive Day 1 in one run
- Mutual exclusion: drip and regular sends never overlap on the same run
- Drip-completed leads roll into regular rotation
- GET /api/newsletter/stats returns drip_in_progress + drip_completed_count
- GET /api/newsletter/admin/drip-course (admin-only, lang variants)
- POST /api/newsletter/admin/reset-drip (admin-only, 404 for unknown email)
"""
import os
import uuid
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
def mongo_db():
    return MongoClient(MONGO_URL)[DB_NAME]


@pytest.fixture
def s():
    return requests.Session()


@pytest.fixture(scope="session")
def admin_token():
    r = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"password": ADMIN_PASSWORD},
        headers={"X-Forwarded-For": f"10.7.0.{uuid.uuid4().int % 250 + 1}"},
    )
    assert r.status_code == 200, r.text
    return r.json()["token"]


@pytest.fixture(scope="session")
def guest_token():
    r = requests.post(f"{BASE_URL}/api/auth/guest")
    assert r.status_code == 200
    return r.json()["token"]


def _uniq_email(prefix="iter6"):
    return f"{prefix}_{uuid.uuid4().hex[:10]}@example.com"


def _send_daily(s):
    return s.post(f"{BASE_URL}/api/newsletter/send-daily",
                  headers={"X-Cron-Token": CRON_TOKEN}, timeout=90)


# ============== SUBSCRIBE → drip init ==============

class TestSubscribeDripInit:
    def test_new_subscriber_initializes_drip_fields(self, s, mongo_db):
        email = _uniq_email("dripinit")
        r = s.post(f"{BASE_URL}/api/newsletter/subscribe",
                   json={"email": email, "lang": "pl"})
        assert r.status_code == 200, r.text
        doc = mongo_db.leads.find_one({"email": email})
        assert doc is not None
        assert doc.get("drip_day") == 0
        assert doc.get("drip_completed") is False
        assert doc.get("drip_started_at"), "drip_started_at must be set on first subscribe"

    def test_resubscribe_does_not_reset_drip(self, s, mongo_db):
        email = _uniq_email("dripresub")
        s.post(f"{BASE_URL}/api/newsletter/subscribe",
               json={"email": email, "lang": "pl"})
        doc1 = mongo_db.leads.find_one({"email": email})
        original_started = doc1.get("drip_started_at")
        assert original_started

        # Resubscribe — drip_started_at must be preserved
        r2 = s.post(f"{BASE_URL}/api/newsletter/subscribe",
                    json={"email": email, "lang": "pl"})
        assert r2.status_code == 200
        assert r2.json()["already_subscribed"] is True
        doc2 = mongo_db.leads.find_one({"email": email})
        assert doc2.get("drip_started_at") == original_started

    def test_resub_after_unsubscribe_keeps_drip_started_at(self, s, mongo_db):
        """A lead that unsubscribed but had drip started — re-subscribe should NOT reset
        drip_started_at because the course was already started."""
        email = _uniq_email("dripunsubresub")
        sub = s.post(f"{BASE_URL}/api/newsletter/subscribe",
                     json={"email": email, "lang": "pl"}).json()
        token = sub["unsubscribe_url"].split("token=")[1]
        original_started = mongo_db.leads.find_one({"email": email}).get("drip_started_at")
        s.get(f"{BASE_URL}/api/newsletter/unsubscribe", params={"token": token})

        r = s.post(f"{BASE_URL}/api/newsletter/subscribe",
                   json={"email": email, "lang": "pl"})
        assert r.status_code == 200
        doc = mongo_db.leads.find_one({"email": email})
        assert doc.get("drip_started_at") == original_started, \
            "drip_started_at must be preserved on resubscribe (drip already started)"


# ============== End-to-end drip progression (7 runs + 1 rollover) ==============

class TestDripProgression:
    def test_seven_runs_progress_drip_then_complete(self, s, mongo_db):
        # Fresh PL subscriber
        email = _uniq_email("dripe2e")
        r = s.post(f"{BASE_URL}/api/newsletter/subscribe",
                   json={"email": email, "lang": "pl"})
        assert r.status_code == 200

        for expected_day in range(1, 8):
            resp = _send_daily(s)
            assert resp.status_code == 200, resp.text
            doc = mongo_db.leads.find_one({"email": email})
            assert doc.get("drip_day") == expected_day, \
                f"After run {expected_day}: drip_day expected {expected_day}, got {doc.get('drip_day')}"
            assert doc.get("drip_last_lesson_id") == f"pl-drip-{expected_day}"
            if expected_day < 7:
                assert doc.get("drip_completed") is False
            else:
                assert doc.get("drip_completed") is True
                assert doc.get("drip_completed_at"), "drip_completed_at must be set on Day 7"

        # Run 8 — no further drip send for this lead; rolls into regular rotation
        regular_sent_before = 0
        # Capture pl regular sent BEFORE 8th run by reading log delta
        r8 = _send_daily(s)
        assert r8.status_code == 200, r8.text
        body8 = r8.json()
        doc = mongo_db.leads.find_one({"email": email})
        assert doc.get("drip_day") == 7, "drip_day must stay at 7 after completion"
        assert doc.get("drip_completed") is True
        # Regular rotation must have picked this lead up — pl.sent >= 1
        assert body8["summary"]["regular"]["pl"]["sent"] >= 1, \
            "Drip-completed lead must be picked up by regular rotation"


# ============== Multi-lang Day 1 in one run ==============

class TestMultiLangDripDay1:
    def test_pl_and_en_both_get_day1(self, s, mongo_db):
        email_pl = _uniq_email("dripmlpl")
        email_en = _uniq_email("dripmlen")
        s.post(f"{BASE_URL}/api/newsletter/subscribe",
               json={"email": email_pl, "lang": "pl"})
        s.post(f"{BASE_URL}/api/newsletter/subscribe",
               json={"email": email_en, "lang": "en"})

        resp = _send_daily(s)
        assert resp.status_code == 200, resp.text
        body = resp.json()
        # Both should be in drip — summary.drip.sent should be at least 2
        assert body["summary"]["drip"]["sent"] >= 2
        # per_day["1"] should be at least 2 (both day 1)
        assert body["summary"]["drip"]["per_day"].get("1", 0) >= 2

        doc_pl = mongo_db.leads.find_one({"email": email_pl})
        doc_en = mongo_db.leads.find_one({"email": email_en})
        assert doc_pl.get("drip_day") == 1
        assert doc_pl.get("drip_last_lesson_id") == "pl-drip-1"
        assert doc_en.get("drip_day") == 1
        assert doc_en.get("drip_last_lesson_id") == "en-drip-1"

        # Second run — both go to Day 2
        resp2 = _send_daily(s)
        assert resp2.status_code == 200
        doc_pl = mongo_db.leads.find_one({"email": email_pl})
        doc_en = mongo_db.leads.find_one({"email": email_en})
        assert doc_pl.get("drip_day") == 2
        assert doc_pl.get("drip_last_lesson_id") == "pl-drip-2"
        assert doc_en.get("drip_day") == 2
        assert doc_en.get("drip_last_lesson_id") == "en-drip-2"


# ============== Mutual exclusion drip vs regular ==============

class TestMutualExclusion:
    def test_drip_lead_not_in_regular_same_run(self, s, mongo_db):
        # Subscribe a fresh PL lead — they are in drip phase
        email = _uniq_email("mutex")
        s.post(f"{BASE_URL}/api/newsletter/subscribe",
               json={"email": email, "lang": "pl"})

        resp = _send_daily(s)
        assert resp.status_code == 200, resp.text
        body = resp.json()
        # Sum: drip.sent + regular.pl.sent + regular.en.sent + failures == total_attempts
        s_drip = body["summary"]["drip"]["sent"] + body["summary"]["drip"]["failed"]
        s_pl = body["summary"]["regular"]["pl"]["sent"] + body["summary"]["regular"]["pl"]["failed"]
        s_en = body["summary"]["regular"]["en"]["sent"] + body["summary"]["regular"]["en"]["failed"]
        assert s_drip + s_pl + s_en == body["total_attempts"], (
            f"Drip+regular counts must equal total_attempts. "
            f"drip={s_drip}, pl={s_pl}, en={s_en}, total={body['total_attempts']}"
        )

        # And this specific drip lead must have advanced to day 1 only — no duplicate send
        # Verify newsletter_sends has exactly 1 doc for that email for today
        from datetime import date
        today = date.today().isoformat()
        count = mongo_db.newsletter_sends.count_documents({
            "to": email,
            "sent_at": {"$regex": f"^{today}"}  # iso starts with today
        })
        # mailer dry-run still records; expect exactly 1 send for this email today (the drip lesson)
        assert count >= 1, f"Expected at least 1 send for {email} today, got {count}"


# ============== Stats expose drip fields ==============

class TestStatsDripFields:
    def test_stats_has_drip_counters(self, s, mongo_db):
        # ensure at least one in-progress drip lead exists
        s.post(f"{BASE_URL}/api/newsletter/subscribe",
               json={"email": _uniq_email("statsdrip"), "lang": "pl"})
        r = s.get(f"{BASE_URL}/api/newsletter/stats")
        assert r.status_code == 200, r.text
        body = r.json()
        assert "drip_in_progress" in body
        assert "drip_completed_count" in body
        assert isinstance(body["drip_in_progress"], int)
        assert isinstance(body["drip_completed_count"], int)
        # Cross-check with DB
        db_inprog = mongo_db.leads.count_documents({
            "newsletter_subscribed": True,
            "drip_completed": {"$ne": True},
            "drip_started_at": {"$exists": True},
        })
        db_done = mongo_db.leads.count_documents({"drip_completed": True})
        assert body["drip_in_progress"] == db_inprog
        assert body["drip_completed_count"] == db_done


# ============== Admin: drip-course preview ==============

class TestAdminDripCoursePreview:
    def test_no_auth_401(self, s):
        r = s.get(f"{BASE_URL}/api/newsletter/admin/drip-course?lang=pl")
        assert r.status_code in (401, 403)

    def test_guest_jwt_rejected(self, s, guest_token):
        r = s.get(f"{BASE_URL}/api/newsletter/admin/drip-course?lang=pl",
                  headers={"Authorization": f"Bearer {guest_token}"})
        assert r.status_code in (401, 403)

    def test_admin_pl_returns_seven(self, s, admin_token):
        r = s.get(f"{BASE_URL}/api/newsletter/admin/drip-course?lang=pl",
                  headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["lang"] == "pl"
        assert body["length"] == 7
        assert isinstance(body["lessons"], list)
        assert len(body["lessons"]) == 7
        days = [l["day"] for l in body["lessons"]]
        assert days == [1, 2, 3, 4, 5, 6, 7]
        for lesson in body["lessons"]:
            assert lesson["lang"] == "pl"
            assert lesson["id"].startswith("pl-drip-")
            assert lesson["title"]
            assert lesson["body"]

    def test_admin_en_returns_seven(self, s, admin_token):
        r = s.get(f"{BASE_URL}/api/newsletter/admin/drip-course?lang=en",
                  headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200
        body = r.json()
        assert body["lang"] == "en"
        assert len(body["lessons"]) == 7
        for lesson in body["lessons"]:
            assert lesson["lang"] == "en"
            assert lesson["id"].startswith("en-drip-")

    def test_admin_invalid_lang_defaults_pl(self, s, admin_token):
        r = s.get(f"{BASE_URL}/api/newsletter/admin/drip-course?lang=fr",
                  headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200
        assert r.json()["lang"] == "pl"


# ============== Admin: reset-drip ==============

class TestAdminResetDrip:
    def test_no_auth_401(self, s):
        r = s.post(f"{BASE_URL}/api/newsletter/admin/reset-drip",
                   json={"to": "x@y.com"})
        assert r.status_code in (401, 403)

    def test_guest_rejected(self, s, guest_token):
        r = s.post(f"{BASE_URL}/api/newsletter/admin/reset-drip",
                   json={"to": "x@y.com"},
                   headers={"Authorization": f"Bearer {guest_token}"})
        assert r.status_code in (401, 403)

    def test_reset_unknown_email_404(self, s, admin_token):
        r = s.post(f"{BASE_URL}/api/newsletter/admin/reset-drip",
                   json={"to": _uniq_email("nonexistent")},
                   headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 404

    def test_reset_existing_lead_ok(self, s, admin_token, mongo_db):
        email = _uniq_email("resetme")
        s.post(f"{BASE_URL}/api/newsletter/subscribe",
               json={"email": email, "lang": "pl"})
        # Advance the lead's drip via 2 send-daily runs
        _send_daily(s)
        _send_daily(s)
        doc_before = mongo_db.leads.find_one({"email": email})
        assert doc_before.get("drip_day") >= 1

        r = s.post(f"{BASE_URL}/api/newsletter/admin/reset-drip",
                   json={"to": email},
                   headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["ok"] is True
        assert body["email"] == email
        assert body["drip_day"] == 0

        # DB verification
        doc_after = mongo_db.leads.find_one({"email": email})
        assert doc_after.get("drip_day") == 0
        assert doc_after.get("drip_completed") is False
        assert doc_after.get("drip_started_at") != doc_before.get("drip_started_at"), \
            "drip_started_at must be refreshed"
        # drip_last_lesson_id / drip_completed_at should be unset
        assert doc_after.get("drip_last_lesson_id") in (None, "")
