import pytest
from sqlalchemy import select

from app.models import JobPosting

pytestmark = pytest.mark.integration


def test_application_lifecycle_is_independent_from_jobs_and_profile(db_client, job_payload):
    job = db_client.post("/jobs", json=job_payload).json()
    assert db_client.get("/applications").json() == []
    assert db_client.get("/profile").status_code == 404
    created = db_client.post("/applications", json={"job_id": job["id"]})
    assert created.status_code == 200
    item = created.json()
    assert item["status"] == "saved"
    assert item["applied_on"] is None
    url = f"/applications/{item['id']}"

    for status in ("review", "ready", "applied", "interview", "rejected", "closed"):
        response = db_client.patch(url, json={"status": status})
        assert response.status_code == 200
        assert response.json()["status"] == status
        assert response.json()["applied_on"] is None

    fields = {
        "applied_on": "2026-11-03",
        "next_action_on": "2026-11-10",
        "next_action": "Revisar respuesta",
        "notes": "Nota privada de prueba",
        "draft": "Borrador ficticio",
    }
    saved = db_client.patch(url, json=fields).json()
    assert saved["history"][0]["previous_status"] == "closed"
    assert set(saved["history"][0]["changed_fields"]) == set(fields)
    assert saved["history"][-1]["previous_status"] is None
    assert saved["history"][-2]["previous_status"] == "saved"
    assert db_client.patch(url, json=fields).json() == saved
    assert db_client.post("/applications", json={"job_id": job["id"]}).json()["id"] == item["id"]
    assert db_client.get(url).json() == saved
    summary = db_client.get("/applications").json()
    assert len(summary) == 1
    assert summary[0]["next_action"] == fields["next_action"]
    assert "draft" not in summary[0] and "notes" not in summary[0]
    assert db_client.patch(url, json={"applied_on": None}).json()["applied_on"] is None
    assert db_client.get(f"/jobs/{job['id']}").json() == job
    assert db_client.get("/profile").status_code == 404


def test_application_dedup_uses_exact_opportunity_even_if_alias_changes(
    db_client, db_session, job_payload
):
    job_id = db_client.post("/jobs", json=job_payload).json()["id"]
    alias_id = db_client.post(
        "/jobs", json={**job_payload, "url": f"{job_payload['url']}?utm_source=test"}
    ).json()["id"]
    alias = db_session.get(JobPosting, alias_id)
    alias.duplicate_of_id = job_id
    db_session.commit()
    item = db_client.post("/applications", json={"job_id": alias_id}).json()
    assert item["job"]["id"] == job_id
    alias.duplicate_of_id = None
    db_session.get(JobPosting, job_id).availability = "potentially_inactive"
    db_session.commit()
    assert db_client.post("/applications", json={"job_id": alias_id}).json()["id"] == item["id"]
    assert db_client.post("/applications", json={"job_id": job_id}).json()["id"] == item["id"]
    assert len(db_client.get(f"/applications/{item['id']}").json()["history"]) == 1

    other_id = db_client.post("/jobs", json={**job_payload, "title": "Other title"}).json()["id"]
    assert db_client.post("/applications", json={"job_id": other_id}).json()["id"] != item["id"]
    assert len(db_client.get("/applications").json()) == 2
    assert len(db_session.scalars(select(JobPosting)).all()) == 3


def test_application_validation_and_linkless_job(db_client, job_payload):
    assert db_client.post("/applications", json={"job_id": 999999}).status_code == 404
    assert db_client.get("/applications/999999").status_code == 404
    assert db_client.patch("/applications/999999", json={"status": "closed"}).status_code == 404
    job_id = db_client.post("/jobs", json={**job_payload, "url": None}).json()["id"]
    item = db_client.post("/applications", json={"job_id": job_id}).json()
    assert item["job"]["url"] is None
    assert db_client.post("/applications", json={"job_id": job_id}).json() == item
    url = f"/applications/{item['id']}"
    for data in (
        {"status": "sent"},
        {"status": None},
        {"applied_on": "tomorrow"},
        {"job_id": 2},
        {"notes": None},
    ):
        assert db_client.patch(url, json=data).status_code == 422
    assert len(db_client.get(url).json()["history"]) == 1


def test_stale_edit_preserves_saved_notes_and_retry_is_idempotent(db_client, job_payload):
    job_id = db_client.post("/jobs", json=job_payload).json()["id"]
    item = db_client.post("/applications", json={"job_id": job_id}).json()
    url = f"/applications/{item['id']}"
    first_edit = {"notes": "Notas de la primera pestaña", "expected_updated_at": item["updated_at"]}
    saved = db_client.patch(url, json=first_edit).json()
    assert saved["notes"] == first_edit["notes"]
    assert db_client.patch(url, json=first_edit).json() == saved

    stale = {
        "notes": "Texto de una pestaña desactualizada",
        "expected_updated_at": item["updated_at"],
    }
    assert db_client.patch(url, json=stale).status_code == 409
    assert db_client.get(url).json() == saved
    assert (
        db_client.patch(url, json={"expected_updated_at": "2026-11-25T10:00:00"}).status_code == 422
    )
    latest = {"status": "review", "expected_updated_at": saved["updated_at"]}
    updated = db_client.patch(url, json=latest).json()
    assert updated["notes"] == first_edit["notes"]
    assert updated["history"][0]["changed_fields"] == ["status"]
