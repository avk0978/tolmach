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


_BLOCK_BATCH_SIZE = 20


def _parse_json_response(text: str) -> list | None:
    text = text.strip()
    # Strip markdown code fences
    if "```" in text:
        import re as _re
        m = _re.search(r'```(?:json)?\s*([\s\S]*?)```', text)
        if m:
            text = m.group(1).strip()
    # Direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # Find JSON array anywhere in the response
    import re as _re
    m = _re.search(r'(\[[\s\S]*\])', text)
    if m:
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            pass
    return None


# Base rules shared between batch and fallback translation
_MATH_RULES_BASE = (
    "STRICT RULES:\n"
    "1. Translate ALL natural language prose and headings.\n"
    "   If a line contains BOTH mathematical notation AND prose, translate the prose\n"
    "   portions and keep the mathematical portions exactly as-is.\n"
    "2. Keep ALL mathematical content character-for-character exactly as in the input:\n"
    "   • Greek: α β γ δ ε ζ η θ ι κ λ μ ν ξ π ρ σ τ υ φ χ ψ ω\n"
    "     Α Β Γ Δ Ε Ζ Η Θ Ι Κ Λ Μ Ν Ξ Π Ρ Σ Τ Υ Φ Χ Ψ Ω\n"
    "   • Operators: ∑ ∏ ∫ ∂ ∇ ∞ ≤ ≥ ≠ ≈ ∈ ∉ ⊂ ⊃ → ← ↔ ± × ÷ · √ ∧ ∨ ⊕ ‖\n"
    "   • Sub/superscripts: ₀₁₂₃₄₅₆₇₈₉ ⁰¹²³⁴⁵⁶⁷⁸⁹\n"
    "   • Variable names and abbreviations (x, N, k, EOF, O(N log N), etc.).\n"
    "3. NEVER add LaTeX markup characters. Do NOT insert _ ^ { } that were absent from the input.\n"
    "   WRONG: converting '∏N−1 j=0' to '∏_{j=0}^{N−1}' — this is FORBIDDEN.\n"
    "   RIGHT: keep '∏N−1 j=0' exactly as '∏N−1 j=0'.\n"
)


def _translate_block_fallback(
    client,
    model: str,
    source_clause: str,
    target_name: str,
    block: dict,
) -> list[str]:
    """Translate a single block's lines when batch JSON approach fails."""
    from core.extractor import normalize_ligatures
    lines = [normalize_ligatures(l["text"]) for l in block["lines"]]
    combined = "\n".join(lines)
    prompt = (
        f"Translate {source_clause}to {target_name}.\n"
        + _MATH_RULES_BASE
        + "\nReturn ONLY the translated text with the same number of lines.\n\n"
        + combined
    )
    try:
        msg = client.messages.create(
            model=model,
            max_tokens=2048,
            messages=[{"role": "user", "content": prompt}],
        )
        translated_lines = msg.content[0].text.strip().split("\n")
        # Pad / trim to match original line count
        orig_count = len(lines)
        if len(translated_lines) >= orig_count:
            return translated_lines[:orig_count]
        # Fewer lines than expected — spread remainder into last line
        return translated_lines + lines[len(translated_lines):]
    except Exception:
        return lines  # keep original on any error


def translate_blocks(
    blocks: list[dict],
    source_lang: str,
    target_lang: str,
    quality: str = "haiku",
) -> list[dict]:
    """Translate text blocks for in-place PDF replacement.

    Returns a copy of blocks with lines[].text replaced by translated text.
    Image blocks and formula fragments are returned unchanged.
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

    batch_prompt_prefix = (
        f"Translate these text blocks {source_clause}to {target_name}.\n\n"
        + _MATH_RULES_BASE
        + "4. Keep the exact same number of elements in each block's 'lines' array.\n"
        + "5. Return ONLY a valid JSON array — no markdown, no explanation text.\n\n"
    )

    # Collect translatable block indices (skip images and formula fragments)
    text_indices = [
        i for i, b in enumerate(blocks)
        if b["type"] == "text" and not is_formula_block(b["lines"])
    ]

    result = [b.copy() for b in blocks]
    for i in text_indices:
        result[i] = {**blocks[i], "lines": [dict(l) for l in blocks[i]["lines"]]}

    # Process in batches; fall back to per-block on parse failure
    for batch_start in range(0, len(text_indices), _BLOCK_BATCH_SIZE):
        batch_idx = text_indices[batch_start: batch_start + _BLOCK_BATCH_SIZE]

        input_data = [
            {"id": idx, "lines": [normalize_ligatures(l["text"]) for l in blocks[idx]["lines"]]}
            for idx in batch_idx
        ]

        prompt = (
            batch_prompt_prefix
            + f"INPUT:\n{json.dumps(input_data, ensure_ascii=False)}\n\nOUTPUT:"
        )

        message = client.messages.create(
            model=model,
            max_tokens=8192,
            messages=[{"role": "user", "content": prompt}],
        )

        output_data = _parse_json_response(message.content[0].text)

        if output_data is None:
            # Batch failed — fall back to block-by-block translation
            for idx in batch_idx:
                translated_lines = _translate_block_fallback(
                    client, model, source_clause, target_name, blocks[idx]
                )
                for j, line in enumerate(result[idx]["lines"]):
                    if j < len(translated_lines):
                        line["text"] = translated_lines[j]
            continue

        output_map = {item["id"]: item["lines"] for item in output_data}

        # Collect blocks needing individual retry (missing from response or mostly unchanged)
        fallback_needed = []
        for idx in batch_idx:
            orig_lines = [normalize_ligatures(l["text"]) for l in blocks[idx]["lines"]]

            if idx not in output_map:
                fallback_needed.append(idx)
                continue

            returned = output_map[idx]
            # Count lines Claude returned unchanged (identical to original input)
            unchanged = sum(
                1 for j, rl in enumerate(returned[: len(orig_lines)])
                if rl.strip() == orig_lines[j].strip()
            )
            if unchanged > len(orig_lines) / 2:
                # More than half of lines came back untranslated → retry individually
                fallback_needed.append(idx)
            else:
                for j, line in enumerate(result[idx]["lines"]):
                    if j < len(returned):
                        line["text"] = returned[j]

        for idx in fallback_needed:
            translated = _translate_block_fallback(
                client, model, source_clause, target_name, blocks[idx]
            )
            for j, line in enumerate(result[idx]["lines"]):
                if j < len(translated):
                    line["text"] = translated[j]

    return result


def calculate_price_cents(char_count: int) -> int:
    from django.conf import settings
    if char_count <= settings.PREVIEW_CHARS:
        return 0
    price = (char_count / 1_000_000) * settings.PRICE_PER_MILLION_CHARS
    return max(int(price), settings.MIN_CHARGE_CENTS)
