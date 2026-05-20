import anthropic
import base64
import fitz
from django.conf import settings

SUPPORTED_LANGS = {
    "RU": "Russian", "UA": "Ukrainian", "EN": "English",
    "IT": "Italian", "DE": "German", "FR": "French",
    "TR": "Turkish", "ES": "Spanish",
}

SYSTEM_PROMPT = (
    "You are a professional translator. Translate the provided text accurately, "
    "preserving the original style, tone, and formatting. "
    "Return ONLY the translated text — no explanations, no comments."
)


def translate_text(text: str, source_lang: str, target_lang: str, quality: str = "haiku") -> str:
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

    target_name = SUPPORTED_LANGS.get(target_lang.upper(), target_lang)
    source_clause = (
        f"from {SUPPORTED_LANGS.get(source_lang.upper(), source_lang)} "
        if source_lang.upper() != "AUTO"
        else ""
    )

    model = (
        "claude-haiku-4-5-20251001"
        if quality == "haiku"
        else "claude-sonnet-4-6"
    )

    message = client.messages.create(
        model=model,
        max_tokens=8192,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"Translate {source_clause}to {target_name}:\n\n{text}",
            }
        ],
    )
    return message.content[0].text


def translate_chunks(text: str, source_lang: str, target_lang: str, quality: str = "haiku") -> str:
    """Split large text into 4000-char chunks and translate each."""
    chunk_size = 4000
    if len(text) <= chunk_size:
        return translate_text(text, source_lang, target_lang, quality)

    chunks = [text[i:i + chunk_size] for i in range(0, len(text), chunk_size)]
    translated = [translate_text(c, source_lang, target_lang, quality) for c in chunks]
    return "\n".join(translated)


def extract_text_vision(pdf_path: str) -> list[dict]:
    """Extract text from scanned/handwritten PDF using Claude Vision."""
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    doc = fitz.open(pdf_path)
    pages = []
    for i, page in enumerate(doc):
        mat = fitz.Matrix(2.0, 2.0)  # 144 DPI — good quality, reasonable size
        pix = page.get_pixmap(matrix=mat)
        img_data = base64.standard_b64encode(pix.tobytes("png")).decode("utf-8")

        message = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=4096,
            messages=[{
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": "image/png",
                            "data": img_data,
                        },
                    },
                    {
                        "type": "text",
                        "text": (
                            "Transcribe ALL text from this document image exactly as written, "
                            "including handwritten text. Preserve line breaks and structure. "
                            "Return ONLY the transcribed text, no comments."
                        ),
                    },
                ],
            }],
        )
        text = message.content[0].text
        if text.strip():
            pages.append({"page": i + 1, "text": text})
    doc.close()
    return pages


def calculate_price_cents(char_count: int) -> int:
    from django.conf import settings
    if char_count <= settings.PREVIEW_CHARS:
        return 0
    price = (char_count / 1_000_000) * settings.PRICE_PER_MILLION_CHARS
    return max(int(price), settings.MIN_CHARGE_CENTS)
