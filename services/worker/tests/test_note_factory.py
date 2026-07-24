import pytest

from mynote.application.note_factory import note_from_llm_document
from mynote.domain import (
    CalloutBlock,
    CalloutVariant,
    HeadingBlock,
    NoteGenerationError,
    VideoMetadata,
)

META = VideoMetadata(
    source_url="https://example.com/v",
    provider="Test",
    video_id="v1",
    title="Fallback title",
)


def test_builds_note_and_drops_malformed_blocks():
    document = {
        "title": "Trigonometry Basics",
        "blocks": [
            {"type": "heading", "level": 2, "text": "Sine"},
            {"type": "paragraph", "text": "Sine relates angle to ratio."},
            {"type": "paragraph", "text": "   "},  # dropped (empty)
            {"type": "unknown", "text": "ignore me"},  # dropped (unknown)
            {"type": "callout", "variant": "definition", "text": "Sine is opp/hyp."},
        ],
    }
    note = note_from_llm_document(note_id="n1", document=document, source=META, language="en")
    assert note.title == "Trigonometry Basics"
    assert len(note.blocks) == 3
    assert isinstance(note.blocks[0], HeadingBlock)
    callout = note.blocks[2]
    assert isinstance(callout, CalloutBlock)
    assert callout.variant is CalloutVariant.DEFINITION


def test_falls_back_to_source_title():
    document = {"blocks": [{"type": "paragraph", "text": "Body."}]}
    note = note_from_llm_document(note_id="n1", document=document, source=META, language=None)
    assert note.title == "Fallback title"


def test_raises_when_no_usable_blocks():
    with pytest.raises(NoteGenerationError):
        note_from_llm_document(note_id="n1", document={"blocks": []}, source=META, language=None)


def test_raises_when_blocks_missing():
    with pytest.raises(NoteGenerationError):
        note_from_llm_document(note_id="n1", document={"title": "x"}, source=META, language=None)
