"""The officer routes: the key, the AI switch, and draft -> approve."""

from dataclasses import replace

from fastapi.testclient import TestClient

from app.config import load_settings
from app.main import create_app
from app.models import Draft, WarningText

TEXT = WarningText(level="alert", districts=[], en="e", si="s", ta="t", si_back="sb", ta_back="tb")


def client(officer_key: str = "") -> TestClient:
    return TestClient(create_app(replace(load_settings(), officer_key=officer_key)))


def test_officer_routes_need_the_key_once_set():
    api = client(officer_key="secret")
    assert api.get("/api/officer/warnings").status_code == 401
    assert api.get("/api/officer/warnings", headers={"X-Officer-Key": "secret"}).status_code == 200


def test_browsers_keep_the_web_app_but_always_check_for_a_new_page(tmp_path):
    (tmp_path / "_next/static").mkdir(parents=True)
    (tmp_path / "_next/static/app-1a2b.js").write_text("app")
    (tmp_path / "index.html").write_text("page")
    web = TestClient(create_app(replace(load_settings(), web_dir=str(tmp_path))))
    assert "immutable" in web.get("/_next/static/app-1a2b.js").headers["cache-control"]
    assert web.get("/").headers["cache-control"] == "no-cache"


def test_ai_routes_say_so_when_the_ai_is_off():
    response = client().post("/api/officer/drafts", json={})
    assert response.status_code == 503
    assert "GEMINI_API_KEY" in response.json()["detail"]


def test_a_draft_is_published_only_by_approval():
    api = client()
    api.app.state.container.drafter.from_gauges = lambda note: Draft(text=TEXT, source="test")  # stand-in for Gemini

    draft = api.post("/api/officer/drafts", json={}).json()
    assert draft["status"] == "draft"

    approved = api.post(
        f"/api/officer/warnings/{draft['id']}/approve", json={"officer": "Officer A", "text": TEXT.model_dump()}
    ).json()
    assert approved["status"] == "published"
    assert approved["approved_by"] == "Officer A"


def test_the_sender_sees_when_an_officer_has_seen_their_report():
    api = client()
    sent = api.post("/api/reports", json={"lat": 7, "lon": 80, "text": "water rising"}).json()
    assert api.get(f"/api/reports/{sent['id']}").json() == {"seen": False}

    api.post(f"/api/officer/reports/{sent['id']}/seen")
    assert api.get(f"/api/reports/{sent['id']}").json() == {"seen": True}
    assert api.post("/api/officer/reports/none/seen").status_code == 404
