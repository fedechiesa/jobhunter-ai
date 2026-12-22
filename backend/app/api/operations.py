"""Daily review and persistent controls for the independent local worker."""

import json
import time
from datetime import UTC, datetime

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import Field
from sqlalchemy import func, select

from app.api.discovery import Configuration, SyncEngine
from app.api.jobs import Database
from app.core.config import ROOT
from app.discovery.schemas import SyncRead
from app.discovery.sync import SyncBusy, is_running, log_event, synchronize
from app.models import JobApplication, JobPosting, JobSource, OperationSettings, SyncRun
from app.schemas import InputModel, JobRead

router = APIRouter(prefix="/operations", tags=["daily operation"])


@router.get("/identity")
def identity():
    return {"application": "jobhunter-ai"}


class OperationInput(InputModel):
    auto_sync: bool
    interval_seconds: int = Field(ge=60, le=604800)


def preferences(session, default_interval=3600):
    stored = session.get(OperationSettings, 1)
    return {
        "auto_sync": stored.auto_sync if stored else True,
        "interval_seconds": stored.interval_seconds if stored else default_interval,
        "last_reviewed_at": stored.last_reviewed_at if stored else None,
    }


@router.get("/settings")
def get_preferences(session: Database, settings: Configuration):
    try:
        state = json.loads((ROOT / ".local/runtime/state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    worker_active = state.get("phase") == "running" and time.time() - state.get("heartbeat", 0) < 15
    return {**preferences(session, settings.sync_interval_seconds), "worker_active": worker_active}


@router.put("/settings")
def save_preferences(payload: OperationInput, session: Database):
    stored = session.get(OperationSettings, 1)
    if stored is None:
        stored = OperationSettings(id=1, **payload.model_dump())
        session.add(stored)
    else:
        stored.auto_sync, stored.interval_seconds = payload.auto_sync, payload.interval_seconds
    session.commit()
    return preferences(session)


@router.get("/history", response_model=list[SyncRead])
def history(session: Database):
    return list(session.scalars(select(SyncRun).order_by(SyncRun.id.desc()).limit(30)))


@router.post("/review")
def mark_reviewed(session: Database):
    stored = session.get(OperationSettings, 1)
    if stored is None:
        stored = OperationSettings(id=1)
        session.add(stored)
    stored.last_reviewed_at = datetime.now(UTC)
    session.commit()
    return preferences(session)


@router.get("/dashboard")
def dashboard(session: Database):
    reviewed = preferences(session)["last_reviewed_at"]
    active = (JobPosting.availability == "active", JobPosting.duplicate_of_id.is_(None))
    unreviewed = active + ((JobPosting.first_discovered_at > reviewed,) if reviewed else ())

    def count(*where):
        return session.scalar(select(func.count(JobPosting.id)).where(*where))

    best = session.scalars(
        select(JobPosting)
        .where(
            *unreviewed,
            JobPosting.assessment["fit"]["band"].as_string().in_(["high", "good", "stretch"]),
            JobPosting.assessment["geography"]["value"]
            .as_string()
            .in_(["argentina", "international_argentina"]),
            JobPosting.compatibility != "deprioritized",
        )
        .order_by(JobPosting.search_priority.desc(), JobPosting.id.desc())
        .limit(5)
    )
    return {
        "active_jobs": count(*active),
        "new_since_review": count(*unreviewed),
        "compatible_jobs": count(
            *active,
            JobPosting.assessment["fit"]["band"].as_string().in_(["high", "good"]),
        ),
        "pending_applications": session.scalar(
            select(func.count(JobApplication.id)).where(
                JobApplication.status.in_(["new", "saved", "review", "ready"])
            )
        ),
        "sources": [
            {"enabled": enabled, "count": total}
            for enabled, total in session.execute(
                select(JobSource.enabled, func.count())
                .where(JobSource.kind != "manual")
                .group_by(JobSource.enabled)
            )
        ],
        "last_reviewed_at": reviewed,
        "best_new": [JobRead.model_validate(job) for job in best],
    }


def run_background(engine, settings):
    try:
        synchronize(engine, settings)
    except SyncBusy:
        pass  # The worker or another request acquired the cross-process lock first.
    except Exception:
        # A process crash is recovered by the next run; do not expose private DB details.
        log_event("sync_background_error", error="operation_failed")


@router.post("/sync", status_code=202)
def start_sync(tasks: BackgroundTasks, engine: SyncEngine, settings: Configuration):
    if is_running(engine):
        raise HTTPException(status_code=409, detail="Synchronization already running")
    tasks.add_task(run_background, engine, settings)
    return {"accepted": True}
