import pytest

from mynote.application.collections import (
    CollectionNotFoundError,
    CollectionService,
    NoteNotFoundError,
)
from mynote.application.versions import lineage_key
from mynote.domain import Note, VideoMetadata
from mynote.infrastructure.persistence.memory import (
    InMemoryCollectionStore,
    InMemoryVersionIndex,
)

META = VideoMetadata(source_url="u", provider="YouTube", video_id="ABC", title="T")


def _note(note_id: str) -> Note:
    return Note(id=note_id, title=note_id, source=META, blocks=())


class FakeNotes:
    def __init__(self, notes):
        self._notes = {n.id: n for n in notes}

    async def save(self, note):
        self._notes[note.id] = note

    async def get(self, note_id):
        return self._notes.get(note_id)

    async def list_recent(self, limit=20):
        return list(self._notes.values())[:limit]


@pytest.mark.asyncio
async def test_create_and_list_collections():
    service = CollectionService(InMemoryCollectionStore(), FakeNotes([]))
    c = await service.create("Biology")
    assert c.name == "Biology"
    listed = await service.list()
    assert [x.id for x in listed] == [c.id]


@pytest.mark.asyncio
async def test_add_and_remove_note_membership():
    service = CollectionService(InMemoryCollectionStore(), FakeNotes([_note("n1")]))
    c = await service.create("Set")
    updated = await service.add_note(c.id, "n1")
    assert updated.note_ids == ("n1",)
    # Idempotent add.
    assert (await service.add_note(c.id, "n1")).note_ids == ("n1",)
    cleared = await service.remove_note(c.id, "n1")
    assert cleared.note_ids == ()


@pytest.mark.asyncio
async def test_add_missing_note_raises():
    service = CollectionService(InMemoryCollectionStore(), FakeNotes([]))
    c = await service.create("Set")
    with pytest.raises(NoteNotFoundError):
        await service.add_note(c.id, "ghost")


@pytest.mark.asyncio
async def test_add_to_missing_collection_raises():
    service = CollectionService(InMemoryCollectionStore(), FakeNotes([_note("n1")]))
    with pytest.raises(CollectionNotFoundError):
        await service.add_note("nope", "n1")


@pytest.mark.asyncio
async def test_version_index_orders_newest_first_and_dedupes():
    index = InMemoryVersionIndex()
    key = lineage_key(META)
    await index.add(key, "v1")
    await index.add(key, "v2")
    await index.add(key, "v1")  # dedup, keeps original position
    assert await index.versions(key) == ["v2", "v1"]


def test_lineage_key_is_stable_and_lowercase():
    assert lineage_key(META) == "youtube:abc"
