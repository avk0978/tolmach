import os
import fitz
from core.extractor import is_formula_block
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


_STIX_DIR = "/usr/share/fonts/opentype/stix2"
STIX_FONT = f"{_STIX_DIR}/STIXTwoText-Regular.otf"

_STIX_VARIANTS = {
    (False, False): (f"{_STIX_DIR}/STIXTwoText-Regular.otf",    "STIX-Regular"),
    (True,  False): (f"{_STIX_DIR}/STIXTwoText-Bold.otf",       "STIX-Bold"),
    (False, True):  (f"{_STIX_DIR}/STIXTwoText-Italic.otf",     "STIX-Italic"),
    (True,  True):  (f"{_STIX_DIR}/STIXTwoText-BoldItalic.otf", "STIX-BoldItalic"),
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

    DejaVu is preferred: correct sans-serif metrics, full Cyrillic coverage.
    STIX Two as fallback, then built-in Helvetica.
    Falls back to non-italic variant if the specific file is missing.
    """
    for variants in (_DEJAVU_VARIANTS, _STIX_VARIANTS):
        base_path = variants[(False, False)][0]
        if not base_path or not os.path.exists(base_path):
            continue
        path, name = variants[(is_bold, is_italic)]
        if path and os.path.exists(path):
            return path, name
        # Oblique/italic file missing — fall back to upright variant
        path, name = variants[(is_bold, False)]
        if path and os.path.exists(path):
            return path, name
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


_RED_FILL = (1.0, 0.82, 0.82)
_RED_BORDER = (0.85, 0.0, 0.0)


def build_pdf_highlight_skipped(
    original_pdf_path: str,
    blocks: list[dict],
    output_path: str,
) -> str:
    """Return original PDF with red highlights over regions that won't be translated.

    - Entire formula/code blocks → filled red rectangle.
    - Formula/code lines inside mixed blocks → filled red rectangle on line bbox.
    - Formula segments inside mixed lines → lighter border on segment bbox.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    doc = fitz.open(original_pdf_path)

    page_blocks: dict[int, list[dict]] = {}
    for block in blocks:
        if block["type"] == "text":
            page_blocks.setdefault(block["page"], []).append(block)

    for page_num_1, blk_list in page_blocks.items():
        page = doc[page_num_1 - 1]
        for block in blk_list:
            if is_formula_block(block["lines"]):
                page.draw_rect(
                    fitz.Rect(block["bbox"]),
                    color=_RED_BORDER, fill=_RED_FILL,
                    fill_opacity=0.4, width=0.8, overlay=True,
                )
            else:
                for line in block["lines"]:
                    lt = line.get("line_type", "prose")
                    if lt in ("formula", "code") and line.get("bbox"):
                        page.draw_rect(
                            fitz.Rect(line["bbox"]),
                            color=_RED_BORDER, fill=_RED_FILL,
                            fill_opacity=0.4, width=0.8, overlay=True,
                        )
                    elif lt == "mixed":
                        for seg in line.get("segments", []):
                            if seg["type"] in ("formula", "code"):
                                page.draw_rect(
                                    fitz.Rect(seg["bbox"]),
                                    color=_RED_BORDER, fill=_RED_FILL,
                                    fill_opacity=0.3, width=0.5, overlay=True,
                                )

    doc.save(output_path, garbage=4, deflate=True)
    doc.close()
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


def _insert_textbox_fit(
    page,
    bbox: fitz.Rect,
    text: str,
    fontsize: float,
    font_path: str | None,
    font_id: str,
    color: tuple,
    align: int = fitz.TEXT_ALIGN_LEFT,
) -> None:
    """Insert text into bbox, shrinking font up to 8× if it overflows."""
    for _ in range(8):
        kwargs = dict(
            fontsize=fontsize,
            fontname=font_id,
            color=color,
            align=align,
            overlay=True,
        )
        if font_path:
            kwargs["fontfile"] = font_path
        rc = page.insert_textbox(bbox, text, **kwargs)
        if rc >= 0:
            break
        fontsize = round(fontsize * 0.85, 2)


def build_pdf_inplace(
    original_pdf_path: str,
    translated_blocks: list[dict],
    output_path: str,
) -> str:
    """Replace prose spans in original PDF with translations, leaving formula spans untouched.

    For each translatable line:
      - "prose" lines: white-fill entire line bbox, rewrite translated text.
      - "mixed" lines: white-fill and rewrite only prose-segment bboxes; formula segments
        are never touched — their original rendering (incl. XObjects) is preserved as-is.
    Formula/code lines are skipped entirely — original text and fonts are preserved.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    doc = fitz.open(original_pdf_path)

    page_blocks: dict[int, list[dict]] = {}
    for block in translated_blocks:
        if block["type"] == "text":
            page_blocks.setdefault(block["page"], []).append(block)

    for page_num_1, blocks in page_blocks.items():
        page = doc[page_num_1 - 1]
        mat3 = fitz.Matrix(3.0, 3.0)

        # LaTeX PDFs store formulas in XObjects. apply_redactions() only removes content
        # from the main stream — XObjects are re-rendered on top of any redaction fill.
        # draw_rect (overlay) renders AFTER all page content including XObjects, so the
        # white fill truly covers original prose text.
        #
        # Formula SEGMENTS in mixed lines are intentionally NOT white-filled and NOT
        # captured as pixmaps. Capturing them at their bbox would include adjacent prose
        # from other lines due to Y-range overlap (subscripts/superscripts extend above/below
        # the mixed line's baseline). Leaving them untouched lets the original XObject
        # rendering remain intact.
        #
        # Formula LINES (whole lines classified as formula/code) inside a translatable block
        # ARE captured — an adjacent prose-line white-fill could partially cover them if
        # their Y ranges overlap at block boundaries.

        # Step 1: capture formula LINES as pixmaps before any overlay modifications.
        formula_line_captures: list[tuple[fitz.Rect, fitz.Pixmap]] = []
        for block in blocks:
            if is_formula_block(block["lines"]):
                continue
            for line in block["lines"]:
                lt = line.get("line_type", "prose")
                if lt in ("formula", "code"):
                    bbox = line.get("bbox") or block["bbox"]
                    r = fitz.Rect(bbox)
                    formula_line_captures.append((r, page.get_pixmap(matrix=mat3, clip=r)))

        # Step 2: white-fill prose areas (overlay covers XObjects), write translated text.
        for block in blocks:
            if is_formula_block(block["lines"]):
                continue
            for line in block["lines"]:
                lt = line.get("line_type", "prose")
                if lt in ("formula", "code"):
                    continue

                translated = line["text"]
                fontsize = line["size"]
                raw_color = line["color"]
                color = _int_color_to_rgb(raw_color) if isinstance(raw_color, int) else (0, 0, 0)
                font_path, font_id = _pick_font(line.get("bold", False), line.get("italic", False))
                segs = line.get("segments", [])
                bbox = fitz.Rect(line.get("bbox") or block["bbox"])

                if not segs or lt == "prose" or "[F]" not in translated:
                    # Pure prose line: cover full bbox and write translation.
                    page.draw_rect(bbox, color=None, fill=(1, 1, 1))
                    _insert_textbox_fit(page, bbox, translated, fontsize, font_path, font_id, color)
                else:
                    # Mixed line: cover and rewrite only prose segment bboxes.
                    # Formula segment areas are deliberately left untouched.
                    prose_segs = [s for s in segs if s["type"] == "prose"]
                    parts = [p.strip() for p in translated.split("[F]") if p.strip()]
                    for i, text in enumerate(parts):
                        if i >= len(prose_segs):
                            break
                        seg_rect = fitz.Rect(prose_segs[i]["bbox"])
                        # Right-align when a formula immediately follows this prose segment.
                        # This keeps translated text flush against the formula boundary,
                        # preventing gaps caused by font-width differences between the
                        # original math font and the replacement DejaVu font.
                        has_formula_right = any(
                            s["type"] != "prose"
                            and fitz.Rect(s["bbox"]).x0 >= seg_rect.x1 - 2
                            for s in segs
                        )
                        align = fitz.TEXT_ALIGN_RIGHT if has_formula_right else fitz.TEXT_ALIGN_LEFT
                        page.draw_rect(seg_rect, color=None, fill=(1, 1, 1))
                        _insert_textbox_fit(page, seg_rect, text, fontsize, font_path, font_id, color, align)

        # Step 3: paste formula LINE pixmaps back — restores any formula lines that
        # were partially covered by adjacent prose-line white-fills.
        for r, pix in formula_line_captures:
            page.insert_image(r, pixmap=pix)

    doc.save(output_path, garbage=4, deflate=True)
    doc.close()
    return output_path
