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
        mat = fitz.Matrix(2.0, 2.0)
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

_MATH_RULES_BASE = (
    "STRICT RULES:\n"
    "1. Translate ALL natural language prose and headings.\n"
    "2. Keep ALL mathematical content character-for-character exactly as in the input:\n"
    "   • Greek: α β γ δ ε ζ η θ ι κ λ μ ν ξ π ρ σ τ υ φ χ ψ ω\n"
    "     Α Β Γ Δ Ε Ζ Η Θ Ι Κ Λ Μ Ν Ξ Π Ρ Σ Τ Υ Φ Χ Ψ Ω\n"
    "   • Operators: ∑ ∏ ∫ ∂ ∇ ∞ ≤ ≥ ≠ ≈ ∈ ∉ ⊂ ⊃ → ← ↔ ± × ÷ · √ ∧ ∨ ⊕ ‖\n"
    "   • Sub/superscripts: ₀₁₂₃₄₅₆₇₈₉ ⁰¹²³⁴⁵⁶⁷⁸⁹\n"
    "   • Variable names and abbreviations (x, N, k, EOF, O(N log N), etc.).\n"
    "3. NEVER add LaTeX markup characters. Do NOT insert _ ^ { } that were absent from the input.\n"
    "   WRONG: converting '∏N−1 j=0' to '∏_{j=0}^{N−1}' — this is FORBIDDEN.\n"
    "   RIGHT: keep '∏N−1 j=0' exactly as '∏N−1 j=0'.\n"
    "4. '[F]' markers are formula placeholders. Keep every '[F]' exactly as '[F]' "
    "in its original position — do not translate, remove, or move them.\n"
)


def _parse_json_response(text: str) -> list | None:
    text = text.strip()
    if "```" in text:
        import re as _re
        m = _re.search(r'```(?:json)?\s*([\s\S]*?)```', text)
        if m:
            text = m.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    import re as _re
    m = _re.search(r'(\[[\s\S]*\])', text)
    if m:
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            pass
    return None


def _is_formula_line(line: dict) -> bool:
    """Return True if line has no translatable prose content."""
    lt = line.get("line_type", "prose")
    if lt in ("formula", "code"):
        return True
    if lt == "mixed":
        return False
    # Fallback heuristics for lines without segment data
    import re as _re
    text = line["text"].strip()
    if not text:
        return True
    if line.get("size", 10) < 9.0:
        return True
    if len(text) < 20 and not _re.search(r'[a-zA-Zа-яА-ЯіїєёЁ]{3,}', text):
        return True
    return False


def _build_line_placeholder(line: dict) -> str:
    """Build translation input for a line: prose text with [F] for formula/code segments."""
    from core.extractor import normalize_ligatures
    segments = line.get("segments")
    if not segments:
        return normalize_ligatures(line["text"])
    parts = []
    for seg in segments:
        if seg["type"] == "prose":
            parts.append(normalize_ligatures(seg["text"]))
        else:
            parts.append("[F]")
    return "".join(parts)


def _prose_pairs(block: dict) -> list[tuple[int, str]]:
    """Return (line_index, placeholder_text) for lines with prose content.

    Mixed lines yield placeholder text like "prose text [F] more prose" where
    [F] marks formula/code segments that will be preserved in-place by the builder.
    """
    result = []
    for i, l in enumerate(block["lines"]):
        if _is_formula_line(l):
            continue
        text = _build_line_placeholder(l)
        stripped = text.strip()
        if stripped and stripped != "[F]":
            result.append((i, text))
    return result


def _translate_block_fallback(
    client,
    model: str,
    source_clause: str,
    target_name: str,
    block: dict,
) -> list[str]:
    """Translate prose lines of a single block; return full line text list."""
    pairs = _prose_pairs(block)
    result = [l["text"] for l in block["lines"]]

    if not pairs:
        return result

    combined = "\n".join(text for _, text in pairs)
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
        translated = msg.content[0].text.strip().split("\n")
        for j, (line_idx, _) in enumerate(pairs):
            if j < len(translated):
                result[line_idx] = translated[j]
    except Exception:
        pass
    return result


def translate_blocks(
    blocks: list[dict],
    source_lang: str,
    target_lang: str,
    quality: str = "haiku",
    skip_block_indices: list[int] | None = None,
) -> list[dict]:
    """Translate text blocks for in-place PDF replacement.

    Only prose lines (line_type == 'prose') are sent to Claude.
    Formula and code lines are preserved verbatim.
    Blocks with no prose lines are returned unchanged.
    Blocks listed in skip_block_indices (1-indexed) are returned unchanged.
    """
    from core.extractor import is_formula_block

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

    skip_set = {i - 1 for i in (skip_block_indices or [])}

    # Collect blocks that have at least one prose line
    text_indices = [
        i for i, b in enumerate(blocks)
        if b["type"] == "text" and not is_formula_block(b["lines"]) and i not in skip_set
    ]

    # For each such block, precompute prose line pairs
    prose_map: dict[int, list[tuple[int, str]]] = {
        idx: _prose_pairs(blocks[idx])
        for idx in text_indices
    }
    # Drop blocks where prose filtering left nothing (all formula/code)
    text_indices = [idx for idx in text_indices if prose_map[idx]]

    result = [b.copy() for b in blocks]
    for i in text_indices:
        result[i] = {**blocks[i], "lines": [dict(l) for l in blocks[i]["lines"]]}

    for batch_start in range(0, len(text_indices), _BLOCK_BATCH_SIZE):
        batch_idx = text_indices[batch_start: batch_start + _BLOCK_BATCH_SIZE]

        input_data = [
            {
                "id": idx,
                "lines": [text for _, text in prose_map[idx]],
            }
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
            for idx in batch_idx:
                translated_lines = _translate_block_fallback(
                    client, model, source_clause, target_name, blocks[idx]
                )
                for j, line in enumerate(result[idx]["lines"]):
                    if j < len(translated_lines):
                        line["text"] = translated_lines[j]
            continue

        output_map = {item["id"]: item["lines"] for item in output_data}

        fallback_needed = []
        for idx in batch_idx:
            pairs = prose_map[idx]
            orig_prose_texts = [text for _, text in pairs]

            if idx not in output_map:
                fallback_needed.append(idx)
                continue

            returned = output_map[idx]
            unchanged = sum(
                1 for j, rl in enumerate(returned[:len(orig_prose_texts)])
                if rl.strip() == orig_prose_texts[j].strip()
            )
            if unchanged > len(orig_prose_texts) / 2:
                fallback_needed.append(idx)
            else:
                for j, (line_idx, _) in enumerate(pairs):
                    if j < len(returned):
                        result[idx]["lines"][line_idx]["text"] = returned[j]

        for idx in fallback_needed:
            translated_lines = _translate_block_fallback(
                client, model, source_clause, target_name, blocks[idx]
            )
            for j, line in enumerate(result[idx]["lines"]):
                if j < len(translated_lines):
                    line["text"] = translated_lines[j]

    return result


def vision_refine_blocks(
    blocks: list[dict],
    pdf_path: str,
    quality: str = "haiku",
) -> list[dict]:
    """Variant 4: use Claude Vision to reclassify ambiguous blocks page by page.

    Sends each page as an image together with the extracted block texts.
    Returns refined blocks where Vision-identified formula blocks have all
    lines marked as line_type='formula'.
    """
    import fitz as _fitz

    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    model = "claude-haiku-4-5-20251001" if quality == "haiku" else "claude-sonnet-4-6"

    # Group text blocks by page (index in original list, block dict)
    page_blocks: dict[int, list[tuple[int, dict]]] = {}
    for i, block in enumerate(blocks):
        if block["type"] == "text":
            page_blocks.setdefault(block["page"], []).append((i, block))

    doc = _fitz.open(pdf_path)
    result = [b.copy() for b in blocks]

    for page_num, indexed_blocks in page_blocks.items():
        page = doc[page_num - 1]
        mat = _fitz.Matrix(1.5, 1.5)
        pix = page.get_pixmap(matrix=mat)
        img_b64 = base64.standard_b64encode(pix.tobytes("png")).decode()

        block_list = [
            {"id": idx, "text": " ".join(l["text"] for l in block["lines"])}
            for idx, block in indexed_blocks
        ]

        prompt = (
            "You are analyzing a page from a mathematical academic PDF.\n"
            "Below is a JSON list of text blocks extracted from this page.\n\n"
            "Task: identify which blocks are PURELY mathematical formulas "
            "(no natural language sentence or heading that needs translation).\n\n"
            "Classify as formula: equations, variable definitions, set notation, "
            "Big-O expressions, isolated math symbols or variables, display math.\n"
            "Classify as prose: sentences, paragraphs, section headings, figure captions "
            "that contain real words.\n\n"
            "Return ONLY a JSON array of block ids that are purely formulas. "
            "Example: [2, 7, 15]\n\n"
            f"BLOCKS:\n{json.dumps(block_list, ensure_ascii=False)}"
        )

        try:
            msg = client.messages.create(
                model=model,
                max_tokens=512,
                messages=[{
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": img_b64,
                            },
                        },
                        {"type": "text", "text": prompt},
                    ],
                }],
            )
            formula_ids = _parse_json_response(msg.content[0].text)
        except Exception:
            continue

        if not isinstance(formula_ids, list):
            continue

        formula_id_set = set(formula_ids)
        for idx, block in indexed_blocks:
            if idx in formula_id_set:
                result[idx] = {
                    **blocks[idx],
                    "lines": [
                        {**l, "line_type": "formula"}
                        for l in blocks[idx]["lines"]
                    ],
                }

    doc.close()
    return result


def calculate_price_cents(char_count: int) -> int:
    from django.conf import settings
    if char_count <= settings.PREVIEW_CHARS:
        return 0
    price = (char_count / 1_000_000) * settings.PRICE_PER_MILLION_CHARS
    return max(int(price), settings.MIN_CHARGE_CENTS)
