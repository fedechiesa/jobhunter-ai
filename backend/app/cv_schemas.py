from datetime import datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field, model_validator

from app.schemas import InputModel, ShortText, Skills

FactKind = Literal["name", "skill", "education", "project", "work", "language"]
Level = Literal["unknown", "basic", "intermediate", "advanced", "fluent", "native"]


class CVFactInput(InputModel):
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")
    kind: FactKind
    label: ShortText
    detail: str = Field(default="", max_length=2000)
    confirmed: bool = False
    technologies: Skills = Field(default_factory=list)
    project_kind: Literal["unknown", "academic", "personal"] = "unknown"
    paid: bool | None = None
    level: Level = "unknown"


class CVFact(CVFactInput):
    evidence: str = Field(default="", max_length=2000)
    origin: Literal["pdf_text", "user_review"] = "pdf_text"


class CVRead(BaseModel):
    id: int
    label: str
    language: str
    revision: str
    imported_at: datetime
    updated_at: datetime
    text: str
    facts: list[CVFact]
    warnings: list[str]


class CVReview(InputModel):
    revision: str = Field(min_length=36, max_length=36)
    expected_updated_at: AwareDatetime
    facts: list[CVFactInput] = Field(max_length=200)

    @model_validator(mode="after")
    def unique_ids(self):
        if len({fact.id for fact in self.facts}) != len(self.facts):
            raise ValueError("Duplicate fact IDs")
        if sum(fact.kind == "name" and fact.confirmed for fact in self.facts) > 1:
            raise ValueError("Confirm a single name")
        return self


class DraftCreate(InputModel):
    title: ShortText
    body: str = Field(min_length=1, max_length=20000)
    basis_hash: str = Field(pattern=r"^[a-f0-9]{64}$")


class DraftUpdate(InputModel):
    expected_updated_at: AwareDatetime
    title: ShortText | None = None
    body: str | None = Field(default=None, min_length=1, max_length=20000)
    approve: bool | None = None


class DraftRead(BaseModel):
    id: int
    application_id: int
    title: str
    body: str
    approved_at: datetime | None
    created_at: datetime
    updated_at: datetime
    stale: bool
    cv_revision: str | None


class PreparationRead(BaseModel):
    algorithm: str
    basis_hash: str
    cv_revision: str | None
    requirements: list[dict]
    conflicts: list[str]
    relevant_projects: list[dict]
    skill_score: float | None
    presentation: str
    answers: list[dict[str, str]]
    suggested_body: str
