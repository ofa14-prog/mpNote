"""Pydantic request/response schemas for the HTTP API."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from mynote.domain import Collection, Job, Note
from mynote.infrastructure.persistence.serialization import note_to_dict


class CreateJobRequest(BaseModel):
    url: str = Field(..., description="Video URL to process.", min_length=4)


class JobResponse(BaseModel):
    id: str
    url: str
    status: str
    progress: int
    note_id: str | None = None
    title: str | None = None
    error: str | None = None

    @classmethod
    def from_domain(cls, job: Job) -> JobResponse:
        return cls(
            id=job.id,
            url=job.url,
            status=job.status.value,
            progress=job.progress,
            note_id=job.note_id,
            title=job.title,
            error=job.error,
        )


class NoteSummary(BaseModel):
    id: str
    title: str
    provider: str
    author: str | None = None
    created_at: str

    @classmethod
    def from_domain(cls, note: Note) -> NoteSummary:
        return cls(
            id=note.id,
            title=note.title,
            provider=note.source.provider,
            author=note.source.author,
            created_at=note.created_at.isoformat(),
        )


class NoteResponse(BaseModel):
    """Full note document; body mirrors the shared serialization shape."""

    id: str
    title: str
    language: str | None
    created_at: str
    source: dict[str, Any]
    blocks: list[dict[str, Any]]

    @classmethod
    def from_domain(cls, note: Note) -> NoteResponse:
        return cls(**note_to_dict(note))


class CreateCollectionRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)


class AddNoteRequest(BaseModel):
    note_id: str = Field(..., min_length=1)


class TranslateRequest(BaseModel):
    language: str = Field(..., min_length=2, max_length=40)


class CollectionSummary(BaseModel):
    id: str
    name: str
    note_count: int
    created_at: str

    @classmethod
    def from_domain(cls, collection: Collection) -> CollectionSummary:
        return cls(
            id=collection.id,
            name=collection.name,
            note_count=len(collection.note_ids),
            created_at=collection.created_at.isoformat(),
        )


class CollectionResponse(BaseModel):
    id: str
    name: str
    created_at: str
    notes: list[NoteSummary]

    @classmethod
    def build(cls, collection: Collection, notes: list[Note]) -> CollectionResponse:
        return cls(
            id=collection.id,
            name=collection.name,
            created_at=collection.created_at.isoformat(),
            notes=[NoteSummary.from_domain(n) for n in notes],
        )


class SearchHitResponse(BaseModel):
    note_id: str
    title: str
    provider: str
    score: float
    snippet: str


class FlashCardResponse(BaseModel):
    front: str
    back: str


class QuizQuestionResponse(BaseModel):
    question: str
    options: list[str]
    answer_index: int
    explanation: str | None = None


class HealthResponse(BaseModel):
    status: str
    llm_provider: str
    llm_configured: bool
    stt_enabled: bool
    visuals_enabled: bool
    semantic_search_enabled: bool
