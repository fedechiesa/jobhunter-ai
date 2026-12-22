"""Five actionable bands; evidence and gaps, never a hiring probability."""

import re

from app.services.opportunities import folded

LABELS = {
    "high": "Alta compatibilidad",
    "good": "Buena oportunidad",
    "stretch": "Oportunidad desafiante",
    "low": "Baja compatibilidad",
    "ineligible": "No elegible",
}


def assess_fit(job, profile, assessment):
    details = profile.professional if profile else None
    available = {
        item["name"].casefold()
        for item in (details or {}).get("skills", [])
        if item.get("confirmation") == "user_confirmed"
    }
    if profile and not details:
        available = set(profile.skills)
    if "c#/.net" in available:
        available.update({"c#", ".net"})
    requirements = []
    optional_section = False
    required_section = False
    optional = set()
    required = set()
    for line in job.description.splitlines():
        text = folded(line).strip().lstrip("¿¡")
        if re.search(
            r"^(?:que ofrecemos|ofrecemos|beneficios|perks|benefits|what we offer)\b", text
        ):
            optional_section = required_section = False
        if re.search(r"nice to have|preferred qualifications|deseable|bonus points", text):
            optional_section = True
            required_section = False
        elif re.search(r"^\s*(?:requirements|requisitos|responsibilities|what you)", text):
            optional_section = False
            required_section = bool(re.search(r"requirements|requisitos", text))
        if required_section or re.search(
            r"\b(?:required|must have|obligatorio|excluyente)\b", text
        ):
            for skill in job.required_skills or []:
                if re.search(r"(?<!\w)" + re.escape(skill.casefold()) + r"(?!\w)", text):
                    required.add(skill)
        if optional_section:
            for skill in job.required_skills or []:
                if re.search(r"(?<!\w)" + re.escape(skill.casefold()) + r"(?!\w)", text):
                    optional.add(skill)
    for skill in job.required_skills or []:
        requirements.append(
            {
                "skill": skill,
                "met": skill.casefold() in available,
                "importance": "required"
                if skill in required
                else "desirable"
                if skill in optional
                else "mentioned",
                "reason": "Competencia confirmada"
                if skill.casefold() in available
                else "Sin evidencia confirmada; revisar nivel y obligatoriedad en el aviso",
            }
        )
    mandatory = [r for r in requirements if r["importance"] != "desirable"]
    ratio = sum(r["met"] for r in mandatory) / len(mandatory) if mandatory else 0
    experience = assessment["experience"]
    years = profile.experience_years if profile else 0
    gap = max(0, (experience.get("value") or 0) - years)
    geo = assessment["geography"]["value"]
    eligible = geo in {"argentina", "international_argentina"}
    if geo == "incompatible":
        band = "ineligible"
    elif (
        assessment["category"] == "deprioritized"
        or assessment["seniority"]["value"] == "senior"
        or gap > 2
    ):
        band = "low"
    elif (
        not eligible
        or gap
        or experience.get("value") is None
        or not assessment.get("description_available", True)
    ):
        band = "stretch"
    elif ratio >= 0.7 and assessment["category"] != "review_needed":
        band = "high"
    elif ratio >= 0.4:
        band = "good"
    else:
        band = "stretch"
    return {
        "band": band,
        "label": LABELS[band],
        "requirements": requirements,
        "reasons": list(assessment["reasons"])
        + [
            f"{sum(r['met'] for r in requirements)}/{len(requirements)} tecnologías mencionadas "
            "con evidencia confirmada; menciones no equivalen a requisitos obligatorios.",
            f"Brecha mínima de experiencia IT remunerada: {gap} años."
            if experience.get("value") is not None
            else "Experiencia requerida sin precisar.",
        ],
        "education": "Formación confirmada: "
        + ", ".join(
            entry["title"]
            for entry in (details or {}).get("education", [])
            if entry.get("confirmation") == "user_confirmed"
        )
        + ". Revisar título y área solicitados; no se equiparan credenciales.",
        "projects": [
            p["name"]
            for p in (details or {}).get("projects", [])
            if p.get("confirmation") == "user_confirmed"
            and set(p.get("technologies", [])) & set(job.required_skills or [])
        ][:5],
        "disclaimer": "Clasificación heurística; no es probabilidad de contratación.",
    }
