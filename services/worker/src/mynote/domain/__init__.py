"""Pure domain model. No framework, I/O or third-party SDK imports allowed here."""

from mynote.domain.collection import Collection
from mynote.domain.errors import (
    DomainError,
    NoteGenerationError,
    TranscriptUnavailableError,
    VideoIngestError,
)
from mynote.domain.job import Job, JobStatus
from mynote.domain.note import (
    Block,
    CalloutBlock,
    CalloutVariant,
    CodeBlock,
    HeadingBlock,
    ImageBlock,
    ListBlock,
    Note,
    ParagraphBlock,
    TableBlock,
)
from mynote.domain.transcript import Transcript, TranscriptSegment
from mynote.domain.video import Chapter, Video, VideoMetadata
from mynote.domain.visual import Keyframe

__all__ = [
    "Block",
    "CalloutBlock",
    "CalloutVariant",
    "Chapter",
    "CodeBlock",
    "Collection",
    "DomainError",
    "HeadingBlock",
    "ImageBlock",
    "Job",
    "JobStatus",
    "Keyframe",
    "ListBlock",
    "Note",
    "NoteGenerationError",
    "ParagraphBlock",
    "TableBlock",
    "Transcript",
    "TranscriptSegment",
    "TranscriptUnavailableError",
    "Video",
    "VideoIngestError",
    "VideoMetadata",
]
