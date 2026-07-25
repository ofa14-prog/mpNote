"""(De)serialization between domain objects and plain dicts / JSON.

Reused by the Redis store, the JSON export and the API response schemas so the
wire shape of a note is defined in exactly one place.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict
from datetime import datetime

from mynote.domain import (
    Block,
    CalloutBlock,
    CalloutVariant,
    Chapter,
    CodeBlock,
    Collection,
    HeadingBlock,
    ImageBlock,
    Job,
    JobStatus,
    ListBlock,
    Note,
    ParagraphBlock,
    TableBlock,
    VideoMetadata,
)

# --- Note -----------------------------------------------------------------


def block_to_dict(block: Block) -> dict:
    data = asdict(block)
    if isinstance(block, CalloutBlock):
        data["variant"] = block.variant.value
    return data


def _metadata_to_dict(meta: VideoMetadata) -> dict:
    data = asdict(meta)
    data["chapters"] = [asdict(c) for c in meta.chapters]
    return data


def note_to_dict(note: Note) -> dict:
    return {
        "id": note.id,
        "title": note.title,
        "language": note.language,
        "created_at": note.created_at.isoformat(),
        "source": _metadata_to_dict(note.source),
        "blocks": [block_to_dict(b) for b in note.blocks],
    }


_BLOCK_BUILDERS: dict[str, Callable[[dict], Block]] = {
    "heading": lambda d: HeadingBlock(text=d["text"], level=d.get("level", 2)),
    "paragraph": lambda d: ParagraphBlock(text=d["text"]),
    "list": lambda d: ListBlock(items=tuple(d["items"]), ordered=d.get("ordered", False)),
    "table": lambda d: TableBlock(
        headers=tuple(d["headers"]),
        rows=tuple(tuple(r) for r in d["rows"]),
    ),
    "code": lambda d: CodeBlock(code=d["code"], language=d.get("language")),
    "callout": lambda d: CalloutBlock(
        text=d["text"],
        variant=CalloutVariant(d.get("variant", "note")),
        title=d.get("title"),
    ),
    "image": lambda d: ImageBlock(
        url=d["url"], caption=d.get("caption"), timestamp=d.get("timestamp")
    ),
}


def _metadata_from_dict(data: dict) -> VideoMetadata:
    chapters = tuple(
        Chapter(title=c["title"], start=c["start"], end=c.get("end"))
        for c in data.get("chapters", [])
    )
    return VideoMetadata(
        source_url=data["source_url"],
        provider=data["provider"],
        video_id=data["video_id"],
        title=data["title"],
        author=data.get("author"),
        duration=data.get("duration"),
        language=data.get("language"),
        thumbnail=data.get("thumbnail"),
        chapters=chapters,
    )


def note_from_dict(data: dict) -> Note:
    blocks = tuple(
        _BLOCK_BUILDERS[b["type"]](b)
        for b in data.get("blocks", [])
        if b.get("type") in _BLOCK_BUILDERS
    )
    return Note(
        id=data["id"],
        title=data["title"],
        blocks=blocks,
        source=_metadata_from_dict(data["source"]),
        language=data.get("language"),
        created_at=datetime.fromisoformat(data["created_at"]),
    )


# --- Job ------------------------------------------------------------------


def job_to_dict(job: Job) -> dict:
    return {
        "id": job.id,
        "url": job.url,
        "status": job.status.value,
        "note_id": job.note_id,
        "title": job.title,
        "error": job.error,
        "created_at": job.created_at.isoformat(),
        "updated_at": job.updated_at.isoformat(),
    }


def job_from_dict(data: dict) -> Job:
    return Job(
        id=data["id"],
        url=data["url"],
        status=JobStatus(data["status"]),
        note_id=data.get("note_id"),
        title=data.get("title"),
        error=data.get("error"),
        created_at=datetime.fromisoformat(data["created_at"]),
        updated_at=datetime.fromisoformat(data["updated_at"]),
    )


# --- Collection -----------------------------------------------------------


def collection_to_dict(collection: Collection) -> dict:
    return {
        "id": collection.id,
        "name": collection.name,
        "note_ids": list(collection.note_ids),
        "created_at": collection.created_at.isoformat(),
    }


def collection_from_dict(data: dict) -> Collection:
    return Collection(
        id=data["id"],
        name=data["name"],
        note_ids=tuple(data.get("note_ids", [])),
        created_at=datetime.fromisoformat(data["created_at"]),
    )
