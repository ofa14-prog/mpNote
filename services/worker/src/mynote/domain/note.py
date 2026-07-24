"""Structured note model.

A :class:`Note` is an ordered list of typed blocks. This intentionally mirrors a
small, well-understood subset of rich documents so it can be serialized to
Markdown/HTML/JSON losslessly and rendered consistently by the web app.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum

from mynote.domain.video import VideoMetadata


class CalloutVariant(StrEnum):
    NOTE = "note"
    WARNING = "warning"
    DEFINITION = "definition"


@dataclass(frozen=True, slots=True)
class HeadingBlock:
    text: str
    level: int = 2  # 1..4
    type: str = "heading"


@dataclass(frozen=True, slots=True)
class ParagraphBlock:
    text: str
    type: str = "paragraph"


@dataclass(frozen=True, slots=True)
class ListBlock:
    items: tuple[str, ...]
    ordered: bool = False
    type: str = "list"


@dataclass(frozen=True, slots=True)
class TableBlock:
    headers: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    type: str = "table"


@dataclass(frozen=True, slots=True)
class CodeBlock:
    code: str
    language: str | None = None
    type: str = "code"


@dataclass(frozen=True, slots=True)
class CalloutBlock:
    text: str
    variant: CalloutVariant = CalloutVariant.NOTE
    title: str | None = None
    type: str = "callout"


@dataclass(frozen=True, slots=True)
class ImageBlock:
    url: str
    caption: str | None = None
    timestamp: float | None = None
    type: str = "image"


# Discriminated union of everything a note body can contain.
Block = (
    HeadingBlock | ParagraphBlock | ListBlock | TableBlock | CodeBlock | CalloutBlock | ImageBlock
)


@dataclass(frozen=True, slots=True)
class Note:
    """A finished, structured note derived from a video."""

    id: str
    title: str
    blocks: tuple[Block, ...]
    source: VideoMetadata
    language: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
