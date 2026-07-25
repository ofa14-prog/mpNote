from fastapi.testclient import TestClient

from mynote.config import Settings
from mynote.interfaces.app import create_app


def _client() -> TestClient:
    # Force in-memory persistence (no Redis) for a hermetic test.
    settings = Settings(redis_url="", openrouter_api_key="")
    return TestClient(create_app(settings))


def test_health_reports_provider():
    with _client() as c:
        body = c.get("/health").json()
        assert body["status"] == "ok"
        assert body["llm_provider"] == "openrouter"
        assert body["llm_configured"] is False


def test_recent_notes_empty_by_default():
    with _client() as c:
        assert c.get("/notes").json() == []


def test_unknown_job_is_404():
    with _client() as c:
        assert c.get("/jobs/does-not-exist").status_code == 404


def test_malformed_url_is_rejected():
    with _client() as c:
        assert c.post("/jobs", json={"url": "not-a-url"}).status_code == 422


def test_export_missing_note_is_404():
    with _client() as c:
        assert c.get("/notes/none/export?format=md").status_code == 404


def test_search_empty_index_returns_empty_list():
    with _client() as c:
        assert c.get("/search?q=anything").json() == []


def test_search_requires_query():
    with _client() as c:
        assert c.get("/search").status_code == 422


def test_collection_lifecycle_via_api():
    with _client() as c:
        created = c.post("/collections", json={"name": "Physics"})
        assert created.status_code == 201
        cid = created.json()["id"]
        assert created.json()["note_count"] == 0

        assert any(x["id"] == cid for x in c.get("/collections").json())

        detail = c.get(f"/collections/{cid}")
        assert detail.status_code == 200
        assert detail.json()["notes"] == []

        # Adding a non-existent note is a 404.
        assert c.post(f"/collections/{cid}/notes", json={"note_id": "ghost"}).status_code == 404

        assert c.delete(f"/collections/{cid}").status_code == 204
        assert c.get(f"/collections/{cid}").status_code == 404


def test_versions_of_missing_note_is_404():
    with _client() as c:
        assert c.get("/notes/none/versions").status_code == 404
