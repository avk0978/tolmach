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
        # Cap longest side to 1600px to stay within Claude API 5MB image limit
        rect = page.rect
        long_side = max(rect.width, rect.height)
        scale = min(2.0, 1600.0 / long_side) if long_side > 0 else 2.0
        mat = fitz.Matrix(scale, scale)
        pix = page.get_pixmap(matrix=mat)
        # JPEG is 5-10x smaller than PNG — avoids 413 for large phone photos
        img_data = base64.standard_b64encode(pix.tobytes("jpeg")).decode("utf-8")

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
                            "media_type": "image/jpeg",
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


_BLOCK_BATCH_SIZE = 8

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
    "4. Formula segments are wrapped in [f]...[/f] tags. "
    "Keep the content inside [f]...[/f] character-for-character unchanged. "
    "Keep the [f] and [/f] tags in their original position — do not remove or move them.\n"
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


def _formula_tags_to_marker(text: str) -> str:
    """Replace [f]...[/f] with [F] for builder compatibility."""
    import re as _re
    return _re.sub(r'\[f\].*?\[/f\]', '[F]', text, flags=_re.DOTALL)


def _build_line_placeholder(line: dict) -> str:
    """Build translation input for a line: prose text with [f]content[/f] for formula/code segments."""
    from core.extractor import normalize_ligatures
    segments = line.get("segments")
    if not segments:
        return normalize_ligatures(line["text"])
    parts = []
    for seg in segments:
        if seg["type"] == "prose":
            parts.append(normalize_ligatures(seg.get("text", "")))
        else:
            parts.append(f"[f]{seg.get('text', '')}[/f]")
    return "".join(parts)


def _prose_pairs(block: dict) -> list[tuple[int, str]]:
    """Return (line_index, placeholder_text) for lines with prose content.

    Mixed lines yield placeholder text like "prose [f]formula[/f] more prose" where
    [f]...[/f] wraps formula/code segments so Claude sees the content but doesn't translate it.
    """
    import re as _re
    result = []
    for i, l in enumerate(block["lines"]):
        if _is_formula_line(l):
            continue
        text = _build_line_placeholder(l)
        prose_only = _re.sub(r'\[f\].*?\[/f\]', '', text, flags=_re.DOTALL).strip()
        if prose_only:
            result.append((i, text))
    return result


def _build_tagged_line(line: dict) -> tuple[str, dict | None]:
    """Build Claude input text for a prose line, adding style tags when needed.

    Returns (text_for_claude, style_map).
    style_map is None when all prose segments share the same style (plain text).
    style_map is {int → {bold, italic, color, size}} when multiple styles exist.
    """
    from core.extractor import normalize_ligatures

    segments = line.get("segments") or []
    prose_segs = [s for s in segments if s["type"] == "prose" and s.get("text", "").strip()]

    if not prose_segs:
        return _build_line_placeholder(line).strip(), None

    # Collect unique style signatures among prose segments
    style_keys = [
        (s.get("bold", False), s.get("italic", False), s.get("color", 0))
        for s in prose_segs
    ]
    if len(set(style_keys)) <= 1:
        # All same style → plain text, formula segments shown as [f]content[/f]
        parts = []
        for seg in segments:
            if seg["type"] == "prose":
                parts.append(normalize_ligatures(seg.get("text", "")))
            else:
                parts.append(f"[f]{seg.get('text', '')}[/f]")
        return "".join(parts).strip(), None

    # Multiple styles → build tagged text, formula segments shown as [f]content[/f]
    style_to_idx: dict[tuple, int] = {}
    style_map: dict[int, dict] = {}
    parts = []
    for seg in segments:
        if seg["type"] != "prose":
            parts.append(f"[f]{seg.get('text', '')}[/f]")
            continue
        sk = (seg.get("bold", False), seg.get("italic", False), seg.get("color", 0))
        if sk not in style_to_idx:
            si = len(style_to_idx)
            style_to_idx[sk] = si
            style_map[si] = {
                "bold":   seg.get("bold", False),
                "italic": seg.get("italic", False),
                "color":  seg.get("color", 0),
                "size":   seg.get("size", line.get("size", 11.0)),
            }
        si = style_to_idx[sk]
        parts.append(f"[s{si}]{seg['text']}[/s{si}]")

    return "".join(parts).strip(), style_map


def _parse_tagged_runs(
    tagged_text: str,
    style_map: dict,
    fallback_style: dict,
) -> list[dict]:
    """Parse [s0]text[/s0] response into [{text, bold, italic, color, size}] runs.

    Falls back to a single run with fallback_style if no tags are found.
    """
    import re as _re

    def _strip_formula(t: str) -> str:
        """Remove [f]...[/f] formula segments from prose run text."""
        return _re.sub(r'\[f\].*?\[/f\]', '', t, flags=_re.DOTALL)

    runs = []
    for m in _re.finditer(r'\[s(\d+)\](.*?)\[/s\d+\]', tagged_text, _re.DOTALL):
        si = int(m.group(1))
        # Strip any formula tags that Claude placed inside this styled span
        text = _strip_formula(m.group(2))
        if not text.strip():
            continue
        style = style_map.get(si, fallback_style)
        runs.append({
            "text":   text,
            "bold":   style.get("bold", False),
            "italic": style.get("italic", False),
            "color":  style.get("color", 0),
            "size":   style.get("size", fallback_style.get("size", 11.0)),
        })

    if not runs:
        # Claude dropped all tags — treat full text as single run
        clean = _strip_formula(_re.sub(r'\[/?s\d+\]', '', tagged_text)).strip()
        if clean:
            runs.append({**fallback_style, "text": clean})

    return runs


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
                result[line_idx] = _formula_tags_to_marker(translated[j])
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
        + "5. Some lines have style tags like [s0]...[/s0], [s1]...[/s1]. "
        "Preserve these tags around the translated words — they mark formatting "
        "(bold, color). Do not add or remove tags; they may shift position naturally.\n"
        + "6. Keep the exact same number of elements in each block's 'lines' array.\n"
        + "7. Return ONLY a valid JSON array — no markdown, no explanation text.\n\n"
    )

    skip_set = {i - 1 for i in (skip_block_indices or [])}

    # Collect blocks that have at least one prose line
    text_indices = [
        i for i, b in enumerate(blocks)
        if b["type"] == "text" and not is_formula_block(b["lines"]) and i not in skip_set
    ]

    # For each block precompute (line_idx, text_for_claude, style_map | None)
    # style_map is set only when the line has multiple distinct prose styles.
    prose_map: dict[int, list[tuple[int, str, dict | None]]] = {}
    import re as _re
    for idx in text_indices:
        block = blocks[idx]
        triples: list[tuple[int, str, dict | None]] = []
        for i, line in enumerate(block["lines"]):
            if _is_formula_line(line):
                continue
            tagged, style_map = _build_tagged_line(line)
            # Only include if there's actual prose (not only formula tags)
            prose_only = _re.sub(r'\[f\].*?\[/f\]', '', tagged, flags=_re.DOTALL).strip()
            # Also strip [sN] tags from prose_only for the non-empty check
            prose_only = _re.sub(r'\[/?s\d+\]', '', prose_only).strip()
            if prose_only:
                triples.append((i, tagged, style_map))
        prose_map[idx] = triples
    # Drop blocks where prose filtering left nothing (all formula/code)
    text_indices = [idx for idx in text_indices if prose_map[idx]]

    result = [b.copy() for b in blocks]
    # Mark only non-formula text blocks; formula blocks keep default (_translated unset → True)
    # so they always go through the normal capture→erase→restore cycle in build_pdf_inplace.
    for i, r in enumerate(result):
        if r["type"] == "text" and not is_formula_block(r["lines"]):
            r["_translated"] = False

    for i in text_indices:
        result[i] = {**blocks[i], "lines": [dict(l) for l in blocks[i]["lines"]], "_translated": True}

    for batch_start in range(0, len(text_indices), _BLOCK_BATCH_SIZE):
        batch_idx = text_indices[batch_start: batch_start + _BLOCK_BATCH_SIZE]

        input_data = [
            {
                "id": idx,
                "lines": [text for _, text, _ in prose_map[idx]],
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

        def _strip_all_tags(t: str) -> str:
            """Strip [sN]/[f] tags; keep plain text for comparison / storage."""
            t = _re.sub(r'\[/?s\d+\]', '', t)
            t = _formula_tags_to_marker(t)  # [f]...[/f] → [F]
            return t

        fallback_needed = []
        for idx in batch_idx:
            triples = prose_map[idx]
            orig_prose_texts = [text for _, text, _ in triples]

            if idx not in output_map:
                fallback_needed.append(idx)
                continue

            returned = output_map[idx]
            # Compare plain-text versions (strip all tags before comparing)
            unchanged = sum(
                1 for j, rl in enumerate(returned[:len(orig_prose_texts)])
                if _strip_all_tags(rl).strip() == _strip_all_tags(orig_prose_texts[j]).strip()
            )
            if unchanged > len(orig_prose_texts) / 2:
                fallback_needed.append(idx)
            else:
                for j, (line_idx, orig_text, style_map) in enumerate(triples):
                    if j >= len(returned):
                        continue
                    translated = returned[j]
                    line = result[idx]["lines"][line_idx]
                    if style_map:
                        fallback_style = {
                            "bold":   line.get("bold", False),
                            "italic": line.get("italic", False),
                            "color":  line.get("color", 0),
                            "size":   line.get("size", 11.0),
                        }
                        styled_runs = _parse_tagged_runs(translated, style_map, fallback_style)
                        if styled_runs:
                            line["styled_runs"] = styled_runs
                        line["text"] = _strip_all_tags(translated)
                    else:
                        line["text"] = _strip_all_tags(translated)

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
