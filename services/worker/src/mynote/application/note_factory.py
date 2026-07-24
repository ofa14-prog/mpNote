"""Build a domain :class:`Note` from the LLM's JSON document.

Kept separate from the use case so the (fiddly, defensive) parsing of untrusted
model output is unit-testable in isolation.
"""

from __future__ import annotations

from typing import Any

from mynote.domain import (
    Block,
    CalloutBlock,
    CalloutVariant,
    CodeBlock,
    HeadingBlock,
    ImageBlock,
    ListBlock,
    Note,
    NoteGenerationError,
    ParagraphBlock,
    TableBlock,
    VideoMetadata,
)


def _as_str(value: Any) -> str:
    return value if isinstance(value, str) else ""


def _block_from_dict(raw: Any) -> Block | None:
    if not isinstance(raw, dict):
        return None
    block_type = raw.get("type")

    if block_type == "heading":
        text = _as_str(raw.get("text")).strip()
        if not text:
            return None
        level = raw.get("level", 2)
        level = level if isinstance(level, int) and 1 <= level <= 4 else 2
        return HeadingBlock(text=text, level=level)

    if block_type == "paragraph":
        text = _as_str(raw.get("text")).strip()
        return ParagraphBlock(text=text) if text else None

    if block_type == "list":
        items = [_as_str(i).strip() for i in raw.get("items", []) if _as_str(i).strip()]
        if not items:
            return None
        return ListBlock(items=tuple(items), ordered=bool(raw.get("ordered", False)))

    if block_type == "table":
        headers = [_as_str(h) for h in raw.get("headers", [])]
        rows_raw = raw.get("rows", [])
        rows = tuple(tuple(_as_str(c) for c in row) for row in rows_raw if isinstance(row, list))
        if not headers or not rows:
            return None
        return TableBlock(headers=tuple(headers), rows=rows)

    if block_type == "code":
        code = _as_str(raw.get("code"))
        if not code.strip():
            return None
        language = raw.get("language")
        return CodeBlock(code=code, language=language if isinstance(language, str) else None)

    if block_type == "callout":
        text = _as_str(raw.get("text")).strip()
        if not text:
            return None
        variant_raw = _as_str(raw.get("variant"))
        try:
            variant = CalloutVariant(variant_raw)
        except ValueError:
            variant = CalloutVariant.NOTE
        title = raw.get("title")
        return CalloutBlock(
            text=text,
            variant=variant,
            title=title if isinstance(title, str) and title.strip() else None,
        )

    if block_type == "image":
        url = _as_str(raw.get("url")).strip()
        if not url:
            return None
        caption = raw.get("caption")
        return ImageBlock(url=url, caption=caption if isinstance(caption, str) else None)

    return None


def note_from_llm_document(
    *, note_id: str, document: dict, source: VideoMetadata, language: str | None
) -> Note:
    """Validate and convert the LLM output into a :class:`Note`.

    Unknown or malformed blocks are dropped rather than failing the whole note;
    an empty result raises :class:`NoteGenerationError`.
    """
    raw_blocks = document.get("blocks")
    if not isinstance(raw_blocks, list):
        raise NoteGenerationError("LLM document has no 'blocks' array.")

    blocks: list[Block] = []
    for raw in raw_blocks:
        block = _block_from_dict(raw)
        if block is not None:
            blocks.append(block)

    if not blocks:
        raise NoteGenerationError("LLM produced no usable note blocks.")

    title = _as_str(document.get("title")).strip() or source.title
    return Note(
        id=note_id,
        title=title,
        blocks=tuple(blocks),
        source=source,
        language=language,
    )
