"""In-memory ``JobStore`` and ``NoteRepository`` implementations.

Default in tests and for zero-dependency local runs. State is per-process, so
production uses :class:`RedisStore` instead.
"""

from __future__ import annotations

import asyncio
from collections import OrderedDict

from mynote.domain import Collection, Job, Note


class InMemoryJobStore:
    def __init__(self) -> None:
        self._jobs: dict[str, Job] = {}
        self._lock = asyncio.Lock()

    async def save(self, job: Job) -> None:
        async with self._lock:
            self._jobs[job.id] = job

    async def get(self, job_id: str) -> Job | None:
        return self._jobs.get(job_id)


class InMemoryNoteRepository:
    def __init__(self) -> None:
        self._notes: OrderedDict[str, Note] = OrderedDict()
        self._lock = asyncio.Lock()

    async def save(self, note: Note) -> None:
        async with self._lock:
            self._notes[note.id] = note
            self._notes.move_to_end(note.id)

    async def get(self, note_id: str) -> Note | None:
        return self._notes.get(note_id)

    async def list_recent(self, limit: int = 20) -> list[Note]:
        return list(reversed(list(self._notes.values())))[:limit]


class InMemoryCollectionStore:
    def __init__(self) -> None:
        self._items: dict[str, Collection] = {}
        self._lock = asyncio.Lock()

    async def save(self, collection: Collection) -> None:
        async with self._lock:
            self._items[collection.id] = collection

    async def get(self, collection_id: str) -> Collection | None:
        return self._items.get(collection_id)

    async def list_all(self) -> list[Collection]:
        return sorted(self._items.values(), key=lambda c: c.created_at, reverse=True)

    async def delete(self, collection_id: str) -> None:
        async with self._lock:
            self._items.pop(collection_id, None)


class InMemoryVersionIndex:
    def __init__(self) -> None:
        self._lineages: dict[str, list[str]] = {}
        self._lock = asyncio.Lock()

    async def add(self, lineage_key: str, note_id: str) -> None:
        async with self._lock:
            ids = self._lineages.setdefault(lineage_key, [])
            if note_id not in ids:
                ids.append(note_id)

    async def versions(self, lineage_key: str) -> list[str]:
        return list(reversed(self._lineages.get(lineage_key, [])))
