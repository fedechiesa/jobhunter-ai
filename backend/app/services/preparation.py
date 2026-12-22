"""Deterministic preparation from explicitly confirmed facts. No IO or submissions."""

import hashlib
import json
import re

from app.cv_schemas import CVFact
from app.models import CandidateProfile, JobPosting, MasterCV
from app.schemas import JobCreate, ProfileInput
from app.services.matching import calculate_match
from app.services.opportunities import folded

LEVELS = {"unknown": 0, "basic": 1, "intermediate": 2, "advanced": 3, "fluent": 4, "native": 5}
LEVEL_LABELS = {
    "unknown": "por confirmar",
    "basic": "básico",
    "intermediate": "intermedio",
    "advanced": "avanzado",
    "fluent": "fluido",
    "native": "nativo",
}
PROJECT_LABELS = {"academic": "académico", "personal": "personal", "unknown": "proyecto confirmado"}
PAID_LABELS = {True: "remunerado", False: "no remunerado", None: "remuneración por confirmar"}


def profile_facts(profile: CandidateProfile | None) -> list[dict]:
    if profile is None:
        return []
    declared = ProfileInput.model_validate(profile, from_attributes=True)
    details = declared.professional
    skills = details.skills if details else []
    facts = [
        CVFact(
            id=f"profile-skill-{i}",
            kind="skill",
            origin="user_review",
            label=name,
            confirmed=any(
                skill.name == name and skill.confirmation == "user_confirmed" for skill in skills
            ),
            evidence=next(
                (skill.details for skill in skills if skill.name == name), "Declaración del perfil"
            ),
        ).model_dump()
        for i, name in enumerate(declared.skills)
    ]
    if details:
        for group, kind, key in (
            (details.education, "education", "title"),
            (details.projects, "project", "name"),
            (details.work_experience, "work", "role"),
            (details.languages, "language", "name"),
        ):
            for i, entry in enumerate(group):
                row = entry.model_dump()
                facts.append(
                    CVFact(
                        id=f"profile-{kind}-{i}",
                        kind=kind,
                        origin="user_review",
                        label=row[key],
                        detail=row.get(
                            "description", row.get("details", row.get("institution", ""))
                        ),
                        evidence="Declaración confirmada del perfil"
                        if row["confirmation"] == "user_confirmed"
                        else "Declaración pendiente del perfil",
                        confirmed=row["confirmation"] == "user_confirmed",
                        technologies=row.get("technologies", []),
                        paid=row.get("paid"),
                        level=row.get("level", "unknown"),
                    ).model_dump()
                )
    return [{**fact, "source": "profile"} for fact in facts]


def expanded(skills) -> set[str]:
    names = {name.strip().casefold() for name in skills}
    if "c#/.net" in names:
        names.update({"c#", ".net"})
    return names


def prepare(job: JobPosting, profile: CandidateProfile | None, cv: MasterCV | None) -> dict:
    facts = profile_facts(profile)
    if cv:
        facts.extend({**fact, "source": "cv"} for fact in cv.facts)
    confirmed = [fact for fact in facts if fact["confirmed"]]
    skills = expanded(fact["label"] for fact in confirmed if fact["kind"] == "skill")
    projects = [fact for fact in confirmed if fact["kind"] == "project"]
    required = expanded(job.required_skills)
    relevant_projects = [
        fact for fact in projects if not required or required & expanded(fact["technologies"])
    ][:5]
    requirements = []
    for skill in job.required_skills:
        key = skill.strip().casefold()
        evidence = [
            fact
            for fact in confirmed
            if fact["kind"] == "skill" and key in expanded([fact["label"]])
        ]
        project_evidence = [fact for fact in projects if key in expanded(fact["technologies"])]
        pending = [
            fact
            for fact in facts
            if not fact["confirmed"]
            and fact["kind"] == "skill"
            and key in expanded([fact["label"]])
        ]
        status = (
            "accredited"
            if evidence
            else "partial"
            if project_evidence
            else "unknown"
            if pending
            else "missing"
        )
        requirements.append(
            {
                "requirement": skill,
                "status": status,
                "reason": {
                    "accredited": "Competencia confirmada por el usuario.",
                    "partial": "Tecnología en un proyecto confirmado. Revisá su alcance.",
                    "unknown": "Hay una mención pendiente de confirmación.",
                    "missing": "Sin evidencia confirmada disponible.",
                }[status],
                "evidence": evidence or project_evidence or pending,
            }
        )
    years_known = job.experience_years_known is not False
    years = profile.experience_years if profile else None
    requirements.append(
        {
            "requirement": "Experiencia profesional remunerada",
            "status": "unknown"
            if not years_known or years is None
            else "accredited"
            if years >= job.experience_years
            else "partial"
            if years > 0
            else "missing",
            "reason": (
                f"Oferta: {job.experience_years if years_known else 'sin precisar'} años. "
                f"Perfil: {years if years is not None else 'sin declarar'} años IT remunerados. "
                "Los proyectos y las menciones del CV no incrementan este valor."
            ),
            "evidence": [],
        }
    )
    english = [
        fact
        for fact in confirmed
        if fact["kind"] == "language"
        and re.search(r"\b(?:ingles|english|en)\b", folded(fact["label"]))
    ]
    levels = {fact["level"] for fact in english}
    conflicts = (
        [
            "El CV y/o el perfil contienen niveles de inglés confirmados diferentes. "
            "Revisalos antes de usar una respuesta."
        ]
        if len(levels) > 1
        else []
    )
    english_level = next(iter(levels)) if len(levels) == 1 else "unknown"
    language = (job.assessment or {}).get("language", {})
    minimum = {"advanced_english": 3, "intermediate_english": 2}.get(language.get("value"))
    if language.get("value") not in {None, "unspecified"}:
        requirements.append(
            {
                "requirement": "Inglés",
                "status": "unknown"
                if conflicts or not minimum or english_level == "unknown"
                else "accredited"
                if LEVELS[english_level] >= minimum
                else "partial",
                "reason": (
                    f"Aviso: {language.get('evidence', '')}. "
                    f"Nivel confirmado utilizable: {LEVEL_LABELS[english_level]}."
                ),
                "evidence": english,
            }
        )
    for fact in (job.assessment or {}).get("hard_requirements", []):
        requirements.append(
            {
                "requirement": fact["evidence"],
                "status": "unknown",
                "reason": "Requisito detectado en el aviso. Revisión manual pendiente.",
                "evidence": [],
            }
        )

    candidate = (
        ProfileInput.model_validate(profile, from_attributes=True) if profile else ProfileInput()
    )
    match = calculate_match(
        candidate.model_copy(update={"skills": sorted(skills)}),
        JobCreate(
            title=job.title,
            company=job.company,
            description=job.description[:20000],
            location=job.location[:200],
            remote=job.remote,
            required_skills=job.required_skills,
            experience_years=job.experience_years,
        ),
        geography=(job.assessment or {}).get("geography"),
        experience_known=job.experience_years_known is not False,
    )
    names = [fact["label"] for fact in confirmed if fact["kind"] == "name"]
    opening = f"Soy {names[0]}. " if names else ""
    presentation = f"{opening}Me interesa la vacante de {job.title} en {job.company}."
    if match.matched_skills:
        presentation += (
            f" Mis competencias confirmadas relacionadas son {', '.join(match.matched_skills)}."
        )
    project_text = [
        f"{fact['label']} ({PROJECT_LABELS[fact['project_kind']]})"
        + (f". {fact['detail']}" if fact["detail"] and fact["detail"] != fact["label"] else "")
        for fact in relevant_projects
    ]
    if project_text:
        presentation += "\n\nProyectos relacionados\n" + "\n".join(project_text)
    work = [fact for fact in confirmed if fact["kind"] == "work"]
    work_text = "\n".join(
        f"{fact['label']} · {PAID_LABELS[fact['paid']]}. {fact['detail']}" for fact in work
    )
    answers = [
        {
            "question": "¿Qué competencias relacionadas podés aportar?",
            "answer": ", ".join(match.matched_skills)
            or "Pendiente de completar con competencias confirmadas.",
        },
        {
            "question": "¿Qué experiencia relacionada tenés?",
            "answer": work_text
            or (
                "Proyectos confirmados\n" + "\n".join(project_text)
                if project_text
                else "Pendiente de completar con antecedentes confirmados."
            ),
        },
        {
            "question": "¿Cuál es tu nivel de inglés?",
            "answer": f"Inglés {LEVEL_LABELS[english_level]}."
            if english_level != "unknown"
            else "Pendiente de confirmar un nivel de inglés sin contradicciones.",
        },
    ]
    if cv and cv.language == "en":
        presentation = f"My name is {names[0]}. " if names else ""
        presentation += f"I am interested in the {job.title} position at {job.company}."
        if match.matched_skills:
            presentation += (
                f" My confirmed related skills include {', '.join(match.matched_skills)}."
            )
        if project_text:
            presentation += "\n\nRelated confirmed projects (original wording)\n" + "\n".join(
                f"{fact['label']}: {fact['detail']}" for fact in relevant_projects
            )
        answers = [
            {
                "question": "Which relevant skills can you contribute?",
                "answer": ", ".join(match.matched_skills)
                or "Pending confirmation of related skills.",
            },
            {
                "question": "What related experience do you have?",
                "answer": "\n".join(f"{fact['label']}: {fact['detail']}" for fact in work)
                or "Related confirmed projects (original wording):\n"
                + "\n".join(f"{fact['label']}: {fact['detail']}" for fact in relevant_projects)
                if work or relevant_projects
                else "Pending confirmation of related experience.",
            },
            {
                "question": "What is your English level?",
                "answer": f"English: {english_level}."
                if english_level != "unknown"
                else "Pending confirmation of a consistent English level.",
            },
        ]
    body = (
        presentation
        + "\n\n"
        + "\n\n".join(f"{answer['question']}\n{answer['answer']}" for answer in answers)
    )
    basis = {
        "algorithm": "confirmed-templates-v2",
        "job": {
            key: getattr(job, key)
            for key in (
                "title",
                "company",
                "description",
                "required_skills",
                "experience_years",
                "experience_years_known",
                "assessment",
            )
        },
        "profile": candidate.model_dump(),
        "cv_revision": cv.revision if cv else None,
        "facts": facts,
    }
    basis_hash = hashlib.sha256(
        json.dumps(basis, sort_keys=True, ensure_ascii=True).encode()
    ).hexdigest()
    return {
        "algorithm": "confirmed-templates-v2",
        "basis_hash": basis_hash,
        "cv_revision": cv.revision if cv else None,
        "requirements": requirements,
        "conflicts": conflicts,
        "relevant_projects": relevant_projects,
        "skill_score": match.skill_score if job.required_skills else None,
        "presentation": presentation,
        "answers": answers,
        "suggested_body": body[:20000],
    }
