"""Collection (project) service: create groups of notes and manage membership."""

from __future__ import annotations

import uuid

from mynote.application.ports import CollectionStore, NoteRepository
from mynote.domain import Collection


class CollectionNotFoundError(Exception):
    pass


class NoteNotFoundError(Exception):
    pass


class CollectionService:
    def __init__(self, store: CollectionStore, notes: NoteRepository) -> None:
        self._store = store
        self._notes = notes

    async def create(self, name: str) -> Collection:
        collection = Collection(id=uuid.uuid4().hex, name=name.strip() or "Untitled")
        await self._store.save(collection)
        return collection

    async def list(self) -> list[Collection]:
        return await self._store.list_all()

    async def get(self, collection_id: str) -> Collection | None:
        return await self._store.get(collection_id)

    async def delete(self, collection_id: str) -> None:
        await self._store.delete(collection_id)

    async def add_note(self, collection_id: str, note_id: str) -> Collection:
        collection = await self._require(collection_id)
        if await self._notes.get(note_id) is None:
            raise NoteNotFoundError(note_id)
        updated = collection.with_note(note_id)
        await self._store.save(updated)
        return updated

    async def remove_note(self, collection_id: str, note_id: str) -> Collection:
        collection = await self._require(collection_id)
        updated = collection.without_note(note_id)
        await self._store.save(updated)
        return updated

    async def _require(self, collection_id: str) -> Collection:
        collection = await self._store.get(collection_id)
        if collection is None:
            raise CollectionNotFoundError(collection_id)
        return collection
