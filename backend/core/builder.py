import os
import fitz
from core.extractor import is_formula_block
from docx import Document
from docx.shared import Pt
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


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


_DEJAVU_DIR = "/usr/share/fonts/truetype/dejavu"
DEJAVU_FONT = f"{_DEJAVU_DIR}/DejaVuSans.ttf"
DEJAVU_FONT_BOLD = f"{_DEJAVU_DIR}/DejaVuSans-Bold.ttf"

# (bold, italic) → (fontfile, fontname_id)
_DEJAVU_VARIANTS = {
    (False, False): (f"{_DEJAVU_DIR}/DejaVuSans.ttf",            "DejaVu"),
    (True,  False): (f"{_DEJAVU_DIR}/DejaVuSans-Bold.ttf",       "DejaVu-Bold"),
    (False, True):  (f"{_DEJAVU_DIR}/DejaVuSans-Oblique.ttf",    "DejaVu-Oblique"),
    (True,  True):  (f"{_DEJAVU_DIR}/DejaVuSans-BoldOblique.ttf","DejaVu-BoldOblique"),
}
_HELV_VARIANTS = {
    (False, False): (None, "helv"),
    (True,  False): (None, "hebo"),
    (False, True):  (None, "heit"),
    (True,  True):  (None, "hebi"),
}


def build_pdf(pages: list[dict], output_path: str) -> str:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    if os.path.exists(DEJAVU_FONT):
        pdfmetrics.registerFont(TTFont("DejaVu", DEJAVU_FONT))
        pdfmetrics.registerFont(TTFont("DejaVu-Bold", DEJAVU_FONT_BOLD))
        font_name = "DejaVu"
        font_bold = "DejaVu-Bold"
    else:
        font_name = "Helvetica"
        font_bold = "Helvetica-Bold"

    styles = getSampleStyleSheet()
    body_style = ParagraphStyle(
        "body",
        fontName=font_name,
        fontSize=11,
        leading=16,
        leftIndent=0,
        spaceAfter=6,
    )
    header_style = ParagraphStyle(
        "header",
        fontName=font_bold,
        fontSize=10,
        leading=14,
        textColor="#888888",
        spaceAfter=8,
    )

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=2.5 * cm,
        rightMargin=2.5 * cm,
        topMargin=2.5 * cm,
        bottomMargin=2.5 * cm,
    )

    story = []
    for i, page in enumerate(pages):
        if i > 0:
            story.append(PageBreak())
        story.append(Paragraph(f"— Сторінка {page['page']} —", header_style))
        story.append(Spacer(1, 0.3 * cm))
        for line in page["text"].split("\n"):
            if line.strip():
                safe_line = line.strip().replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                story.append(Paragraph(safe_line, body_style))

    doc.build(story)
    return output_path


def _int_color_to_rgb(color: int) -> tuple[float, float, float]:
    r = ((color >> 16) & 0xFF) / 255
    g = ((color >> 8) & 0xFF) / 255
    b = (color & 0xFF) / 255
    return (r, g, b)


def build_pdf_inplace(
    original_pdf_path: str,
    translated_blocks: list[dict],
    output_path: str,
) -> str:
    """Replace text blocks in original PDF with translations, preserving layout."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    dejavu_available = os.path.exists(DEJAVU_FONT)
    doc = fitz.open(original_pdf_path)

    # Group text blocks by page (1-indexed)
    page_blocks: dict[int, list[dict]] = {}
    for block in translated_blocks:
        if block["type"] == "text":
            page_blocks.setdefault(block["page"], []).append(block)

    for page_num_1, blocks in page_blocks.items():
        page = doc[page_num_1 - 1]

        # First pass: redact only natural-language blocks (skip formula fragments)
        for block in blocks:
            if not is_formula_block(block["lines"]):
                page.add_redact_annot(fitz.Rect(block["bbox"]), fill=(1, 1, 1))
        page.apply_redactions()

        # Second pass: insert translated text (same filter)
        for block in blocks:
            if is_formula_block(block["lines"]):
                continue
            bbox = fitz.Rect(block["bbox"])
            if not block["lines"]:
                continue

            first_line = block["lines"][0]
            dominant_size = first_line["size"]
            raw_color = first_line["color"]
            color = _int_color_to_rgb(raw_color) if isinstance(raw_color, int) else (0, 0, 0)
            is_bold = first_line.get("bold", False)
            is_italic = first_line.get("italic", False)

            if dejavu_available:
                font_path, font_id = _DEJAVU_VARIANTS[(is_bold, is_italic)]
            else:
                font_path, font_id = _HELV_VARIANTS[(is_bold, is_italic)]

            text = "\n".join(line["text"] for line in block["lines"])

            # Proportionally reduce font size until text fits the block
            fontsize = dominant_size
            for _ in range(8):
                kwargs = dict(
                    fontsize=fontsize,
                    fontname=font_id,
                    color=color,
                    align=fitz.TEXT_ALIGN_LEFT,
                    overlay=True,
                )
                if font_path:
                    kwargs["fontfile"] = font_path

                rc = page.insert_textbox(bbox, text, **kwargs)
                if rc >= 0:
                    break
                fontsize = round(fontsize * 0.85, 2)

    doc.save(output_path, garbage=4, deflate=True)
    doc.close()
    return output_path
