"""Redis-backed ``JobStore`` and ``NoteRepository``.

Notes and jobs are stored as JSON strings. A capped list tracks recent note ids
so the home page can show a history without a full keyspace scan.
"""

from __future__ import annotations

import json

import redis.asyncio as redis

from mynote.domain import Collection, Job, Note
from mynote.infrastructure.persistence.serialization import (
    collection_from_dict,
    collection_to_dict,
    job_from_dict,
    job_to_dict,
    note_from_dict,
    note_to_dict,
)

_JOB_PREFIX = "mynote:job:"
_NOTE_PREFIX = "mynote:note:"
_RECENT_NOTES = "mynote:notes:recent"
_COLLECTION_PREFIX = "mynote:collection:"
_COLLECTION_IDS = "mynote:collections"
_LINEAGE_PREFIX = "mynote:lineage:"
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


class RedisCollectionStore:
    def __init__(self, client: redis.Redis) -> None:
        self._redis = client

    async def save(self, collection: Collection) -> None:
        pipe = self._redis.pipeline()
        pipe.set(f"{_COLLECTION_PREFIX}{collection.id}", json.dumps(collection_to_dict(collection)))
        pipe.sadd(_COLLECTION_IDS, collection.id)
        await pipe.execute()

    async def get(self, collection_id: str) -> Collection | None:
        raw = await self._redis.get(f"{_COLLECTION_PREFIX}{collection_id}")
        if raw is None:
            return None
        return collection_from_dict(json.loads(raw))

    async def list_all(self) -> list[Collection]:
        ids = await self._redis.smembers(_COLLECTION_IDS)
        if not ids:
            return []
        raws = await self._redis.mget([f"{_COLLECTION_PREFIX}{i}" for i in ids])
        collections = [collection_from_dict(json.loads(r)) for r in raws if r is not None]
        return sorted(collections, key=lambda c: c.created_at, reverse=True)

    async def delete(self, collection_id: str) -> None:
        pipe = self._redis.pipeline()
        pipe.delete(f"{_COLLECTION_PREFIX}{collection_id}")
        pipe.srem(_COLLECTION_IDS, collection_id)
        await pipe.execute()


class RedisVersionIndex:
    def __init__(self, client: redis.Redis) -> None:
        self._redis = client

    async def add(self, lineage_key: str, note_id: str) -> None:
        key = f"{_LINEAGE_PREFIX}{lineage_key}"
        # Keep one entry per note id, newest last (RPUSH), dedup first.
        await self._redis.lrem(key, 0, note_id)
        await self._redis.rpush(key, note_id)

    async def versions(self, lineage_key: str) -> list[str]:
        ids = await self._redis.lrange(f"{_LINEAGE_PREFIX}{lineage_key}", 0, -1)
        return list(reversed(ids))


def create_redis_client(url: str) -> redis.Redis:
    return redis.from_url(url, encoding="utf-8", decode_responses=True)
