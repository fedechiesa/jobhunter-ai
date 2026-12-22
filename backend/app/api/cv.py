import hashlib
import json
import subprocess
import sys
from datetime import UTC, datetime
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Header, HTTPException, Query, Request
from sqlalchemy import delete, func, select, text
from starlette.concurrency import run_in_threadpool

from app.api.jobs import Database
from app.cv_schemas import CVFact, CVRead, CVReview
from app.models import MasterCV
from app.services.cv_extract import EXTRACTION_ERROR, MAX_PDF_BYTES

router = APIRouter(prefix="/cv", tags=["private CV"])
CV_LOCK = 74642041


def lock_cv(session) -> None:
    # Shared by import/review/delete and preparation writes, including cross-process calls.
    session.execute(text(f"SELECT pg_advisory_xact_lock({CV_LOCK})"))


def read_cv(cv: MasterCV) -> CVRead:
    return CVRead(
        id=cv.id,
        label=cv.label,
        language=cv.language,
        revision=cv.revision,
        imported_at=cv.imported_at,
        updated_at=cv.updated_at,
        text=cv.extracted_text,
        facts=cv.facts,
        warnings=[
            "La extracción es aproximada. Revisá los datos antes de confirmarlos.",
            "Revisá proyectos y estudios por separado de la experiencia laboral remunerada.",
        ],
    )


def extract_pdf(data: bytes) -> dict:
    try:
        result = subprocess.run(
            [sys.executable, "-B", "-m", "app.services.cv_extract"],
            input=data,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=12,
            check=False,
        )
        if result.returncode != 0 or len(result.stdout) > 1_000_000:
            raise ValueError("Extraction failed")
        parsed = json.loads(result.stdout)
        parsed["facts"] = [CVFact.model_validate(item).model_dump() for item in parsed["facts"]]
        return parsed
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError):
        raise HTTPException(status_code=422, detail=EXTRACTION_ERROR) from None


@router.get("", response_model=CVRead | None)
def get_cv(session: Database, document_id: int = 1):
    cv = session.get(MasterCV, document_id)
    return read_cv(cv) if cv else None


@router.post("", response_model=CVRead)
async def import_cv(
    request: Request,
    session: Database,
    previous_revision: Annotated[str, Header(alias="If-Match", max_length=36)],
    document_id: Annotated[int, Query(ge=1)] = 1,
    label: Annotated[str, Query(min_length=1, max_length=100)] = "CV principal",
    language: Annotated[str, Query(pattern="^(es|en|unknown)$")] = "unknown",
    append: bool = False,
):
    if request.headers.get("content-type", "").split(";")[0].strip() != "application/pdf":
        raise HTTPException(status_code=415, detail="Seleccioná un archivo PDF.")
    content = bytearray()
    async for chunk in request.stream():
        content.extend(chunk)
        if len(content) > MAX_PDF_BYTES:
            raise HTTPException(status_code=413, detail="El PDF supera el límite de 5 MiB.")
    parsed = await run_in_threadpool(extract_pdf, bytes(content))
    lock_cv(session)
    if append:
        document_id = (session.scalar(select(func.max(MasterCV.id))) or 0) + 1
    current = session.get(MasterCV, document_id)
    if previous_revision != (current.revision if current else "none"):
        raise HTTPException(status_code=409, detail="El CV cambió. Recargá su revisión.")
    # DB transaction covers the PDF, derived facts and dependent draft deletion atomically.
    session.execute(delete(MasterCV).where(MasterCV.id == document_id))
    cv = MasterCV(
        id=document_id,
        label=label,
        language=language,
        revision=str(uuid4()),
        pdf=bytes(content),
        sha256=hashlib.sha256(content).hexdigest(),
        extracted_text=parsed["text"],
        facts=parsed["facts"],
    )
    session.add(cv)
    session.commit()
    session.refresh(cv)
    return read_cv(cv)


@router.put("/review", response_model=CVRead)
def review_cv(payload: CVReview, session: Database, document_id: int = 1):
    lock_cv(session)
    cv = session.get(MasterCV, document_id)
    if not cv or cv.revision != payload.revision or cv.updated_at != payload.expected_updated_at:
        raise HTTPException(status_code=409, detail="El CV cambió. Recargá su revisión.")
    previous = {fact["id"]: fact for fact in cv.facts}
    facts = []
    for fact in payload.facts:
        old = previous.get(fact.id, {})
        changed = any(
            old.get(key) != value for key, value in fact.model_dump().items() if key != "confirmed"
        )
        facts.append(
            CVFact(
                **fact.model_dump(),
                evidence=old.get("evidence", ""),
                origin="user_review" if changed else old.get("origin", "pdf_text"),
            ).model_dump()
        )
    if cv.facts != facts:
        cv.facts = facts
        cv.updated_at = datetime.now(UTC)
    session.commit()
    return read_cv(cv)


@router.delete("")
def delete_cv(
    session: Database,
    previous_revision: Annotated[str, Header(alias="If-Match", max_length=36)],
    document_id: int = 1,
):
    lock_cv(session)
    cv = session.get(MasterCV, document_id)
    if cv is not None:
        if cv.revision != previous_revision:
            raise HTTPException(status_code=409, detail="El CV cambió. Recargá su revisión.")
        session.execute(delete(MasterCV).where(MasterCV.id == document_id))
    session.commit()
    return {"deleted": True}


@router.get("/documents", response_model=list[CVRead])
def list_documents(session: Database):
    return [read_cv(cv) for cv in session.scalars(select(MasterCV).order_by(MasterCV.id))]
