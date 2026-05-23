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
    "cmmi", "cmsy", "cmex", "cmbsy", "cmmib",
    "msam", "msbm", "eufm", "eufb", "rsfs",
    "symbol", "mtmi", "mtsy", "euler",
)

_CODE_FONTS = (
    "courier", "consolas", "monaco", "inconsolata",
    "mono", "code", "typewriter", "lucidatypewriter",
)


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


def is_formula_block(lines: list[dict]) -> bool:
    """Return True if block has nothing to translate (all formula/code by font or heuristics)."""
    if not lines:
        return True
    # Font-based: all lines are math/code fonts
    if all(l.get("line_type", "prose") in ("formula", "code") for l in lines):
        return True
    # Text heuristics: catches PDFs where math uses regular fonts
    total_text = " ".join(l["text"] for l in lines)
    stripped = total_text.strip()
    if not stripped:
        return True
    if len(stripped) < 20:
        return True
    if lines[0].get("size", 10) < 9.0:
        return True
    if not re.search(r'[a-zA-Zа-яА-ЯіїєёЁ]{3,}', stripped):
        return True
    return False


def _classify_lines(lines: list[dict]) -> tuple[bool, str | None]:
    """Return (will_translate, skip_reason) for a text block's lines."""
    if not lines:
        return False, "порожній блок"

    # Font-based (preferred when line_type is set by extract_blocks)
    if "line_type" in lines[0]:
        types = {l["line_type"] for l in lines}
        if types <= {"formula"}:
            return False, "формула (математичний шрифт)"
        if types <= {"code"}:
            return False, "код (моноширинний шрифт)"
        if types <= {"formula", "code"}:
            return False, "формула/код"
        return True, None  # has at least one prose line

    # Text heuristics fallback
    total_text = " ".join(line["text"] for line in lines)
    stripped = total_text.strip()
    if not stripped:
        return False, "порожній блок"
    if len(stripped) < 20:
        return False, f"короткий ({len(stripped)} симв.)"
    if lines and lines[0]["size"] < 9.0:
        return False, f"дрібний шрифт ({lines[0]['size']:.1f}pt)"
    if not re.search(r'[a-zA-Zа-яА-ЯіїєёЁ]{3,}', stripped):
        return False, "лише формула (немає слова ≥3 літер)"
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
      Text block:  {page, bbox, type:"text", lines:[{text, size, color, bold, italic, line_type}]}
      Image block: {page, bbox, type:"image", image_bytes: bytes}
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
                        "text": line_text,
                        "size": dominant["size"],
                        "color": dominant["color"],
                        "bold": is_bold,
                        "italic": is_italic,
                        "line_type": _font_line_type(font_name),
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
