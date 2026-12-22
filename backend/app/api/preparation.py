from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select

from app.api.applications import get_application
from app.api.cv import lock_cv
from app.api.jobs import Database
from app.cv_schemas import DraftCreate, DraftRead, DraftUpdate, PreparationRead
from app.models import ApplicationDraft, CandidateProfile, MasterCV
from app.services.preparation import prepare

router = APIRouter(prefix="/applications/{application_id}", tags=["private preparation"])


def preparation_context(application_id, session):
    lock_cv(session)
    application = get_application(application_id, session)
    profile = session.scalar(
        select(CandidateProfile).where(CandidateProfile.id == 1).with_for_update()
    )
    cv = session.get(MasterCV, application.cv_id or 1)
    return prepare(application.job, profile, cv)


def read_draft(draft: ApplicationDraft, basis_hash: str) -> DraftRead:
    return DraftRead(
        id=draft.id,
        application_id=draft.application_id,
        title=draft.title,
        body=draft.body,
        approved_at=draft.approved_at,
        created_at=draft.created_at,
        updated_at=draft.updated_at,
        cv_revision=draft.cv_revision,
        stale=draft.basis_hash != basis_hash,
    )


def find_draft(application_id, draft_id, session):
    draft = session.get(ApplicationDraft, draft_id)
    if draft is None or draft.application_id != application_id:
        raise HTTPException(status_code=404, detail="Draft not found")
    return draft


@router.get("/preparation", response_model=PreparationRead)
def get_preparation(application_id: int, session: Database):
    return preparation_context(application_id, session)


@router.get("/drafts", response_model=list[DraftRead])
def list_drafts(application_id: int, session: Database):
    context = preparation_context(application_id, session)
    drafts = session.scalars(
        select(ApplicationDraft)
        .where(ApplicationDraft.application_id == application_id)
        .order_by(ApplicationDraft.id.desc())
    )
    return [read_draft(draft, context["basis_hash"]) for draft in drafts]


@router.post("/drafts", response_model=DraftRead)
def create_draft(application_id: int, payload: DraftCreate, session: Database):
    context = preparation_context(application_id, session)
    if payload.basis_hash != context["basis_hash"]:
        raise HTTPException(
            status_code=409,
            detail="Los datos de preparación cambiaron. Revisá la evidencia actual.",
        )
    existing = session.scalar(
        select(ApplicationDraft)
        .where(
            ApplicationDraft.application_id == application_id,
            ApplicationDraft.basis_hash == payload.basis_hash,
            ApplicationDraft.title == payload.title,
            ApplicationDraft.body == payload.body,
        )
        .limit(1)
    )
    if existing:
        return read_draft(existing, context["basis_hash"])
    count = session.scalar(
        select(func.count())
        .select_from(ApplicationDraft)
        .where(ApplicationDraft.application_id == application_id)
    )
    if count >= 50:
        raise HTTPException(
            status_code=409, detail="Hay 50 borradores. Eliminá una versión para guardar otra."
        )
    draft = ApplicationDraft(
        application_id=application_id, cv_revision=context["cv_revision"], **payload.model_dump()
    )
    session.add(draft)
    session.commit()
    return read_draft(draft, context["basis_hash"])


@router.patch("/drafts/{draft_id}", response_model=DraftRead)
def update_draft(application_id: int, draft_id: int, payload: DraftUpdate, session: Database):
    context = preparation_context(application_id, session)
    draft = find_draft(application_id, draft_id, session)
    if draft.updated_at != payload.expected_updated_at:
        raise HTTPException(
            status_code=409, detail="El borrador cambió. Copiá el texto local y recargá."
        )
    changes = {
        key: value
        for key, value in payload.model_dump(exclude={"expected_updated_at", "approve"}).items()
        if value is not None and getattr(draft, key) != value
    }
    if payload.approve and draft.basis_hash != context["basis_hash"]:
        raise HTTPException(
            status_code=409,
            detail="La evidencia cambió. Prepará una nueva versión antes de aprobar.",
        )
    if payload.approve and context["conflicts"]:
        raise HTTPException(
            status_code=409, detail="Revisá los datos contradictorios antes de aprobar."
        )
    if changes:
        for key, value in changes.items():
            setattr(draft, key, value)
        draft.approved_at = None
    if payload.approve is not None:
        draft.approved_at = datetime.now(UTC) if payload.approve else None
    if changes or payload.approve is not None:
        draft.updated_at = datetime.now(UTC)
    session.commit()
    return read_draft(draft, context["basis_hash"])


@router.delete("/drafts/{draft_id}")
def delete_draft(application_id: int, draft_id: int, session: Database):
    preparation_context(application_id, session)
    draft = find_draft(application_id, draft_id, session)
    session.delete(draft)
    session.commit()
    return {"deleted": True}
