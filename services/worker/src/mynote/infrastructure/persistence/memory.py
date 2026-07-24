"""In-memory ``JobStore`` and ``NoteRepository`` implementations.

Default in tests and for zero-dependency local runs. State is per-process, so
production uses :class:`RedisStore` instead.
"""

from __future__ import annotations

import asyncio
from collections import OrderedDict

from mynote.domain import Job, Note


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
