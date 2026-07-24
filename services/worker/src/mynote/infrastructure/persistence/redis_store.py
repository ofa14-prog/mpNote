"""Redis-backed ``JobStore`` and ``NoteRepository``.

Notes and jobs are stored as JSON strings. A capped list tracks recent note ids
so the home page can show a history without a full keyspace scan.
"""

from __future__ import annotations

import json

import redis.asyncio as redis

from mynote.domain import Job, Note
from mynote.infrastructure.persistence.serialization import (
    job_from_dict,
    job_to_dict,
    note_from_dict,
    note_to_dict,
)

_JOB_PREFIX = "mynote:job:"
_NOTE_PREFIX = "mynote:note:"
_RECENT_NOTES = "mynote:notes:recent"
_JOB_TTL_SECONDS = 60 * 60 * 24  # jobs are ephemeral progress records
_RECENT_CAP = 100


class RedisJobStore:
    def __init__(self, client: redis.Redis) -> None:
        self._redis = client

    async def save(self, job: Job) -> None:
        await self._redis.set(
            f"{_JOB_PREFIX}{job.id}",
            json.dumps(job_to_dict(job)),
            ex=_JOB_TTL_SECONDS,
        )

    async def get(self, job_id: str) -> Job | None:
        raw = await self._redis.get(f"{_JOB_PREFIX}{job_id}")
        if raw is None:
            return None
        return job_from_dict(json.loads(raw))


class RedisNoteRepository:
    def __init__(self, client: redis.Redis) -> None:
        self._redis = client

    async def save(self, note: Note) -> None:
        await self._redis.set(f"{_NOTE_PREFIX}{note.id}", json.dumps(note_to_dict(note)))
        pipe = self._redis.pipeline()
        pipe.lrem(_RECENT_NOTES, 0, note.id)
        pipe.lpush(_RECENT_NOTES, note.id)
        pipe.ltrim(_RECENT_NOTES, 0, _RECENT_CAP - 1)
        await pipe.execute()

    async def get(self, note_id: str) -> Note | None:
        raw = await self._redis.get(f"{_NOTE_PREFIX}{note_id}")
        if raw is None:
            return None
        return note_from_dict(json.loads(raw))

    async def list_recent(self, limit: int = 20) -> list[Note]:
        ids = await self._redis.lrange(_RECENT_NOTES, 0, limit - 1)
        if not ids:
            return []
        raws = await self._redis.mget([f"{_NOTE_PREFIX}{i}" for i in ids])
        return [note_from_dict(json.loads(r)) for r in raws if r is not None]


def create_redis_client(url: str) -> redis.Redis:
    return redis.from_url(url, encoding="utf-8", decode_responses=True)
