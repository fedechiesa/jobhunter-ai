"""Bounded, offline PDF extraction. Executed in a short-lived child process."""

import json
import logging
import re
import sys
from io import BytesIO

from pypdf import PdfReader, apply_configuration
from pypdf.generic import ArrayObject, DictionaryObject, IndirectObject, NameObject

from app.cv_schemas import CVFact
from app.discovery.normalization import detected_requirements
from app.services.opportunities import folded

MAX_PDF_BYTES = 5 * 1024 * 1024
MAX_TEXT = 50000
EXTRACTION_ERROR = (
    "El PDF no pudo extraerse con confianza. "
    "Usá un PDF con capa de texto, sin cifrado ni contenido activo."
)
FORBIDDEN = {
    "/JavaScript",
    "/JS",
    "/Launch",
    "/EmbeddedFiles",
    "/OpenAction",
    "/AA",
    "/XFA",
    "/RichMedia",
    "/SubmitForm",
    "/GoToR",
}
CV_TECHNOLOGIES = (
    "excel",
    "power bi",
    "power query",
    "dax",
    "git",
    "jupyter",
    "pytorch",
    "tensorflow",
    "matplotlib",
    "seaborn",
    "spark",
    "pyspark",
)


def detected_cv_skills(text: str) -> list[str]:
    known = detected_requirements(text)[0]
    lower = text.casefold()
    additional = [
        term
        for term in CV_TECHNOLOGIES
        if re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", lower)
    ]
    return sorted(set(known + additional))


def check_objects(root) -> None:
    pending, visited = [root], set()
    count = 0
    while pending:
        count += 1
        if count > 20000:
            raise ValueError("Object budget exceeded")
        item = pending.pop()
        if isinstance(item, IndirectObject):
            key = (item.idnum, item.generation)
            if key not in visited:
                visited.add(key)
                pending.append(item.get_object())
        elif isinstance(item, DictionaryObject):
            if FORBIDDEN.intersection(item):
                raise ValueError("Active content")
            pending.extend(item.values())
        elif isinstance(item, ArrayObject):
            pending.extend(item)
        elif isinstance(item, NameObject) and str(item) in FORBIDDEN:
            raise ValueError("Active content")


def extract_text(data: bytes) -> str:
    if not data.startswith(b"%PDF-") or len(data) > MAX_PDF_BYTES or b"%%EOF" not in data[-1024:]:
        raise ValueError("Invalid PDF")
    limits = {
        "maximum_declared_stream_length": 2_000_000,
        "array_based_stream_maximum_output_length": 2_000_000,
        "zlib_maximum_output_length": 2_000_000,
        "lzw_maximum_output_length": 2_000_000,
        "run_length_maximum_output_length": 2_000_000,
        "brotli_maximum_output_length": 2_000_000,
        "jbig2_maximum_output_length": 2_000_000,
        "image_maximum_buffer_size": 2_000_000,
        "stream_filters_maximum_length": 4,
        "stream_decoding_work_maximum_length": 4_000_000,
        "stream_parsing_work_maximum_count": 100000,
        "page_tree_maximum_entries": 200,
        "page_tree_maximum_depth": 20,
        "array_maximum_element_count": 10000,
        "dictionary_maximum_element_count": 10000,
        "xform_maximum_invocations_per_extraction": 100,
        "jbig2dec_binary": None,
    }
    with apply_configuration(**limits):
        reader = PdfReader(BytesIO(data), strict=True, xref_stream_maximum_entries=10000)
        if reader.is_encrypted or not 1 <= len(reader.pages) <= 20:
            raise ValueError("Unsupported document")
        check_objects(reader.root_object)
        pages = []
        for page in reader.pages:
            contents = page.get_contents()
            if contents is None or len(contents.get_data()) > 2_000_000:
                raise ValueError("Missing or excessive text layer")
            text = page.extract_text()
            if len(text.strip()) < 30 or text.count("\ufffd") > len(text) * 0.02:
                raise ValueError("Unreliable text layer")
            pages.append(text)
            if sum(map(len, pages)) > MAX_TEXT:
                raise ValueError("Excessive text")
    text = "\n".join(pages).strip()
    if len(re.findall(r"[^\W\d_]{2,}", text)) < 8:
        raise ValueError("Insufficient text")
    return text


def propose_facts(text: str) -> list[dict]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    facts: list[CVFact] = []
    first = lines[0]
    if 2 <= len(first.split()) <= 5 and all(
        part.replace("-", "").isalpha() for part in first.split()
    ):
        facts.append(CVFact(id="name-0", kind="name", label=first[:200], evidence=first[:2000]))
    for skill in detected_cv_skills(text):
        evidence = next(line for line in lines if skill in line.casefold())
        facts.append(
            CVFact(id=f"skill-{len(facts)}", kind="skill", label=skill, evidence=evidence[:2000])
        )
    section = None
    headings = {
        "education": (
            r"^(?:educacion|estudios|formacion(?: academica)?|education|cursos|certificaciones)$"
        ),
        "project": (
            r"^(?:proyectos(?: personales| academicos)?|projects|"
            r"personal projects|academic projects)$"
        ),
        "work": (
            r"^(?:experiencia(?: laboral| profesional)?|experience|work experience|employment)$"
        ),
        "language": r"^(?:idiomas|languages)$",
        "skill": r"^(?:habilidades|tecnologias|skills|technical skills|competencias)$",
    }
    for line in lines:
        clean = folded(line).strip(": ")
        heading = next(
            (kind for kind, pattern in headings.items() if re.fullmatch(pattern, clean)), None
        )
        if heading:
            section = heading
        elif section in {"education", "project", "work", "language"} and len(facts) < 180:
            facts.append(
                CVFact(
                    id=f"{section}-{len(facts)}",
                    kind=section,
                    label=line[:200],
                    detail=line[:2000],
                    evidence=line[:2000],
                    technologies=detected_cv_skills(line) if section == "project" else [],
                )
            )
    return [fact.model_dump() for fact in facts]


def main() -> int:
    logging.disable(logging.CRITICAL)
    try:
        data = sys.stdin.buffer.read(MAX_PDF_BYTES + 1)
        text = extract_text(data)
        result = {"text": text, "facts": propose_facts(text)}
        sys.stdout.buffer.write(json.dumps(result, ensure_ascii=True).encode("ascii"))
        return 0
    except Exception:
        # Input-dependent exceptions and parser warnings must never reach application logs.
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
