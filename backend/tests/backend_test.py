"""Backend tests for AI Dating Coach."""
import os
import time
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://love-ai-hub.preview.emergentagent.com").rstrip("/")
ADMIN_PASSWORD = "Banzai1989"
API = f"{BASE_URL}/api"

session = requests.Session()
session.headers.update({"Content-Type": "application/json"})


@pytest.fixture(scope="session")
def token():
    r = session.post(f"{API}/auth/login", json={"password": ADMIN_PASSWORD}, timeout=30)
    assert r.status_code == 200, f"Login failed: {r.status_code} {r.text}"
    return r.json()["token"]


@pytest.fixture(scope="session")
def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


# ---------- Auth ----------
class TestAuth:
    def test_login_success(self):
        r = session.post(f"{API}/auth/login", json={"password": ADMIN_PASSWORD}, timeout=30)
        assert r.status_code == 200
        data = r.json()
        assert "token" in data and isinstance(data["token"], str) and len(data["token"]) > 10

    def test_login_wrong_password(self):
        r = session.post(f"{API}/auth/login", json={"password": "wrong"}, timeout=30)
        assert r.status_code == 401

    def test_verify_valid_token(self, auth_headers):
        r = requests.get(f"{API}/auth/verify", headers=auth_headers, timeout=30)
        assert r.status_code == 200
        assert r.json().get("ok") is True

    def test_verify_no_token(self):
        r = requests.get(f"{API}/auth/verify", timeout=30)
        assert r.status_code == 401

    def test_verify_invalid_token(self):
        r = requests.get(f"{API}/auth/verify", headers={"Authorization": "Bearer invalid"}, timeout=30)
        assert r.status_code == 401


# ---------- Protected endpoint enforcement ----------
class TestProtected:
    @pytest.mark.parametrize("method,path", [
        ("GET", "/reports"),
        ("GET", "/reports/abc"),
        ("DELETE", "/reports/abc"),
        ("GET", "/stats"),
        ("POST", "/analyze"),
    ])
    def test_endpoint_requires_auth(self, method, path):
        r = requests.request(method, f"{API}{path}", timeout=30)
        assert r.status_code == 401, f"{method} {path} expected 401, got {r.status_code}"


# ---------- Analyze ----------
class TestAnalyze:
    def test_analyze_no_text_no_images(self, auth_headers):
        r = requests.post(
            f"{API}/analyze",
            headers=auth_headers,
            data={"mode": "conversation", "language": "pl"},
            timeout=30,
        )
        assert r.status_code == 400

    def test_analyze_invalid_mode(self, auth_headers):
        r = requests.post(
            f"{API}/analyze",
            headers=auth_headers,
            data={"mode": "bogus", "text": "hi", "language": "pl"},
            timeout=30,
        )
        assert r.status_code == 400

    def test_analyze_text_only_full_report(self, auth_headers):
        text = (
            "Cześć, mamy świetną rozmowę z Anią na Tinderze. Pisaliśmy o filmach i podróżach. "
            "Ja: 'Cześć Aniu! Jakie są twoje plany na weekend?'. "
            "Ania: 'Hej! Chyba kino i może jakaś kawa, a Ty?'. "
            "Ja: 'Też kino brzmi spoko, jakie filmy lubisz?'. "
            "Ania: 'Lubię thrillery i komedie romantyczne :)'."
        )
        r = requests.post(
            f"{API}/analyze",
            headers=auth_headers,
            data={
                "mode": "conversation",
                "contact_name": "Ania",
                "text": text,
                "language": "pl",
                "no_pressure": "true",
                "more_flirty": "false",
            },
            timeout=180,
        )
        assert r.status_code == 200, f"analyze failed: {r.status_code} {r.text[:500]}"
        data = r.json()
        assert "id" in data and "report" in data and "created_at" in data
        rep = data["report"]
        # required fields
        for key in [
            "title", "summary", "scores", "positive_signals", "negative_signals",
            "diagnosis", "next_step", "message_suggestions", "donts", "profile_tips",
        ]:
            assert key in rep, f"Missing field: {key}"
        # scores
        scores = rep["scores"]
        for k in [
            "response_chance", "interest", "meeting_chance", "chemistry",
            "ghosting_risk", "profile_strength", "photo_quality", "bio_quality",
        ]:
            assert k in scores and isinstance(scores[k], int)
            assert 0 <= scores[k] <= 100
        # message suggestions
        for v in ["safe", "casual", "flirty", "specific"]:
            assert v in rep["message_suggestions"]
            assert isinstance(rep["message_suggestions"][v], str)
        # arrays
        assert isinstance(rep["positive_signals"], list)
        assert isinstance(rep["negative_signals"], list)
        assert isinstance(rep["donts"], list)
        assert isinstance(rep["profile_tips"], list)

        # stash for later tests
        pytest.created_report_id = data["id"]


# ---------- Reports list/get/delete + stats ----------
class TestReports:
    def test_list_reports(self, auth_headers):
        r = requests.get(f"{API}/reports", headers=auth_headers, timeout=30)
        assert r.status_code == 200
        items = r.json()
        assert isinstance(items, list)
        if items:
            it = items[0]
            for k in ["id", "title", "contact_name", "mode", "language", "overall_score", "created_at"]:
                assert k in it

    def test_get_report(self, auth_headers):
        rid = getattr(pytest, "created_report_id", None)
        if not rid:
            pytest.skip("No report created in this run")
        r = requests.get(f"{API}/reports/{rid}", headers=auth_headers, timeout=30)
        assert r.status_code == 200
        doc = r.json()
        assert doc["id"] == rid
        assert "report" in doc
        assert "_id" not in doc

    def test_get_report_not_found(self, auth_headers):
        r = requests.get(f"{API}/reports/nonexistent-id-xyz", headers=auth_headers, timeout=30)
        assert r.status_code == 404

    def test_stats(self, auth_headers):
        r = requests.get(f"{API}/stats", headers=auth_headers, timeout=30)
        assert r.status_code == 200
        data = r.json()
        assert "total" in data and isinstance(data["total"], int)
        assert "avg_score" in data
        assert "last_created_at" in data

    def test_delete_report(self, auth_headers):
        rid = getattr(pytest, "created_report_id", None)
        if not rid:
            pytest.skip("No report created in this run")
        r = requests.delete(f"{API}/reports/{rid}", headers=auth_headers, timeout=30)
        assert r.status_code == 200
        # verify gone
        r2 = requests.get(f"{API}/reports/{rid}", headers=auth_headers, timeout=30)
        assert r2.status_code == 404

    def test_delete_report_not_found(self, auth_headers):
        r = requests.delete(f"{API}/reports/nonexistent-id", headers=auth_headers, timeout=30)
        assert r.status_code == 404
