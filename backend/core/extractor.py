import fitz  # PyMuPDF
import pytesseract
from PIL import Image
import io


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
