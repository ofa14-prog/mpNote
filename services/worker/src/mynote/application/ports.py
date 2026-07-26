"""Ports (interfaces) the application layer depends on.

Concrete adapters live in ``mynote.infrastructure`` and implement these
protocols, keeping the use cases free of framework and vendor details (DIP).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from mynote.domain import Collection, Job, Keyframe, Note, Transcript, Video


@runtime_checkable
class VideoIngestor(Protocol):
    """Fetch video metadata and any available subtitles from a URL."""

    def supports(self, url: str) -> bool: ...

    async def ingest(self, url: str) -> Video: ...


@runtime_checkable
class FrameExtractor(Protocol):
    """Extract meaningful, deduplicated keyframes (as data URIs) from a video."""

    async def extract(self, video: Video) -> list[Keyframe]: ...


@runtime_checkable
class Transcriber(Protocol):
    """Produce a transcript from a video when subtitles are not available."""

    async def transcribe(self, video: Video) -> Transcript: ...


@runtime_checkable
class LLMProvider(Protocol):
    """Turn a raw transcript into structured note blocks (as JSON)."""

    @property
    def available(self) -> bool:
        """Whether the provider is configured (e.g. an API key is present)."""
        ...

    async def structure_notes(
        self, *, title: str, transcript_text: str, language: str | None
    ) -> dict:
        """Return a JSON-serializable note document: ``{"title", "blocks": [...]}``."""
        ...

    async def generate(self, *, system: str, user: str) -> dict:
        """Run a JSON-returning completion for a custom prompt (e.g. study aids)."""
        ...


@runtime_checkable
class Embedder(Protocol):
    """Produce embedding vectors for text (optional, for semantic search)."""

    @property
    def available(self) -> bool: ...

    async def embed(self, texts: list[str]) -> list[list[float]]: ...


@runtime_checkable
class NoteRepository(Protocol):
    async def save(self, note: Note) -> None: ...

    async def get(self, note_id: str) -> Note | None: ...

    async def list_recent(self, limit: int = 20) -> list[Note]: ...


@runtime_checkable
class JobStore(Protocol):
    async def save(self, job: Job) -> None: ...

    async def get(self, job_id: str) -> Job | None: ...


@runtime_checkable
class CollectionStore(Protocol):
    async def save(self, collection: Collection) -> None: ...

    async def get(self, collection_id: str) -> Collection | None: ...

    async def list_all(self) -> list[Collection]: ...

    async def delete(self, collection_id: str) -> None: ...


@runtime_checkable
class VersionIndex(Protocol):
    """Tracks the note ids produced for the same source video, in order."""

    async def add(self, lineage_key: str, note_id: str) -> None: ...

    async def versions(self, lineage_key: str) -> list[str]: ...
