import os
from docx import Document
from docx.shared import Pt


def build_docx(pages: list[dict], output_path: str) -> str:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.size = Pt(11)
    style.font.name = "Times New Roman"

    for i, page in enumerate(pages):
        if i > 0:
            doc.add_page_break()
        header = doc.add_paragraph(f"— Page {page['page']} —")
        header.runs[0].bold = True
        for paragraph in page["text"].split("\n"):
            if paragraph.strip():
                doc.add_paragraph(paragraph.strip())

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    doc.save(output_path)
    return output_path
