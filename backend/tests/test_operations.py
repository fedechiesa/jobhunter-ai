import pytest

from app.models import JobApplication, JobPosting, JobSource
from app.services.classification import classify_job
from app.services.opportunities import role_matches


@pytest.mark.integration
def test_daily_counts_review_and_persistent_controls(db_client, db_session):
    source = db_session.query(JobSource).first()
    job = JobPosting(
        title="Python Developer",
        company="Example",
        description="Python required",
        location="Argentina",
        remote=True,
        required_skills=["python"],
        experience_years=0,
        source_id=source.id,
    )
    classify_job(job)
    db_session.add(job)
    db_session.flush()
    db_session.add(JobApplication(job_id=job.id, status="new"))
    db_session.commit()
    before = db_client.get("/operations/dashboard").json()
    assert before["active_jobs"] == 1 and before["new_since_review"] == 1
    assert before["pending_applications"] == 1
    assert (
        db_client.put(
            "/operations/settings", json={"auto_sync": False, "interval_seconds": 600}
        ).status_code
        == 200
    )
    assert db_client.get("/operations/settings").json()["auto_sync"] is False
    assert (
        db_client.put(
            "/operations/settings", json={"auto_sync": True, "interval_seconds": 0}
        ).status_code
        == 422
    )
    assert db_client.post("/operations/review").status_code == 200
    after = db_client.get("/operations/dashboard").json()
    assert after["new_since_review"] == 0 and after["active_jobs"] == 1


@pytest.mark.parametrize(
    "title,role",
    [
        ("Data Engineer", "Data Engineer Jr."),
        ("Data Quality Analyst", "Data Quality Analyst"),
        ("QA Data Analyst", "QA orientado a datos"),
        ("AI Solutions Engineer", "Desarrollador de soluciones con IA"),
    ],
)
def test_additional_target_role_families(title, role):
    assert role_matches(title.casefold(), [role])


def test_spanish_benefits_are_not_reported_as_mandatory_requirements():
    from app.services.opportunities import assess

    result = assess(
        "Data Analyst",
        "Requisitos:\nSQL obligatorio\n¿Qué ofrecemos?\nVacaciones y formación",
        "Argentina",
        "remote",
    )
    evidence = [item["evidence"] for item in result["hard_requirements"]]
    assert evidence == ["SQL obligatorio"]
