"""Pydantic request/response schemas for the HTTP API."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from mynote.domain import Job, Note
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


class SearchHitResponse(BaseModel):
    note_id: str
    title: str
    provider: str
    score: float
    snippet: str


class HealthResponse(BaseModel):
    status: str
    llm_provider: str
    llm_configured: bool
    stt_enabled: bool
    visuals_enabled: bool
    semantic_search_enabled: bool
