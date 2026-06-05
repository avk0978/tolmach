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


def _measure_textbox_height(
    text: str,
    fontsize: float,
    font_path: str | None,
    font_id: str,
    lineheight_ratio: float,
    width: float,
) -> float:
    """Return height in points needed to render text in a box of given width.

    lineheight_ratio is the PyMuPDF lineheight multiplier (e.g. 1.2), NOT absolute points.
    """
    TALL = 10000.0
    tmp = fitz.open()
    pg = tmp.new_page(width=width, height=TALL)
    kw: dict = {"fontsize": fontsize, "fontname": font_id, "lineheight": lineheight_ratio}
    if font_path:
        kw["fontfile"] = font_path
    rc = pg.insert_textbox(fitz.Rect(0, 0, width, TALL), text, **kw)
    tmp.close()
    return TALL - max(rc, 0.0)


def build_pdf_inplace(
    original_pdf_path: str,
    translated_blocks: list[dict],
    output_path: str,
) -> str:
    """Block-level reflow: each prose block is rendered as one textbox.

    Translated text wraps naturally within the block width.  If the translation
    overflows the page, a new blank page is inserted after the original and
    remaining blocks are placed there.  Formula lines and formula segments are
    captured as pixmaps before any modification and restored at their shifted
    positions.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    doc = fitz.open(original_pdf_path)

    page_blocks: dict[int, list[dict]] = {}
    for block in translated_blocks:
        if block["type"] == "text":
            page_blocks.setdefault(block["page"], []).append(block)

    # Process pages in ascending order; track how many extra pages were
    # inserted before the current one so we can find its adjusted index.
    extra_before = 0

    for page_num_1, blocks in sorted(page_blocks.items()):
        orig_idx = (page_num_1 - 1) + extra_before
        page = doc[orig_idx]
        mat3 = fitz.Matrix(3.0, 3.0)
        PAGE_H = page.rect.height
        PAGE_W = page.rect.width

        blocks_sorted = sorted(blocks, key=lambda b: b["bbox"][1])

        # Top margin: y of first content block on this page.
        TOP_MARGIN = blocks_sorted[0]["bbox"][1] if blocks_sorted else 36.0

        # ── Phase 1: capture formula content before any page modification ──────
        formula_captures: list[tuple[fitz.Rect, fitz.Pixmap, dict]] = []

        for block in blocks_sorted:
            if is_formula_block(block["lines"]):
                r = fitz.Rect(block["bbox"])
                formula_captures.append((r, page.get_pixmap(matrix=mat3, clip=r), block))
            else:
                for line in block["lines"]:
                    lt = line.get("line_type", "prose")
                    line_r = fitz.Rect(line.get("bbox") or block["bbox"])
                    if lt in ("formula", "code"):
                        formula_captures.append((line_r, page.get_pixmap(matrix=mat3, clip=line_r), block))
                    else:
                        for seg in line.get("segments", []):
                            if seg["type"] != "prose":
                                seg_r = fitz.Rect(seg["bbox"])
                                clipped = fitz.Rect(seg_r.x0, line_r.y0, seg_r.x1, line_r.y1)
                                if not clipped.is_empty:
                                    formula_captures.append((clipped, page.get_pixmap(matrix=mat3, clip=clipped), block))

        # ── Phase 2: calculate new positions, wrapping to new pages ──────────
        # block_layout[id(block)] = {actual_y0, actual_height, page_offset, prose_data}
        block_layout: dict[int, dict] = {}
        page_offset = 0   # 0 = original page; 1, 2, … = inserted overflow pages
        next_y = 0.0      # next available Y on the current overflow page

        for block in blocks_sorted:
            bid = id(block)
            bx0, by0, bx1, by1 = block["bbox"]
            orig_height = by1 - by0
            block_width = bx1 - bx0

            # On the original page honour the original Y order; on overflow pages
            # just stack blocks top-to-bottom from the top margin.
            if page_offset == 0:
                actual_y0 = max(by0, next_y)
            else:
                actual_y0 = max(next_y, TOP_MARGIN)

            if is_formula_block(block["lines"]):
                actual_height = orig_height
                prose_data = None
            else:
                prose_lines = [l for l in block["lines"]
                               if l.get("line_type", "prose") not in ("formula", "code")]
                if not prose_lines:
                    actual_height = orig_height
                    prose_data = None
                else:
                    text_parts: list[str] = []
                    for line in prose_lines:
                        raw = line.get("text", "")
                        pt = " ".join(p.strip() for p in raw.split("[F]") if p.strip())
                        if pt:
                            text_parts.append(pt)
                    combined = "\n".join(text_parts)

                    first = prose_lines[0]
                    fontsize: float = first["size"]
                    bold: bool = first.get("bold", False)
                    italic: bool = first.get("italic", False)
                    raw_color = first["color"]
                    color = _int_color_to_rgb(raw_color) if isinstance(raw_color, int) else (0, 0, 0)
                    font_path, font_id = _pick_font(bold, italic)

                    lrects = [fitz.Rect(l.get("bbox") or block["bbox"]) for l in prose_lines]
                    if len(lrects) > 1:
                        gaps = [lrects[i + 1].y0 - lrects[i].y0
                                for i in range(len(lrects) - 1)
                                if lrects[i + 1].y0 > lrects[i].y0]
                        lh_pts = sum(gaps) / len(gaps) if gaps else fontsize * 1.2
                    else:
                        lh_pts = max(lrects[0].height, fontsize * 1.2)
                    lhr = max(lh_pts / fontsize, 1.0) if fontsize > 0 else 1.2

                    needed = (
                        _measure_textbox_height(combined, fontsize, font_path, font_id, lhr, block_width)
                        if combined.strip() else orig_height
                    )
                    actual_height = max(orig_height, needed)
                    prose_data = {
                        "text": combined,
                        "fontsize": fontsize,
                        "font_path": font_path,
                        "font_id": font_id,
                        "color": color,
                        "lineheight": lhr,
                    }

            # Overflow: if the block would start past the page bottom, move it
            # to the next page.  Blocks that straddle the boundary stay on the
            # current page (PyMuPDF clips at the page edge).
            if actual_y0 >= PAGE_H:
                page_offset += 1
                actual_y0 = TOP_MARGIN
                next_y = TOP_MARGIN

            block_layout[bid] = {
                "actual_y0": actual_y0,
                "actual_height": actual_height,
                "page_offset": page_offset,
                "prose_data": prose_data,
            }
            next_y = actual_y0 + actual_height

        # ── Insert blank overflow pages right after the original page ─────────
        n_extra = max((v["page_offset"] for v in block_layout.values()), default=0)
        for k in range(n_extra):
            doc.insert_page(orig_idx + k + 1, width=PAGE_W, height=PAGE_H)
        extra_before += n_extra

        # Re-fetch original page (its index is unchanged; we inserted after it).
        page = doc[orig_idx]

        # ── Phase 3: white-fill block areas ──────────────────────────────────
        # For blocks staying on the original page: fill original + expansion area.
        # For blocks moved to an overflow page: fill only the original position
        # (the overflow page is blank — nothing to erase there).
        for block in blocks_sorted:
            info = block_layout.get(id(block))
            if info is None:
                continue
            bx0, by0, bx1, by1 = block["bbox"]
            if info["page_offset"] == 0:
                new_y0 = info["actual_y0"]
                new_y1 = new_y0 + info["actual_height"]
                fill = fitz.Rect(bx0, min(by0, new_y0), bx1, max(by1, new_y1))
            else:
                fill = fitz.Rect(bx0, by0, bx1, by1)
            page.draw_rect(fill, color=None, fill=(1, 1, 1))

        # ── Phase 4: render translated prose ─────────────────────────────────
        for block in blocks_sorted:
            info = block_layout.get(id(block))
            if info is None or info["prose_data"] is None:
                continue
            pd = info["prose_data"]
            bx0, _, bx1, _ = block["bbox"]
            render_page = doc[orig_idx + info["page_offset"]]
            new_bbox = fitz.Rect(bx0, info["actual_y0"], bx1, info["actual_y0"] + info["actual_height"])
            kw = dict(
                fontsize=pd["fontsize"],
                fontname=pd["font_id"],
                color=pd["color"],
                lineheight=pd["lineheight"],
                align=fitz.TEXT_ALIGN_LEFT,
                overlay=True,
            )
            if pd["font_path"]:
                kw["fontfile"] = pd["font_path"]
            render_page.insert_textbox(new_bbox, pd["text"], **kw)

        # ── Phase 5: restore formula captures at shifted positions ────────────
        for orig_r, pix, block in formula_captures:
            info = block_layout.get(id(block))
            if info is None:
                page.insert_image(orig_r, pixmap=pix)
                continue
            y_delta = info["actual_y0"] - block["bbox"][1]
            render_page = doc[orig_idx + info["page_offset"]]
            shifted = fitz.Rect(orig_r.x0, orig_r.y0 + y_delta, orig_r.x1, orig_r.y1 + y_delta)
            render_page.insert_image(shifted, pixmap=pix)

    doc.save(output_path, garbage=4, deflate=True)
    doc.close()
    return output_path
