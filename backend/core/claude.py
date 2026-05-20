import anthropic
import base64
import json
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


_BLOCK_BATCH_SIZE = 30  # max blocks per API call to avoid token overflow


def _parse_json_response(text: str) -> list | None:
    text = text.strip()
    if text.startswith("```"):
        parts = text.split("```")
        # parts[1] is the content between first pair of backticks
        body = parts[1]
        if body.startswith("json"):
            body = body[4:]
        text = body.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def translate_blocks(
    blocks: list[dict],
    source_lang: str,
    target_lang: str,
    quality: str = "haiku",
) -> list[dict]:
    """Translate text blocks for in-place PDF replacement.

    Returns a copy of blocks with lines[].text replaced by translated text.
    Image blocks are returned unchanged.
    """
    from core.extractor import normalize_ligatures, is_formula_block

    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    model = "claude-haiku-4-5-20251001" if quality == "haiku" else "claude-sonnet-4-6"

    target_name = SUPPORTED_LANGS.get(target_lang.upper(), target_lang)
    source_clause = (
        f"from {SUPPORTED_LANGS.get(source_lang.upper(), source_lang)} "
        if source_lang.upper() != "AUTO"
        else ""
    )

    prompt_rules = (
        f"Translate these text blocks {source_clause}to {target_name}.\n\n"
        "RULES:\n"
        "- Keep ALL mathematical formulas, equations, and expressions EXACTLY as written\n"
        "- Keep ALL Greek letters (α β γ δ ε θ λ μ π φ χ ψ ω Σ Π etc.) EXACTLY as written\n"
        "- Keep ALL mathematical symbols (∑ ∏ ∫ ∂ ∇ ≥ ≤ ≠ ∈ ∉ ⊂ ⊃ → ∞ etc.) EXACTLY as written\n"
        "- Keep ALL abbreviations (EOF, API, URL, etc.) EXACTLY as written\n"
        "- Translate ONLY natural language prose, headings, captions, descriptions\n"
        "- Preserve the exact number of items in each 'lines' array\n"
        "- Return ONLY valid JSON — no markdown fences, no explanations\n\n"
    )

    # Collect translatable block indices (skip images and formula fragments)
    text_indices = [
        i for i, b in enumerate(blocks)
        if b["type"] == "text" and not is_formula_block(b["lines"])
    ]

    result = [b.copy() for b in blocks]
    # Deep-copy lines so we don't mutate the originals
    for i in text_indices:
        result[i] = {**blocks[i], "lines": [dict(l) for l in blocks[i]["lines"]]}

    # Process in batches
    for batch_start in range(0, len(text_indices), _BLOCK_BATCH_SIZE):
        batch_idx = text_indices[batch_start: batch_start + _BLOCK_BATCH_SIZE]

        input_data = []
        for idx in batch_idx:
            block = blocks[idx]
            norm_lines = [normalize_ligatures(line["text"]) for line in block["lines"]]
            input_data.append({"id": idx, "lines": norm_lines})

        prompt = (
            prompt_rules
            + f"INPUT:\n{json.dumps(input_data, ensure_ascii=False)}\n\n"
            + "OUTPUT:"
        )

        message = client.messages.create(
            model=model,
            max_tokens=8192,
            messages=[{"role": "user", "content": prompt}],
        )

        output_data = _parse_json_response(message.content[0].text)
        if output_data is None:
            continue  # keep originals for this batch

        output_map = {item["id"]: item["lines"] for item in output_data}
        for idx in batch_idx:
            if idx not in output_map:
                continue
            translated_lines = output_map[idx]
            original_lines = result[idx]["lines"]
            for j, line in enumerate(original_lines):
                if j < len(translated_lines):
                    line["text"] = translated_lines[j]

    return result


def calculate_price_cents(char_count: int) -> int:
    from django.conf import settings
    if char_count <= settings.PREVIEW_CHARS:
        return 0
    price = (char_count / 1_000_000) * settings.PRICE_PER_MILLION_CHARS
    return max(int(price), settings.MIN_CHARGE_CENTS)
