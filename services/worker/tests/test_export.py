import json

from mynote.domain import (
    CalloutBlock,
    CalloutVariant,
    CodeBlock,
    HeadingBlock,
    ListBlock,
    Note,
    ParagraphBlock,
    TableBlock,
    VideoMetadata,
)
from mynote.infrastructure.export import to_html, to_json, to_markdown
from mynote.infrastructure.persistence.serialization import note_from_dict, note_to_dict

META = VideoMetadata(
    source_url="https://example.com/v",
    provider="Test",
    video_id="v1",
    title="Source",
    author="Author",
)

NOTE = Note(
    id="n1",
    title="My Notes",
    source=META,
    language="en",
    blocks=(
        HeadingBlock(text="Section", level=2),
        ParagraphBlock(text="A paragraph."),
        ListBlock(items=("one", "two"), ordered=True),
        TableBlock(headers=("A", "B"), rows=(("1", "2"),)),
        CodeBlock(code="print('hi')", language="python"),
        CalloutBlock(text="Careful!", variant=CalloutVariant.WARNING),
    ),
)


def test_markdown_contains_structure():
    md = to_markdown(NOTE)
    assert "# My Notes" in md
    assert "### Section" in md  # heading level 2 -> ###
    assert "1. one" in md
    assert "| A | B |" in md
    assert "```python" in md
    assert "**Warning**" in md


def test_html_escapes_and_wraps():
    html = to_html(NOTE)
    assert "<!doctype html>" in html
    assert "<h3>Section</h3>" in html  # content heading level 2 -> h3 (title is h1)
    assert "callout-warning" in html
    assert "print(&#x27;hi&#x27;)" in html or "print('hi')" in html


def test_json_roundtrips_through_domain():
    payload = json.loads(to_json(NOTE))
    assert payload["title"] == "My Notes"
    restored = note_from_dict(note_to_dict(NOTE))
    assert restored.title == NOTE.title
    assert len(restored.blocks) == len(NOTE.blocks)
    assert restored.blocks[5].variant is CalloutVariant.WARNING
