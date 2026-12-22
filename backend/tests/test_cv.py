import subprocess

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.models import ApplicationDraft, MasterCV
from app.services.cv_extract import propose_facts
from tests.pdf_helpers import make_pdf


def upload(client, data=None, revision="none", **headers):
    return client.post(
        "/cv",
        content=data if data is not None else make_pdf(),
        headers={
            "Content-Type": "application/pdf",
            "If-Match": revision,
            **headers,
        },
    )


def reviewed_payload(cv, labels=None):
    facts = [
        {key: value for key, value in fact.items() if key not in {"evidence", "origin"}}
        for fact in cv["facts"]
    ]
    for fact in facts:
        fact["confirmed"] = labels is None or fact["label"] in labels
    return {"revision": cv["revision"], "expected_updated_at": cv["updated_at"], "facts": facts}


@pytest.mark.integration
def test_cv_library_appends_and_preserves_other_document(db_client, db_session):
    first = upload(db_client).json()
    second_response = db_client.post(
        "/cv?append=true&label=English&language=en",
        content=make_pdf(),
        headers={"Content-Type": "application/pdf", "If-Match": "none"},
    )
    assert second_response.status_code == 200
    second = second_response.json()
    assert second["id"] != first["id"] and second["language"] == "en"
    documents = db_client.get("/cv/documents").json()
    assert len(documents) == 2
    assert db_client.get("/cv").json()["revision"] == first["revision"]
    assert db_client.get(f"/cv?document_id={second['id']}").json()["revision"] == second["revision"]
    assert (
        db_client.delete(
            f"/cv?document_id={second['id']}", headers={"If-Match": second["revision"]}
        ).status_code
        == 200
    )
    assert db_session.get(MasterCV, 1).revision == first["revision"]


def test_data_cv_technologies_and_projects_stay_pending():
    facts = propose_facts(
        "Persona Ejemplo\nTecnologias\nPower BI, Excel, DAX y Python\n"
        "Proyectos\nTablero de practica con Power BI\n"
        "Experiencia laboral\nAsistente comercial"
    )
    assert {fact["label"] for fact in facts if fact["kind"] == "skill"} >= {
        "power bi",
        "excel",
        "dax",
        "python",
    }
    assert not any(fact["confirmed"] for fact in facts)
    assert next(fact for fact in facts if fact["kind"] == "project")["project_kind"] == "unknown"
    assert next(fact for fact in facts if fact["kind"] == "work")["paid"] is None


@pytest.mark.integration
def test_preview_confirmation_and_provenance_preserve_profile(db_client, db_session, caplog):
    saved_profile = db_client.put(
        "/profile",
        json={
            "skills": ["python"],
            "professional": {"skills": [{"name": "python", "confirmation": "user_confirmed"}]},
        },
    ).json()
    assert db_client.get("/cv").json() is None
    data = make_pdf()
    response = upload(
        db_client, data, **{"Content-Disposition": 'attachment; filename="../../private.pdf"'}
    )
    assert response.status_code == 200
    cv = response.json()
    assert cv["imported_at"] and cv["updated_at"]
    assert {fact["kind"] for fact in cv["facts"]} >= {
        "name",
        "skill",
        "education",
        "project",
        "work",
        "language",
    }
    assert not any(fact["confirmed"] for fact in cv["facts"])
    assert db_session.get(MasterCV, 1).pdf == data
    result = db_client.put("/cv/review", json=reviewed_payload(cv, {"python"}))
    assert result.status_code == 200
    assert [fact["label"] for fact in result.json()["facts"] if fact["confirmed"]] == ["python"]
    assert db_client.get("/profile").json() == saved_profile
    assert "Persona Ejemplo" not in caplog.text
    assert db_client.put("/cv/review", json=reviewed_payload(cv)).status_code == 409
    assert "pdf" not in result.json()
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.integration
@pytest.mark.parametrize("kind", ["invalid", "blank", "active", "encrypted", "bomb"])
def test_unsafe_pdf_is_rejected_without_replacing_cv(db_client, kind):
    cv = upload(db_client).json()
    data = b"%PDF-1.7 invalid %%EOF" if kind == "invalid" else make_pdf(**{kind: True})
    result = upload(db_client, data, cv["revision"])
    assert result.status_code == 422
    assert "app.alert" not in result.text and "Persona Ejemplo" not in result.text
    assert db_client.get("/cv").json() == cv


@pytest.mark.integration
def test_upload_limits_stale_revision_and_timeout(db_client, monkeypatch):
    assert upload(db_client, b"%PDF-" + b"x" * (5 * 1024 * 1024)).status_code == 413
    assert upload(db_client, **{"Content-Type": "text/plain"}).status_code == 415
    cv = upload(db_client).json()
    assert upload(db_client).status_code == 409
    assert db_client.delete("/cv", headers={"If-Match": "outdated"}).status_code == 409
    monkeypatch.setattr(
        "app.api.cv.subprocess.run",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            subprocess.TimeoutExpired("private-input", 12)
        ),
    )
    assert upload(db_client, revision=cv["revision"]).status_code == 422
    assert db_client.get("/cv").json() == cv


@pytest.mark.integration
def test_replacement_and_deletion_remove_cv_derivatives_only(db_client, db_session, job_payload):
    application = db_client.post(
        "/applications", json={"job_id": db_client.post("/jobs", json=job_payload).json()["id"]}
    ).json()
    url = f"/applications/{application['id']}"
    db_client.patch(
        url, json={"notes": "Preservar nota", "draft": "Borrador anterior", "status": "review"}
    )
    basis = db_client.get(url + "/preparation").json()["basis_hash"]
    original = db_client.post(
        url + "/drafts", json={"title": "Solo perfil", "body": "Antes del CV", "basis_hash": basis}
    ).json()
    cv = upload(db_client).json()
    basis = db_client.get(url + "/preparation").json()["basis_hash"]
    derived = db_client.post(
        url + "/drafts",
        json={"title": "CV uno", "body": "Texto derivado ficticio", "basis_hash": basis},
    ).json()
    assert derived["cv_revision"] == cv["revision"]
    replacement = upload(db_client, revision=cv["revision"]).json()
    assert replacement["revision"] != cv["revision"]
    assert db_session.get(ApplicationDraft, derived["id"]) is None
    basis = db_client.get(url + "/preparation").json()["basis_hash"]
    db_client.post(
        url + "/drafts",
        json={"title": "CV dos", "body": "Otro derivado ficticio", "basis_hash": basis},
    )
    assert db_client.delete("/cv", headers={"If-Match": replacement["revision"]}).status_code == 200
    assert db_client.get("/cv").json() is None
    assert db_session.scalar(select(func.count()).select_from(MasterCV)) == 0
    assert db_session.scalar(select(func.count()).select_from(ApplicationDraft)) == 1
    assert db_session.get(ApplicationDraft, original["id"]) is not None
    saved = db_client.get(url).json()
    assert (
        saved["notes"] == "Preservar nota"
        and saved["draft"] == "Borrador anterior"
        and saved["status"] == "review"
    )


@pytest.mark.integration
def test_review_validates_identity_and_does_not_accept_fake_pdf_evidence(db_client):
    cv = upload(db_client).json()
    payload = reviewed_payload(cv)
    payload["facts"][0]["evidence"] = "Untrusted replacement"
    assert db_client.put("/cv/review", json=payload).status_code == 422
    payload = reviewed_payload(cv)
    payload["facts"].append(payload["facts"][0])
    assert db_client.put("/cv/review", json=payload).status_code == 422


@pytest.mark.parametrize(
    "address,host,origin",
    [
        ("203.0.113.8", "127.0.0.1", None),
        ("127.0.0.1", "evil.example", None),
        ("127.0.0.1", "127.0.0.1", "https://evil.example"),
    ],
)
def test_private_endpoints_reject_remote_access(application, address, host, origin):
    headers = {"Origin": origin} if origin else {}
    with TestClient(application, base_url=f"http://{host}", client=(address, 50000)) as client:
        for path in ("/cv", "/profile", "/applications", "/applications/1/preparation"):
            assert client.get(path, headers=headers).status_code == 403
