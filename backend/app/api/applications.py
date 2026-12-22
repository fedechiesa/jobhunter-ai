import hashlib
import json
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import joinedload

from app.api.jobs import Database, find_job
from app.discovery.normalization import canonical_url
from app.models import ApplicationEvent, JobApplication, JobPosting, MasterCV
from app.schemas import ApplicationCreate, ApplicationRead, ApplicationSummary, ApplicationUpdate

router = APIRouter(prefix="/applications", tags=["applications"])


def opportunity_key(job: JobPosting) -> str | None:
    url = job.apply_url or job.url
    if not url:
        return None
    identity = json.dumps([canonical_url(url), job.company, job.title])
    return hashlib.sha256(identity.encode()).hexdigest()


@router.get("", response_model=list[ApplicationSummary])
def list_applications(session: Database) -> list[JobApplication]:
    job_summary = (
        joinedload(JobApplication.job)
        .load_only(JobPosting.title, JobPosting.company, JobPosting.url, JobPosting.apply_url)
        .lazyload("*")
    )
    statement = (
        select(JobApplication)
        .options(job_summary)
        .order_by(JobApplication.updated_at.desc(), JobApplication.id.desc())
    )
    return list(session.scalars(statement))


@router.post("", response_model=ApplicationSummary)
def save_application(payload: ApplicationCreate, session: Database) -> JobApplication:
    job = find_job(session, payload.job_id)
    key = opportunity_key(job)
    job_id = job.id
    if job.duplicate_of_id is not None:
        canonical = find_job(session, job.duplicate_of_id)
        if key and key == opportunity_key(canonical):
            job_id = canonical.id

    same_job = JobApplication.job_id.in_([job.id, job_id])
    match = or_(same_job, JobApplication.opportunity_key == key) if key else same_job
    existing = select(JobApplication).where(match).order_by(JobApplication.id).limit(1)
    application = session.scalar(existing)
    if application is not None:
        return application

    statement = (
        insert(JobApplication)
        .values(job_id=job_id, opportunity_key=key)
        .on_conflict_do_nothing()
        .returning(JobApplication.id)
    )
    application_id = session.scalar(statement)
    if application_id is None:
        # A concurrent request created the row. A fresh statement sees that commit.
        return session.scalars(existing).one()
    session.add(ApplicationEvent(application_id=application_id, status="saved", changed_fields=[]))
    session.commit()
    return get_application(application_id, session)


@router.get("/{application_id}", response_model=ApplicationRead)
def get_application(application_id: int, session: Database) -> JobApplication:
    application = session.get(JobApplication, application_id)
    if application is None:
        raise HTTPException(status_code=404, detail="Application not found")
    return application


@router.patch("/{application_id}", response_model=ApplicationRead)
def update_application(
    application_id: int, payload: ApplicationUpdate, session: Database
) -> JobApplication:
    application = session.scalar(
        select(JobApplication).where(JobApplication.id == application_id).with_for_update()
    )
    if application is None:
        raise HTTPException(status_code=404, detail="Application not found")
    previous_status = application.status
    fields = payload.model_dump(exclude_unset=True, exclude={"expected_updated_at"})
    if fields.get("cv_id") is not None and session.get(MasterCV, fields["cv_id"]) is None:
        raise HTTPException(status_code=422, detail="CV not found")
    changes = {
        field: value for field, value in fields.items() if getattr(application, field) != value
    }
    if (
        changes
        and payload.expected_updated_at is not None
        and (application.updated_at != payload.expected_updated_at)
    ):
        raise HTTPException(status_code=409, detail="Application changed since it was loaded")
    if changes:
        for field, value in changes.items():
            setattr(application, field, value)
        application.updated_at = datetime.now(UTC)
        session.add(
            ApplicationEvent(
                application_id=application.id,
                previous_status=previous_status,
                status=application.status,
                changed_fields=list(changes),
            )
        )
    session.commit()
    return application
