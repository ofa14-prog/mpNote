import pytest

from mynote.application.study import (
    StudyAidService,
    parse_flashcards,
    parse_quiz,
)
from mynote.domain import HeadingBlock, Note, ParagraphBlock, VideoMetadata

META = VideoMetadata(source_url="u", provider="Test", video_id="v", title="T")
NOTE = Note(
    id="n1",
    title="Photosynthesis",
    source=META,
    blocks=(HeadingBlock(text="Overview", level=1), ParagraphBlock(text="Light to energy.")),
)


def test_parse_flashcards_keeps_valid_and_drops_incomplete():
    doc = {
        "cards": [
            {"front": "What is it?", "back": "A process."},
            {"front": "", "back": "no front"},  # dropped
            {"front": "only front"},  # dropped
            "not a dict",  # dropped
        ]
    }
    cards = parse_flashcards(doc)
    assert len(cards) == 1
    assert cards[0].front == "What is it?"


def test_parse_quiz_validates_options_and_answer_index():
    doc = {
        "questions": [
            {
                "question": "Q1?",
                "options": ["a", "b", "c", "d"],
                "answer_index": 2,
                "explanation": "because",
            },
            {"question": "too few", "options": ["only one"]},  # dropped
            {"question": "bad idx", "options": ["a", "b"], "answer_index": 9},  # clamped to 0
        ]
    }
    quiz = parse_quiz(doc)
    assert len(quiz) == 2
    assert quiz[0].answer_index == 2
    assert quiz[1].answer_index == 0  # out-of-range clamped


class FakeLLM:
    available = True

    def __init__(self, doc):
        self._doc = doc
        self.seen_user = None

    async def structure_notes(self, **kwargs):  # unused here
        return {}

    async def generate(self, *, system, user):
        self.seen_user = user
        return self._doc


@pytest.mark.asyncio
async def test_service_generates_flashcards_from_note_content():
    llm = FakeLLM({"cards": [{"front": "F", "back": "B"}]})
    cards = await StudyAidService(llm).flashcards(NOTE)
    assert [c.front for c in cards] == ["F"]
    assert "Photosynthesis" in (llm.seen_user or "")


@pytest.mark.asyncio
async def test_service_generates_quiz():
    llm = FakeLLM(
        {"questions": [{"question": "Q?", "options": ["a", "b", "c", "d"], "answer_index": 1}]}
    )
    quiz = await StudyAidService(llm).quiz(NOTE)
    assert quiz[0].options[quiz[0].answer_index] == "b"
