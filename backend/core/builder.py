import os
import fitz
from core.extractor import is_formula_block
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


_STIX_DIR = "/usr/share/fonts/truetype/stix2"
STIX_FONT = f"{_STIX_DIR}/STIXTwoText-Regular.ttf"

_STIX_VARIANTS = {
    (False, False): (f"{_STIX_DIR}/STIXTwoText-Regular.ttf",    "STIX-Regular"),
    (True,  False): (f"{_STIX_DIR}/STIXTwoText-Bold.ttf",       "STIX-Bold"),
    (False, True):  (f"{_STIX_DIR}/STIXTwoText-Italic.ttf",     "STIX-Italic"),
    (True,  True):  (f"{_STIX_DIR}/STIXTwoText-BoldItalic.ttf", "STIX-BoldItalic"),
}

_DEJAVU_DIR = "/usr/share/fonts/truetype/dejavu"
DEJAVU_FONT = f"{_DEJAVU_DIR}/DejaVuSans.ttf"
DEJAVU_FONT_BOLD = f"{_DEJAVU_DIR}/DejaVuSans-Bold.ttf"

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


def _pick_font(is_bold: bool, is_italic: bool) -> tuple[str | None, str]:
    """Return (font_path, font_id) using best available font.

    STIX Two is preferred: covers Latin, Cyrillic and full math Unicode.
    Falls back to DejaVu then built-in Helvetica.
    """
    if os.path.exists(STIX_FONT):
        return _STIX_VARIANTS[(is_bold, is_italic)]
    if os.path.exists(DEJAVU_FONT):
        return _DEJAVU_VARIANTS[(is_bold, is_italic)]
    return _HELV_VARIANTS[(is_bold, is_italic)]


def build_pdf(pages: list[dict], output_path: str) -> str:
    """Build a new text-based PDF from translated pages (used for scanned input)."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    if os.path.exists(STIX_FONT):
        pdfmetrics.registerFont(TTFont("STIX", STIX_FONT))
        pdfmetrics.registerFont(TTFont("STIX-Bold", _STIX_VARIANTS[(True, False)][0]))
        font_name = "STIX"
        font_bold = "STIX-Bold"
    elif os.path.exists(DEJAVU_FONT):
        pdfmetrics.registerFont(TTFont("DejaVu", DEJAVU_FONT))
        pdfmetrics.registerFont(TTFont("DejaVu-Bold", DEJAVU_FONT_BOLD))
        font_name = "DejaVu"
        font_bold = "DejaVu-Bold"
    else:
        font_name = "Helvetica"
        font_bold = "Helvetica-Bold"

    body_style = ParagraphStyle(
        "body",
        fontName=font_name,
        fontSize=11,
        leading=16,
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
                safe = line.strip().replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                story.append(Paragraph(safe, body_style))

    doc.build(story)
    return output_path


def build_pdf_debug(original_pdf_path: str, blocks: list[dict], output_path: str) -> str:
    """Debug PDF: translatable blocks reinserted in blue; skipped blocks left as-is.
    Every block gets a colored border and a green #N label."""
    from core.extractor import is_formula_block

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    doc = fitz.open(original_pdf_path)

    page_blocks: dict[int, list[tuple[int, dict]]] = {}
    for i, block in enumerate(blocks):
        if block["type"] == "text":
            page_blocks.setdefault(block["page"], []).append((i + 1, block))

    COLOR_TRANSLATE = (0.05, 0.35, 0.85)
    COLOR_SKIP      = (0.85, 0.15, 0.05)
    COLOR_LABEL     = (0.10, 0.55, 0.10)

    for page_num_1, indexed_blocks in page_blocks.items():
        page = doc[page_num_1 - 1]

        # Redact only translatable blocks
        for _, block in indexed_blocks:
            if not is_formula_block(block["lines"]):
                page.add_redact_annot(fitz.Rect(block["bbox"]), fill=(1, 1, 1))
        page.apply_redactions()

        for block_num, block in indexed_blocks:
            bbox = fitz.Rect(block["bbox"])
            will_translate = not is_formula_block(block["lines"])
            border_color = COLOR_TRANSLATE if will_translate else COLOR_SKIP

            page.draw_rect(bbox, color=border_color, width=0.5, overlay=True)
            page.insert_text(
                fitz.Point(bbox.x0 + 1, bbox.y0 + 6),
                f"#{block_num}",
                fontsize=5.5,
                color=COLOR_LABEL,
                overlay=True,
            )

            if will_translate:
                text = "\n".join(l["text"] for l in block["lines"])
                fontsize = block["lines"][0]["size"]
                font_path, font_id = _pick_font(False, False)

                kwargs = dict(
                    fontsize=fontsize,
                    fontname=font_id,
                    color=COLOR_TRANSLATE,
                    align=fitz.TEXT_ALIGN_LEFT,
                    overlay=True,
                )
                if font_path:
                    kwargs["fontfile"] = font_path

                for _ in range(8):
                    rc = page.insert_textbox(bbox, text, **kwargs)
                    if rc >= 0:
                        break
                    kwargs["fontsize"] = round(kwargs["fontsize"] * 0.85, 2)

    doc.save(output_path, garbage=4, deflate=True)
    doc.close()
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

    doc = fitz.open(original_pdf_path)

    page_blocks: dict[int, list[dict]] = {}
    for block in translated_blocks:
        if block["type"] == "text":
            page_blocks.setdefault(block["page"], []).append(block)

    for page_num_1, blocks in page_blocks.items():
        page = doc[page_num_1 - 1]

        # Redact only blocks that have at least one prose line
        for block in blocks:
            if not is_formula_block(block["lines"]):
                page.add_redact_annot(fitz.Rect(block["bbox"]), fill=(1, 1, 1))
        page.apply_redactions()

        # Reinsert translated text for the same blocks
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

            font_path, font_id = _pick_font(is_bold, is_italic)

            text = "\n".join(line["text"] for line in block["lines"])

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
