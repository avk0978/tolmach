import fitz  # PyMuPDF
import pytesseract
from PIL import Image
import io
import re

_LIGATURES = {
    'ﬁ': 'fi', 'ﬀ': 'ff', 'ﬃ': 'ffi', 'ﬄ': 'ffl',
    'ﬂ': 'fl', 'ﬅ': 'st', 'ﬆ': 'st',
}

_MATH_FONTS = (
    # Standard LaTeX math fonts
    "cmmi", "cmsy", "cmex", "cmbsy", "cmmib",
    "msam", "msbm", "eufm", "eufb", "rsfs",
    "symbol", "mtmi", "mtsy", "euler",
    # Suffix patterns for obfuscated/renamed fonts (e.g. HFBRSY10 = CMSY, HFBRBS10 = MSBM)
    # "SY" = symbol/operator fonts, "BS" = blackboard-bold (𝔽, ℝ, etc.)
    "sy", "bs",
)

_CODE_FONTS = (
    "courier", "consolas", "monaco", "inconsolata",
    "mono", "code", "typewriter", "lucidatypewriter",
)

# Unicode ranges that indicate mathematical content
_MATH_UNICODE_RANGES = (
    (0x2200, 0x22FF),   # Mathematical Operators: ∈ ∏ ∑ ≤ ≠ ≈ ∓ −
    (0x2100, 0x214F),   # Letterlike Symbols: ℓ ℝ ℤ ℕ ℂ ℱ
    (0x1D400, 0x1D7FF), # Math Alphanumeric: 𝔽 𝒪 𝐚 𝛼 𝟎
    (0x0391, 0x03C9),   # Greek: Α–Ω α–ω
    (0x2070, 0x209F),   # Superscripts/Subscripts: ⁰¹²³ ₀₁₂₃
    (0x27C0, 0x27EF),   # Misc Math Symbols-A: ⟦⟧
    (0x2980, 0x29FF),   # Misc Math Symbols-B
    (0x2A00, 0x2AFF),   # Supplemental Math Operators
    (0x2308, 0x230B),   # Ceiling/Floor: ⌈⌉⌊⌋
    (0x2C60, 0x2C7F),   # Latin Extended-C: ⱼ ᵢ (subscript letters)
)


def _has_math_unicode(text: str) -> bool:
    """Return True if text contains any Unicode mathematical symbol."""
    for ch in text:
        cp = ord(ch)
        for start, end in _MATH_UNICODE_RANGES:
            if start <= cp <= end:
                return True
    return False


def normalize_ligatures(text: str) -> str:
    for lig, rep in _LIGATURES.items():
        text = text.replace(lig, rep)
    return text


def _font_line_type(font_name: str) -> str:
    """Return 'formula', 'code', or 'prose' based on font name."""
    fn = font_name.lower()
    if any(m in fn for m in _MATH_FONTS):
        return "formula"
    if any(c in fn for c in _CODE_FONTS):
        return "code"
    return "prose"


def _is_formula_line_text(line: dict) -> bool:
    """Return True if a line has no translatable prose content."""
    lt = line.get("line_type", "prose")
    if lt in ("formula", "code"):
        return True
    if lt == "mixed":
        return False
    # Fallback heuristics for prose lines or old data without segment info
    text = line["text"].strip()
    if not text:
        return True
    if line.get("size", 10) < 9.0:
        return True
    if len(text) < 20 and not re.search(r'[a-zA-Zа-яА-ЯіїєёЁ]{3,}', text):
        return True
    return False


def is_formula_block(lines: list[dict]) -> bool:
    """Return True if block has nothing to translate.

    A block is formula if:
    - all lines are font-classified as formula/code, OR
    - all lines have tiny font (footnotes, page numbers), OR
    - total text has no real prose word (sequence of 3+ alphabetic characters) —
      this catches math-only blocks like 'x −xj', 'k=0,k6=j', 'N−1' that contain
      parentheses/digits in prose-classified fonts (HFBR10/HFBR8) but are not prose.
    """
    if not lines:
        return True
    if all(_is_formula_line_text(l) for l in lines):
        return True
    if all(l.get("size", 10) < 9.0 for l in lines):
        return True
    total_text = " ".join(l["text"] for l in lines).strip()
    if not total_text:
        return True
    if not re.search(r'[a-zA-Zа-яА-ЯіїєёЁ]{3,}', total_text):
        return True
    return False


def _classify_lines(lines: list[dict]) -> tuple[bool, str | None]:
    """Return (will_translate, skip_reason) for a text block's lines."""
    if not lines:
        return False, "порожній блок"

    prose_lines = [l for l in lines if l.get("line_type", "prose") in ("prose", "mixed")]

    if not prose_lines:
        types = {l.get("line_type", "prose") for l in lines}
        if "formula" in types:
            return False, "формула (математичний шрифт)"
        return False, "код (моноширинний шрифт)"

    if lines[0].get("size", 10) < 9.0:
        return False, f"дрібний шрифт ({lines[0]['size']:.1f}pt)"

    total_text = " ".join(l["text"] for l in lines).strip()
    if not total_text:
        return False, "порожній блок"

    return True, None


def classify_block(block: dict) -> tuple[bool, str | None]:
    """Return (will_translate, skip_reason) for any block (text or image)."""
    if block["type"] == "image":
        return False, "зображення"
    return _classify_lines(block.get("lines", []))


def is_scanned(pdf_path: str, threshold: float = 0.1) -> bool:
    """Return True if PDF is mostly scanned (little extractable text)."""
    doc = fitz.open(pdf_path)
    total_chars = sum(len(page.get_text()) for page in doc)
    page_count = doc.page_count
    doc.close()
    return (total_chars / max(page_count, 1)) < threshold * 100


def extract_text(pdf_path: str) -> list[dict]:
    """Extract text from native (non-scanned) PDF. Returns [{page, text}, ...]"""
    doc = fitz.open(pdf_path)
    pages = []
    for i, page in enumerate(doc):
        text = page.get_text()
        if text.strip():
            pages.append({"page": i + 1, "text": text})
    doc.close()
    return pages


def extract_text_ocr(pdf_path: str, lang: str = "eng+rus") -> list[dict]:
    """Extract text from scanned PDF via Tesseract OCR."""
    doc = fitz.open(pdf_path)
    pages = []
    for i, page in enumerate(doc):
        mat = fitz.Matrix(300 / 72, 300 / 72)
        pix = page.get_pixmap(matrix=mat)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        text = pytesseract.image_to_string(img, lang=lang)
        if text.strip():
            pages.append({"page": i + 1, "text": text})
    doc.close()
    return pages


def extract_auto(pdf_path: str) -> tuple[list[dict], bool]:
    """Auto-detect PDF type and extract text. Returns (pages, is_scanned)."""
    scanned = is_scanned(pdf_path)
    if scanned:
        from core.claude import extract_text_vision
        pages = extract_text_vision(pdf_path)
    else:
        pages = extract_text(pdf_path)
    return pages, scanned


def count_chars(pages: list[dict]) -> int:
    return sum(len(p["text"]) for p in pages)


def extract_blocks(pdf_path: str) -> list[dict]:
    """Extract text and image blocks with coordinates for in-place PDF translation.

    Returns list of blocks:
      Text block:  {page, bbox, type:"text", lines:[{text, bbox, size, color, bold, italic,
                    line_type, segments:[{type, text, bbox}]}]}
      Image block: {page, bbox, type:"image", image_bytes: bytes}

    line_type is "prose", "formula", "code", or "mixed" (spans with different types in one line).
    segments holds per-span groups merged by type for precise per-span redaction.
    """
    doc = fitz.open(pdf_path)
    result = []

    for page_num, page in enumerate(doc):
        page_dict = page.get_text("dict")

        for block in page_dict["blocks"]:
            if block["type"] == 0:  # text block
                lines = []
                for line in block["lines"]:
                    line_text = "".join(s["text"] for s in line["spans"])
                    if not line_text.strip():
                        continue

                    # Build segments by merging consecutive same-type spans
                    raw_segs = []
                    for s in line["spans"]:
                        if not s["text"]:
                            continue
                        stype = _font_line_type(s.get("font", ""))
                        # Small-size spans are subscripts/superscripts → preserve as formula
                        if stype == "prose" and s.get("size", 10) < 9.0:
                            stype = "formula"
                        # Single non-alphanumeric chars (backticks, primes, symbols) in a
                        # prose-classified font are math glyphs whose font wasn't detected.
                        # Leave them untouched so the original glyph renders correctly.
                        if stype == "prose" and s.get("size", 10) >= 9.0:
                            ch = s["text"].strip()
                            if len(ch) == 1 and not (ch.isalpha() or ch.isdigit()):
                                stype = "formula"
                        raw_segs.append({
                            "type": stype,
                            "text": s["text"],
                            "bbox": list(s["bbox"]),
                        })

                    segments: list[dict] = []
                    for seg in raw_segs:
                        if segments and segments[-1]["type"] == seg["type"]:
                            segments[-1]["text"] += seg["text"]
                            segments[-1]["bbox"][2] = max(
                                segments[-1]["bbox"][2], seg["bbox"][2]
                            )
                            segments[-1]["bbox"][3] = max(
                                segments[-1]["bbox"][3], seg["bbox"][3]
                            )
                        else:
                            segments.append(dict(seg))

                    seg_types = {s["type"] for s in segments}
                    if seg_types <= {"formula", "code"}:
                        line_type = "formula" if "formula" in seg_types else "code"
                    elif seg_types == {"prose"}:
                        line_type = "prose"
                    else:
                        line_type = "mixed"

                    # Mixed line with no real prose word → formula notation (e.g. subscript indices)
                    if line_type == "mixed" and not re.search(
                        r'[a-zA-Zа-яА-ЯіїєёЁ]{3,}', line_text
                    ):
                        line_type = "formula"

                    dominant = next(
                        (s for s in line["spans"] if s["text"].strip()),
                        line["spans"][0]
                    )
                    font_name = dominant.get("font", "")
                    flags = dominant.get("flags", 0)
                    is_bold = bool(flags & 16) or "bold" in font_name.lower()
                    is_italic = (
                        bool(flags & 2)
                        or "italic" in font_name.lower()
                        or "oblique" in font_name.lower()
                    )
                    lines.append({
                        "text": normalize_ligatures(line_text),
                        "bbox": list(line["bbox"]),
                        "size": dominant["size"],
                        "color": dominant["color"],
                        "bold": is_bold,
                        "italic": is_italic,
                        "line_type": line_type,
                        "segments": segments,
                    })
                if lines:
                    result.append({
                        "page": page_num + 1,
                        "bbox": block["bbox"],
                        "type": "text",
                        "lines": lines,
                    })

            elif block["type"] == 1:  # image block
                try:
                    clip = fitz.Rect(block["bbox"])
                    mat = fitz.Matrix(2.0, 2.0)
                    pix = page.get_pixmap(matrix=mat, clip=clip)
                    image_bytes = pix.tobytes("png")
                    result.append({
                        "page": page_num + 1,
                        "bbox": block["bbox"],
                        "type": "image",
                        "image_bytes": image_bytes,
                    })
                except Exception:
                    pass

    doc.close()
    return result
