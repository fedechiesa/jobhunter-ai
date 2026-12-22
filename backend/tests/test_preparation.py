import pytest

from tests.test_cv import reviewed_payload, upload

pytestmark = pytest.mark.integration


def application_url(client, payload):
    job = client.post(
        "/jobs",
        json={
            **payload,
            "required_skills": ["python", "sql", "react"],
            "experience_years": 2,
            "description": "Python, SQL and React. Intermediate English required.",
        },
    ).json()
    item = client.post("/applications", json={"job_id": job["id"]}).json()
    return f"/applications/{item['id']}"


def test_selecting_another_cv_preserves_drafts_and_invalidates_approval(db_client, job_payload):
    from tests.pdf_helpers import make_pdf

    first = upload(db_client).json()
    url = application_url(db_client, job_payload)
    basis = db_client.get(url + "/preparation").json()
    draft = db_client.post(
        url + "/drafts",
        json={
            "title": "Reviewed version",
            "body": "Human review required",
            "basis_hash": basis["basis_hash"],
        },
    ).json()
    second = db_client.post(
        "/cv?append=true&language=en&label=English",
        content=make_pdf(),
        headers={"Content-Type": "application/pdf", "If-Match": "none"},
    ).json()
    assert db_client.get(url + "/drafts").json()[0]["id"] == draft["id"]
    assert db_client.patch(url, json={"cv_id": second["id"]}).status_code == 200
    assert db_client.get(url + "/preparation").json()["cv_revision"] == second["revision"]
    assert db_client.get(url + "/drafts").json()[0]["stale"] is True
    assert db_client.get("/cv").json()["revision"] == first["revision"]
    assert db_client.patch(url, json={"cv_id": 999999}).status_code == 422


def test_evidence_distinguishes_projects_pending_facts_and_paid_years(db_client, job_payload):
    profile = {
        "skills": ["python", "react"],
        "experience_years": 0,
        "professional": {
            "skills": [{"name": "python", "confirmation": "user_confirmed"}, {"name": "react"}],
            "projects": [
                {
                    "name": "Proyecto academico ficticio",
                    "description": "Analisis con SQL",
                    "technologies": ["sql"],
                    "confirmation": "user_confirmed",
                }
            ],
            "languages": [{"name": "English", "level": "basic", "confirmation": "user_confirmed"}],
        },
    }
    db_client.put("/profile", json=profile)
    url = application_url(db_client, job_payload)
    preview = upload(db_client).json()
    before = db_client.get(url + "/preparation").json()
    statuses = {item["requirement"]: item["status"] for item in before["requirements"]}
    assert statuses["python"] == "accredited"
    assert statuses["sql"] == "partial"
    assert statuses["react"] == "unknown"
    assert statuses["Experiencia profesional remunerada"] == "missing"
    assert before["skill_score"] == 33.33
    assert "Persona Ejemplo" not in before["suggested_body"]
    assert "Asistente comercial" not in before["suggested_body"]
    assert before["relevant_projects"][0]["source"] == "profile"
    payload = reviewed_payload(preview, {"Persona Ejemplo", "python", "sql"})
    language = next(fact for fact in payload["facts"] if fact["kind"] == "language")
    language.update(label="English", level="advanced", confirmed=True)
    assert db_client.put("/cv/review", json=payload).status_code == 200
    after = db_client.get(url + "/preparation").json()
    assert after["conflicts"]
    assert (
        next(item for item in after["requirements"] if item["requirement"] == "Inglés")["status"]
        == "unknown"
    )
    assert "Persona Ejemplo" in after["presentation"]
    assert "Inglés avanzado" not in after["suggested_body"]
    assert db_client.get("/profile").json()["experience_years"] == 0
    assert db_client.get("/profile").json()["professional"]["languages"][0]["level"] == "basic"


def test_draft_versions_approval_edits_and_stale_evidence(db_client, job_payload):
    db_client.put(
        "/profile",
        json={
            "skills": ["python"],
            "professional": {"skills": [{"name": "python", "confirmation": "user_confirmed"}]},
        },
    )
    url = application_url(db_client, job_payload)
    preparation = db_client.get(url + "/preparation").json()
    payload = {
        "title": "Presentacion uno",
        "body": preparation["presentation"],
        "basis_hash": preparation["basis_hash"],
    }
    first = db_client.post(url + "/drafts", json=payload).json()
    assert first["approved_at"] is None and first["stale"] is False
    assert db_client.post(url + "/drafts", json=payload).json()["id"] == first["id"]
    second = db_client.post(url + "/drafts", json={**payload, "title": "Otra version"}).json()
    assert second["id"] != first["id"]
    approved = db_client.patch(
        url + f"/drafts/{first['id']}",
        json={"expected_updated_at": first["updated_at"], "approve": True},
    ).json()
    assert approved["approved_at"]
    assert (
        db_client.patch(
            url + f"/drafts/{first['id']}",
            json={"expected_updated_at": first["updated_at"], "body": "Edicion obsoleta"},
        ).status_code
        == 409
    )
    edited = db_client.patch(
        url + f"/drafts/{first['id']}",
        json={
            "expected_updated_at": approved["updated_at"],
            "body": "Texto editado por el usuario",
        },
    ).json()
    assert edited["approved_at"] is None
    db_client.put("/profile", json={"skills": []})
    assert all(draft["stale"] for draft in db_client.get(url + "/drafts").json())
    assert db_client.post(url + "/drafts", json=payload).status_code == 409
    assert (
        db_client.patch(
            url + f"/drafts/{first['id']}",
            json={"expected_updated_at": edited["updated_at"], "approve": True},
        ).status_code
        == 409
    )
    assert db_client.get(url + "/drafts").json()[1]["body"] == "Texto editado por el usuario"
    assert db_client.delete(url + f"/drafts/{second['id']}").status_code == 200
    assert len(db_client.get(url + "/drafts").json()) == 1


def test_no_profile_keeps_absent_facts_unknown_and_checks_draft_ownership(db_client, job_payload):
    url = application_url(db_client, job_payload)
    result = db_client.get(url + "/preparation").json()
    assert result["skill_score"] == 0
    assert not result["relevant_projects"]
    assert "años de experiencia" not in result["presentation"]
    draft = db_client.post(
        url + "/drafts",
        json={
            "title": "Prueba",
            "body": result["presentation"],
            "basis_hash": result["basis_hash"],
        },
    ).json()
    other = application_url(
        db_client, {**job_payload, "title": "Other opportunity", "url": "https://example.com/other"}
    )
    assert (
        db_client.patch(
            other + f"/drafts/{draft['id']}",
            json={"expected_updated_at": draft["updated_at"], "body": "Other"},
        ).status_code
        == 404
    )
    assert db_client.get("/applications/999999/preparation").status_code == 404
