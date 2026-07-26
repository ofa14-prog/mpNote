import json

import pytest

from mynote.application.translation import TranslateNoteService
from mynote.application.versions import lineage_key
from mynote.domain import HeadingBlock, Note, ParagraphBlock, VideoMetadata
from mynote.infrastructure.persistence.memory import (
    InMemoryNoteRepository,
    InMemoryVersionIndex,
)

META = VideoMetadata(source_url="u", provider="YouTube", video_id="ABC", title="Trig")
NOTE = Note(
    id="orig",
    title="Sine",
    source=META,
    language="en",
    blocks=(HeadingBlock(text="Sine", level=1), ParagraphBlock(text="Opposite over hypotenuse.")),
)


class FakeLLM:
    available = True

    def __init__(self):
        self.seen_user = None

    async def structure_notes(self, **kwargs):
        return {}

    async def generate(self, *, system, user):
        self.seen_user = user
        # Pretend to translate to Turkish.
        return {
            "title": "Sinüs",
            "blocks": [
                {"type": "heading", "level": 1, "text": "Sinüs"},
                {"type": "paragraph", "text": "Karşı bölü hipotenüs."},
            ],
        }


@pytest.mark.asyncio
async def test_translate_creates_new_faithful_note_and_version():
    llm = FakeLLM()
    notes = InMemoryNoteRepository()
    versions = InMemoryVersionIndex()
    await notes.save(NOTE)

    service = TranslateNoteService(llm, notes, versions)
    translated = await service.translate(NOTE, "Turkish")

    assert translated.id != NOTE.id
    assert translated.language == "Turkish"
    assert translated.title == "Sinüs"
    assert translated.source.video_id == "ABC"  # same source lineage

    # The original content was handed to the model.
    assert "Opposite over hypotenuse." in (llm.seen_user or "")
    payload = json.loads((llm.seen_user or "").split("Note JSON:\n", 1)[1])
    assert payload["title"] == "Sine"

    # It is retrievable and registered as a version of the same source.
    assert await notes.get(translated.id) is not None
    assert translated.id in await versions.versions(lineage_key(META))
