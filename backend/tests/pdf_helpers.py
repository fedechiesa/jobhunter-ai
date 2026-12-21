from io import BytesIO

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject, TextStringObject

FICTIONAL_LINES = [
    "Persona Ejemplo",
    "Perfil ficticio para pruebas de candidatura en datos",
    "Tecnologias",
    "Python SQL Pandas",
    "Estudios",
    "Curso ficticio de analisis de datos",
    "Proyectos",
    "Analisis de ventas con Python y pandas",
    "Experiencia laboral",
    "Asistente comercial en empresa ficticia",
    "Idiomas",
    "Ingles basico",
]


def make_pdf(lines=None, *, active=False, encrypted=False, blank=False, bomb=False):
    writer = PdfWriter()
    page = writer.add_blank_page(width=595, height=842)
    if not blank:
        font = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
                NameObject("/Encoding"): NameObject("/WinAnsiEncoding"),
            }
        )
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)})}
        )
        operations = ["BT /F1 11 Tf 40 790 Td"]
        for line in lines or FICTIONAL_LINES:
            escaped = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            operations.append(f"({escaped}) Tj 0 -18 Td")
        operations.append("ET")
        content = DecodedStreamObject()
        content.set_data(("\n".join(operations)).encode("cp1252"))
        if bomb:
            content.set_data(b" " * 2_100_000)
            content = content.flate_encode()
        page[NameObject("/Contents")] = writer._add_object(content)
    if active:
        writer._root_object[NameObject("/OpenAction")] = writer._add_object(
            DictionaryObject(
                {
                    NameObject("/S"): NameObject("/JavaScript"),
                    NameObject("/JS"): TextStringObject("app.alert('fictional active content');"),
                }
            )
        )
    if encrypted:
        writer.encrypt("fictional-password")
    output = BytesIO()
    writer.write(output)
    return output.getvalue()
