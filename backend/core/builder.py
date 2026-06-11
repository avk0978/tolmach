import os
import re
import logging
import fitz
from core.extractor import is_formula_block

_blog = logging.getLogger("builder_layout")
if not _blog.handlers:
    _fh = logging.FileHandler("/tmp/tolmach_builder.log", encoding="utf-8")
    _fh.setFormatter(logging.Formatter("%(message)s"))
    _blog.addHandler(_fh)
    _blog.setLevel(logging.DEBUG)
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


def _layout_mixed_line_segs(
    parts: list[str],
    seg_orig_rects: list[fitz.Rect],
    bx0: float, bx1: float, target_y0: float,
    fontsize: float, font_path: str | None, font_id: str,
    lineheight_ratio: float,
) -> list[fitz.Rect | None]:
    """Word-wrap simulation: placement rects for formula segs in a mixed line.

    parts: raw.split("[F]") — prose parts surrounding formula positions.
    seg_orig_rects: original bboxes of formula segs (clipped to line height).
    Returns one Rect per seg (or None on error).
    Word-level wrapping mirrors insert_textbox behaviour so seg x positions
    land correctly after translated prose wraps onto a second visual line.
    """
    n_segs = len(parts) - 1
    if n_segs <= 0:
        return []
    try:
        fnt = fitz.Font(fontfile=font_path) if font_path else fitz.Font(fontname=font_id)
    except Exception:
        return [None] * n_segs

    line_h = fontsize * lineheight_ratio
    SPACE_W = fnt.text_length(" ", fontsize=fontsize)
    cur_x = bx0
    cur_y = target_y0
    result: list[fitz.Rect | None] = []

    def _place_word(word: str) -> None:
        nonlocal cur_x, cur_y
        ww = fnt.text_length(word, fontsize=fontsize)
        if cur_x + ww > bx1 and cur_x > bx0:
            cur_x = bx0
            cur_y += line_h
        cur_x += ww

    for i, part in enumerate(parts):
        # Lay out this prose part word by word (matches insert_textbox wrapping).
        tokens = part.split(" ")
        for j, tok in enumerate(tokens):
            if tok:
                _place_word(tok)
            # Add inter-word space (clamped so we never exceed bx1).
            if j < len(tokens) - 1:
                cur_x = min(cur_x + SPACE_W, bx1)

        # Formula seg that follows this prose part.
        if i < n_segs:
            if i < len(seg_orig_rects):
                seg_r = seg_orig_rects[i]
                seg_w = max(seg_r.x1 - seg_r.x0, 1.0)
                seg_h = seg_r.y1 - seg_r.y0
            else:
                seg_w, seg_h = fontsize * 0.6, line_h
            if cur_x + seg_w > bx1 and cur_x > bx0:
                cur_x = bx0
                cur_y += line_h
            result.append(fitz.Rect(cur_x, cur_y, cur_x + seg_w, cur_y + seg_h))
            cur_x += seg_w

    return result


def _merge_formula_groups(sorted_blocks: list[dict]) -> list[dict]:
    """Merge formula blocks at the same visual Y into synthetic group blocks.

    Formula components of one display equation (∑ body, superscript N-1,
    subscript i=0, fraction bar, etc.) live in separate PDF text blocks but
    share the same Y range.  Grouping them lets reflow shift the whole formula
    as one unit so its pieces don't spread apart.

    Two formula blocks are in the same group when their Y ranges are within
    3 pt of each other (they touch or have a small rendering gap).
    """
    # Pass 1: cluster formula blocks by Y-overlap
    gid_counter = 0
    bid_to_gid: dict[int, int] = {}
    gid_bounds: dict[int, list[float]] = {}  # gid -> [x0, y0, x1, y1]

    for block in sorted_blocks:
        if not is_formula_block(block["lines"]):
            continue
        bx0, by0, bx1, by1 = block["bbox"]
        matched: int | None = None
        for gid, gr in gid_bounds.items():
            if by0 <= gr[3] + 3 and by1 >= gr[1] - 3:
                matched = gid
                break
        if matched is None:
            matched = gid_counter
            gid_counter += 1
            gid_bounds[matched] = [bx0, by0, bx1, by1]
        else:
            gr = gid_bounds[matched]
            gr[0] = min(gr[0], bx0)
            gr[1] = min(gr[1], by0)
            gr[2] = max(gr[2], bx1)
            gr[3] = max(gr[3], by1)
        bid_to_gid[id(block)] = matched

    # Pass 2: collect members per group
    gid_members: dict[int, list[dict]] = {}
    for block in sorted_blocks:
        if is_formula_block(block["lines"]):
            gid = bid_to_gid[id(block)]
            gid_members.setdefault(gid, []).append(block)

    # Pass 3: build result, replacing multi-member groups with synthetic blocks
    seen_gids: set[int] = set()
    result: list[dict] = []
    for block in sorted_blocks:
        if not is_formula_block(block["lines"]):
            result.append(block)
            continue
        gid = bid_to_gid[id(block)]
        if gid in seen_gids:
            continue
        seen_gids.add(gid)
        members = gid_members[gid]
        if len(members) == 1:
            result.append(members[0])
        else:
            gr = gid_bounds[gid]
            result.append({
                "_is_group": True,
                "_members": members,
                "page": members[0]["page"],
                "bbox": (gr[0], gr[1], gr[2], gr[3]),
                "type": "text",
                "lines": [],  # is_formula_block([]) == True
            })
    return result


def build_pdf_inplace(
    original_pdf_path: str,
    translated_blocks: list[dict],
    output_path: str,
) -> str:
    """Block-level reflow with per-line Y tracking for mixed blocks.

    Pure prose blocks: combined into one insert_textbox (natural wrap).
    Formula blocks: captured as pixmap, restored at shifted position.
    Mixed blocks (prose + formula lines): per-line rendering so formula lines
      stay aligned with their translated prose neighbours.
    Page overflow: blank pages inserted when content exceeds page height.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    doc = fitz.open(original_pdf_path)

    page_blocks: dict[int, list[dict]] = {}
    for block in translated_blocks:
        if block["type"] == "text":
            page_blocks.setdefault(block["page"], []).append(block)

    extra_before = 0

    for page_num_1, blocks in sorted(page_blocks.items()):
        orig_idx = (page_num_1 - 1) + extra_before
        page = doc[orig_idx]
        mat3 = fitz.Matrix(3.0, 3.0)
        PAGE_H = page.rect.height
        PAGE_W = page.rect.width

        blocks_sorted = sorted(blocks, key=lambda b: b["bbox"][1])
        TOP_MARGIN = blocks_sorted[0]["bbox"][1] if blocks_sorted else 36.0

        # Group formula blocks that share the same visual Y row so they shift
        # as a unit (prevents display-equation components from spreading apart).
        effective_blocks = _merge_formula_groups(blocks_sorted)

        # ── Phase 1: capture formula content ─────────────────────────────────
        # cap_type: "block" | "line" | "seg"
        formula_captures: list[dict] = []

        for block in effective_blocks:
            if is_formula_block(block["lines"]):
                r = fitz.Rect(block["bbox"])
                formula_captures.append({
                    "cap_type": "block", "block": block,
                    "line_idx": None, "orig_r": r,
                    "pix": page.get_pixmap(matrix=mat3, clip=r),
                })
            else:
                for li, line in enumerate(block["lines"]):
                    lt = line.get("line_type", "prose")
                    line_r = fitz.Rect(line.get("bbox") or block["bbox"])
                    if lt in ("formula", "code"):
                        formula_captures.append({
                            "cap_type": "line", "block": block,
                            "line_idx": li, "orig_r": line_r,
                            "pix": page.get_pixmap(matrix=mat3, clip=line_r),
                        })
                    else:
                        seg_idx_in_line = 0
                        for seg in line.get("segments", []):
                            if seg["type"] != "prose":
                                seg_r = fitz.Rect(seg["bbox"])
                                # Clip to the line's Y range so we don't capture
                                # pixels from adjacent lines above/below.
                                # line_r.y0 = min(all span y0) which already includes
                                # superscripts; line_r.y1 includes subscripts.
                                clipped = fitz.Rect(seg_r.x0, line_r.y0, seg_r.x1, line_r.y1)
                                if not clipped.is_empty:
                                    formula_captures.append({
                                        "cap_type": "seg", "block": block,
                                        "line_idx": li, "seg_idx": seg_idx_in_line,
                                        "orig_r": clipped,
                                        "pix": page.get_pixmap(matrix=mat3, clip=clipped),
                                    })
                                    seg_idx_in_line += 1

        # ── Phase 2: compute layout ────────────────────────────────────────
        # For blocks with formula lines: per-line Y map.
        # line_y_map[li] = (target_y0, target_height, page_offset_of_this_line)
        block_layout: dict[int, dict] = {}
        page_offset = 0
        next_y = 0.0

        for idx, block in enumerate(effective_blocks):
            bid = id(block)
            bx0, by0, bx1, by1 = block["bbox"]
            orig_height = by1 - by0
            block_width = bx1 - bx0

            if page_offset == 0:
                actual_y0 = max(by0, next_y)
            else:
                actual_y0 = max(next_y, TOP_MARGIN)

            if actual_y0 + orig_height > PAGE_H:
                page_offset += 1
                actual_y0 = TOP_MARGIN
                next_y = TOP_MARGIN

            if is_formula_block(block["lines"]):
                # Look-ahead: if the next non-formula block won't fit after this formula,
                # move the formula to the next page too — prevents formula being "stranded"
                # on page N while the prose that follows it overflows to page N+1.
                _lookahead_triggered = False
                for nb in effective_blocks[idx + 1:]:
                    if not is_formula_block(nb.get("lines", [])):
                        nb_h = nb["bbox"][3] - nb["bbox"][1]
                        if actual_y0 + orig_height + nb_h > PAGE_H:
                            page_offset += 1
                            actual_y0 = TOP_MARGIN
                            next_y = TOP_MARGIN
                            _lookahead_triggered = True
                        break
                block_layout[bid] = {
                    "actual_y0": actual_y0, "actual_height": orig_height,
                    "page_offset": page_offset, "prose_data": None,
                    "has_formula_lines": False, "line_y_map": None,
                }
                next_y = actual_y0 + orig_height
                continue

            has_formula_lines = any(
                l.get("line_type", "prose") in ("formula", "code", "mixed")
                for l in block["lines"]
            )

            if has_formula_lines:
                # Per-line rendering: each line gets its own Y position.
                # Lines whose original y0 falls within ROW_Y_THRESH of the first line
                # in the current row share the same target_y — this preserves inline
                # fractions and side-by-side formula+prose that PyMuPDF splits into
                # multiple "lines" at nearly the same vertical position.
                ROW_Y_THRESH = 8.0
                # tuple: (target_y0, height, page_offset, prose_x0)
                line_y_map: dict[int, tuple[float, float, int, float]] = {}
                cur_off = page_offset
                line_y = actual_y0
                row_start_y = actual_y0
                row_first_orig_y0: float | None = None
                row_max_h = 0.0
                row_formula_x1: float = bx0  # rightmost formula edge in current row
                _blog.debug("PH2 block bbox=%s actual_y0=%.1f", list(map(lambda v: round(v,1), block["bbox"])), actual_y0)

                for li, line in enumerate(block["lines"]):
                    lt = line.get("line_type", "prose")
                    lr = fitz.Rect(line.get("bbox") or block["bbox"])
                    orig_lh = lr.height if lr.height > 1 else line.get("size", 12) * 1.2
                    line_orig_y0 = lr.y0

                    same_row = (row_first_orig_y0 is not None
                                and abs(line_orig_y0 - row_first_orig_y0) <= ROW_Y_THRESH)

                    if not same_row:
                        # Advance past the previous row before starting a new one.
                        if row_first_orig_y0 is not None:
                            line_y = row_start_y + row_max_h
                            if line_y >= PAGE_H:
                                cur_off += 1
                                line_y = TOP_MARGIN
                        row_start_y = line_y
                        row_first_orig_y0 = line_orig_y0
                        row_max_h = 0.0
                        row_formula_x1 = bx0  # reset formula extent for new row

                    if lt in ("formula", "code"):
                        # Track the rightmost edge of formula lines in this row
                        # so prose on the same row can start after them.
                        row_formula_x1 = max(row_formula_x1, lr.x1)
                        actual_lh = orig_lh
                        prose_x0 = bx0
                    else:
                        prose_x0 = row_formula_x1  # prose starts after any formula in the row
                        raw = line.get("text", "")
                        prose_text = " ".join(p.strip() for p in raw.split("[F]") if p.strip())
                        fontsize = line.get("size", 12.0)
                        fp, fi = _pick_font(line.get("bold", False), line.get("italic", False))
                        lhr = max(orig_lh / fontsize, 1.0) if fontsize > 0 else 1.2
                        prose_width = max(bx1 - prose_x0, block_width * 0.3)
                        if prose_text.strip():
                            measured = _measure_textbox_height(prose_text, fontsize, fp, fi, lhr, prose_width)
                            actual_lh = max(orig_lh, measured)
                        else:
                            actual_lh = orig_lh

                    line_y_map[li] = (row_start_y, actual_lh, cur_off, prose_x0)
                    row_max_h = max(row_max_h, actual_lh)
                    _blog.debug("  line[%d] %s orig_y0=%.1f target_y=%.1f h=%.1f%s%s",
                                li, lt, line_orig_y0, row_start_y, actual_lh,
                                " [row]" if same_row else "",
                                f" text={prose_text[:40]!r}" if lt not in ("formula", "code") else "")

                # Advance past the final row.
                line_y = row_start_y + row_max_h

                page_offset = max(page_offset, cur_off)
                block_layout[bid] = {
                    "actual_y0": actual_y0,
                    "actual_height": line_y - actual_y0,
                    "page_offset": cur_off,
                    "prose_data": None,
                    "has_formula_lines": True,
                    "line_y_map": line_y_map,
                }
                next_y = line_y

            else:
                # Pure prose block: combine all lines into one textbox.
                prose_lines = [l for l in block["lines"]
                               if l.get("line_type", "prose") not in ("formula", "code")]
                text_parts: list[str] = []
                for line in prose_lines:
                    raw = line.get("text", "")
                    pt = " ".join(p.strip() for p in raw.split("[F]") if p.strip())
                    if pt:
                        text_parts.append(pt)
                combined = "\n".join(text_parts)

                effective_bx1 = bx1
                if prose_lines:
                    first = prose_lines[0]
                    fontsize = first["size"]
                    raw_color = first["color"]
                    color = _int_color_to_rgb(raw_color) if isinstance(raw_color, int) else (0, 0, 0)
                    font_path, font_id = _pick_font(first.get("bold", False), first.get("italic", False))
                    lrects = [fitz.Rect(l.get("bbox") or block["bbox"]) for l in prose_lines]
                    if len(lrects) > 1:
                        gaps = [lrects[i + 1].y0 - lrects[i].y0
                                for i in range(len(lrects) - 1)
                                if lrects[i + 1].y0 > lrects[i].y0]
                        lh_pts = sum(gaps) / len(gaps) if gaps else fontsize * 1.2
                    else:
                        lh_pts = max(lrects[0].height, fontsize * 1.2)
                    lhr = max(lh_pts / fontsize, 1.0) if fontsize > 0 else 1.2
                    if combined.strip():
                        needed = _measure_textbox_height(
                            combined, fontsize, font_path, font_id, lhr, block_width)
                        # If text overflows the original block height, first try widening
                        # the block to the page right margin before adding extra height.
                        if needed > orig_height:
                            max_right = PAGE_W - 20
                            if bx1 < max_right:
                                wider = max_right - bx0
                                needed = _measure_textbox_height(
                                    combined, fontsize, font_path, font_id, lhr, wider)
                                effective_bx1 = bx0 + wider
                    else:
                        needed = orig_height
                    actual_height = max(orig_height, needed)
                    prose_data: dict | None = {
                        "text": combined, "fontsize": fontsize,
                        "font_path": font_path, "font_id": font_id,
                        "color": color, "lineheight": lhr,
                    }
                else:
                    actual_height = orig_height
                    prose_data = None

                # Re-check overflow after computing actual height — translated text
                # may be taller than the original, causing the block to cross the
                # page boundary even though orig_height fit on the current page.
                if actual_y0 + actual_height > PAGE_H:
                    page_offset += 1
                    actual_y0 = TOP_MARGIN

                block_layout[bid] = {
                    "actual_y0": actual_y0, "actual_height": actual_height,
                    "page_offset": page_offset, "prose_data": prose_data,
                    "has_formula_lines": False, "line_y_map": None,
                    "effective_bx1": effective_bx1,
                }
                next_y = actual_y0 + actual_height

        # ── Insert blank overflow pages ─────────────────────────────────────
        n_extra = max((v["page_offset"] for v in block_layout.values()), default=0)
        for k in range(n_extra):
            doc.insert_page(orig_idx + k + 1, width=PAGE_W, height=PAGE_H)
        extra_before += n_extra

        page = doc[orig_idx]

        # ── Phase 3: white-fill original block areas on the original page ────
        for block in effective_blocks:
            bx0, by0, bx1, by1 = block["bbox"]
            info = block_layout.get(id(block))
            if info is None:
                continue
            ebx1 = max(bx1, info.get("effective_bx1", bx1))
            page_off = info.get("page_offset", 0)
            if page_off == 0 and info["actual_y0"] < PAGE_H:
                new_y1 = min(info["actual_y0"] + info["actual_height"], PAGE_H)
                fill = fitz.Rect(bx0, min(by0, info["actual_y0"]), ebx1, max(by1, new_y1))
            else:
                # Block overflowed to another page: erase only the original position.
                fill = fitz.Rect(bx0, by0, ebx1, by1)
            page.draw_rect(fill, color=None, fill=(1, 1, 1))

        # ── Phase 4: render translated prose ─────────────────────────────────
        # seg_positions: (id(block), line_idx, seg_idx) → (Rect, render_page_idx)
        seg_positions: dict[tuple[int, int, int], tuple[fitz.Rect, int]] = {}

        for block in effective_blocks:
            info = block_layout.get(id(block))
            if info is None:
                continue
            bx0, _, bx1, _ = block["bbox"]

            if info["has_formula_lines"]:
                # Per-line rendering
                lym = info["line_y_map"]
                for li, line in enumerate(block["lines"]):
                    lt_cur = line.get("line_type", "prose")
                    if lt_cur in ("formula", "code"):
                        continue
                    entry = lym.get(li) if lym else None
                    if entry is None:
                        continue
                    target_y0, target_height, line_off, prose_x0 = entry
                    raw = line.get("text", "")
                    prose_text = " ".join(p.strip() for p in raw.split("[F]") if p.strip())
                    if not prose_text.strip():
                        continue
                    fontsize = line.get("size", 12.0)
                    raw_color = line.get("color", 0)
                    color = _int_color_to_rgb(raw_color) if isinstance(raw_color, int) else (0, 0, 0)
                    fp, fi = _pick_font(line.get("bold", False), line.get("italic", False))
                    lr = fitz.Rect(line.get("bbox") or block["bbox"])
                    orig_lh = lr.height if lr.height > 1 else fontsize * 1.2
                    lhr = max(orig_lh / fontsize, 1.0) if fontsize > 0 else 1.2
                    kw = dict(fontsize=fontsize, fontname=fi, color=color,
                              lineheight=lhr, align=fitz.TEXT_ALIGN_LEFT, overlay=True)
                    if fp:
                        kw["fontfile"] = fp
                    render_page = doc[orig_idx + line_off]
                    render_page.insert_textbox(
                        fitz.Rect(prose_x0, target_y0, bx1, target_y0 + target_height),
                        prose_text, **kw,
                    )
                    # For mixed lines: compute word-wrap positions for formula segs.
                    if lt_cur == "mixed":
                        parts = raw.split("[F]")
                        seg_rects_orig: list[fitz.Rect] = []
                        for seg in line.get("segments", []):
                            if seg["type"] != "prose":
                                sr = fitz.Rect(seg["bbox"])
                                sr_clipped = fitz.Rect(sr.x0, lr.y0, sr.x1, lr.y1)
                                seg_rects_orig.append(sr_clipped)
                        if seg_rects_orig:
                            placed = _layout_mixed_line_segs(
                                parts, seg_rects_orig,
                                prose_x0, bx1, target_y0,
                                fontsize, fp, fi, lhr,
                            )
                            for fi_idx, rect in enumerate(placed):
                                if rect is not None:
                                    seg_positions[(id(block), li, fi_idx)] = (
                                        rect, orig_idx + line_off
                                    )

            elif info["prose_data"] is not None:
                pd = info["prose_data"]
                render_page = doc[orig_idx + info["page_offset"]]
                ebx1 = info.get("effective_bx1", bx1)
                new_bbox = fitz.Rect(bx0, info["actual_y0"], ebx1, info["actual_y0"] + info["actual_height"])
                kw = dict(fontsize=pd["fontsize"], fontname=pd["font_id"], color=pd["color"],
                          lineheight=pd["lineheight"], align=fitz.TEXT_ALIGN_LEFT, overlay=True)
                if pd["font_path"]:
                    kw["fontfile"] = pd["font_path"]
                render_page.insert_textbox(new_bbox, pd["text"], **kw)

        # ── Phase 5: restore formula captures ────────────────────────────────
        # Track the last placed formula element for cross-block anchor logic.
        _last_f_block = None
        _last_f_orig_y0: float | None = None
        _last_f_orig_x0: float | None = None
        _last_f_orig_x1: float | None = None
        _last_f_placed_y0: float | None = None
        _last_f_placed_x0: float | None = None
        _last_f_page_idx: int | None = None

        for cap in formula_captures:
            block = cap["block"]
            info = block_layout.get(id(block))
            orig_r: fitz.Rect = cap["orig_r"]
            pix = cap["pix"]

            if info is None:
                page.insert_image(orig_r, pixmap=pix)
                continue

            cap_type: str = cap["cap_type"]

            if cap_type == "block":
                y_delta = info["actual_y0"] - block["bbox"][1]
                rp_idx = orig_idx + info["page_offset"]
                render_page = doc[rp_idx]

            elif cap_type in ("line", "seg") and info.get("has_formula_lines"):
                li = cap["line_idx"]

                # For seg caps: check if Phase 4 computed a word-wrap position.
                if cap_type == "seg":
                    fi_idx = cap.get("seg_idx", 0)
                    sp_key = (id(block), li, fi_idx)
                    if sp_key in seg_positions:
                        rect, rp_idx = seg_positions[sp_key]
                        render_page = doc[rp_idx]
                        render_page.insert_image(rect, pixmap=pix)
                        _blog.debug("PH5 seg(wordwrap) block=%s line[%d] seg[%d] → rect=%s",
                                    list(map(lambda v: round(v,1), block["bbox"])), li, fi_idx,
                                    list(map(lambda v: round(v,1), rect)))
                        _last_f_block = block
                        _last_f_orig_y0 = orig_r.y0
                        _last_f_orig_x0 = orig_r.x0
                        _last_f_orig_x1 = orig_r.x1
                        _last_f_placed_y0 = rect.y0
                        _last_f_placed_x0 = rect.x0
                        _last_f_page_idx = rp_idx
                        continue

                lym = info.get("line_y_map")
                entry = lym.get(li) if lym else None
                if entry is None:
                    y_delta = info["actual_y0"] - block["bbox"][1]
                    rp_idx = orig_idx + info.get("page_offset", 0)
                    render_page = doc[rp_idx]
                    _blog.debug("PH5 %s block=%s line[%d] orig_r.y0=%.1f → no lym entry, y_delta=%.1f → placed_y0=%.1f",
                                cap_type, list(map(lambda v: round(v,1), block["bbox"])), li,
                                orig_r.y0, y_delta, orig_r.y0 + y_delta)
                else:
                    target_y0, _, line_off, _ = entry
                    orig_line_y0 = fitz.Rect(block["lines"][li].get("bbox") or block["bbox"]).y0
                    y_delta = target_y0 - orig_line_y0
                    rp_idx = orig_idx + line_off
                    render_page = doc[rp_idx]
                    _blog.debug("PH5 %s block=%s line[%d] orig_r.y0=%.1f orig_line_y0=%.1f target_y0=%.1f y_delta=%.1f → placed_y0=%.1f",
                                cap_type, list(map(lambda v: round(v,1), block["bbox"])), li,
                                orig_r.y0, orig_line_y0, target_y0, y_delta, orig_r.y0 + y_delta)

            else:
                y_delta = info["actual_y0"] - block["bbox"][1]
                rp_idx = orig_idx + info.get("page_offset", 0)
                render_page = doc[rp_idx]
                _blog.debug("PH5 %s(prose) block=%s line[%s] orig_r.y0=%.1f y_delta=%.1f → placed_y0=%.1f",
                            cap_type, list(map(lambda v: round(v,1), block["bbox"])),
                            cap.get("line_idx"), orig_r.y0, y_delta, orig_r.y0 + y_delta)

            # Save original x before any anchor modifications.
            _cap_orig_x0 = orig_r.x0
            _cap_orig_x1 = orig_r.x1

            # Anchor cross-block formula components to preserve original spacing.
            # Fixes subscript/superscript groups that span two adjacent blocks: e.g.
            # ∏^{N-1} in block A and _{j=0}(x-xj) in block B — after word-wrap the
            # seg cap for ∏ moves to a new x while the line cap stays at original x,
            # creating a large visual gap.
            if (cap_type in ("line", "seg")
                    and _last_f_block is not None
                    and block is not _last_f_block
                    and rp_idx == _last_f_page_idx):
                dy_orig = orig_r.y0 - _last_f_orig_y0
                # True side-by-side: this formula's y0 falls inside the previous block's
                # y range — the blocks overlap vertically in the original layout.
                # Sequential blocks don't qualify (their y0 > prev block's y1).
                if 0 < dy_orig and orig_r.y0 < _last_f_block["bbox"][3]:
                    # Y-anchor: snap upward only (never push down).
                    anchored_y0 = _last_f_placed_y0 + dy_orig
                    if anchored_y0 < orig_r.y0 + y_delta:
                        _blog.debug("PH5 y-anchor %s block=%s: placed_y0 %.1f→%.1f (dy_orig=%.1f)",
                                    cap_type, list(map(lambda v: round(v,1), block["bbox"])),
                                    orig_r.y0 + y_delta, anchored_y0, dy_orig)
                        y_delta = anchored_y0 - orig_r.y0

                    # X-anchor: if the previous cap was shifted in x by word-wrap,
                    # apply the same dx so adjacent formula pieces stay together.
                    if (_last_f_orig_x0 is not None and _last_f_placed_x0 is not None
                            and _last_f_orig_x1 is not None):
                        dx_placed = _last_f_placed_x0 - _last_f_orig_x0
                        if (dx_placed != 0
                                and _last_f_orig_x0 <= orig_r.x0 <= _last_f_orig_x1 + 5):
                            new_x0 = orig_r.x0 + dx_placed
                            new_x1 = orig_r.x1 + dx_placed
                            if 0 <= new_x0 and new_x1 <= PAGE_W:
                                _blog.debug("PH5 x-anchor %s block=%s: x0 %.1f→%.1f (dx=%.1f)",
                                            cap_type, list(map(lambda v: round(v,1), block["bbox"])),
                                            orig_r.x0, new_x0, dx_placed)
                                orig_r = fitz.Rect(new_x0, orig_r.y0, new_x1, orig_r.y1)

            shifted = fitz.Rect(orig_r.x0, orig_r.y0 + y_delta, orig_r.x1, orig_r.y1 + y_delta)
            render_page.insert_image(shifted, pixmap=pix)

            _last_f_block = block
            _last_f_orig_y0 = orig_r.y0
            _last_f_orig_x0 = _cap_orig_x0
            _last_f_orig_x1 = _cap_orig_x1
            _last_f_placed_y0 = orig_r.y0 + y_delta
            _last_f_placed_x0 = orig_r.x0
            _last_f_page_idx = rp_idx

    doc.save(output_path, garbage=4, deflate=True)
    doc.close()
    return output_path
