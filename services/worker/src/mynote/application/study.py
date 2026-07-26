"""Study aids: flashcards and quizzes generated from a note.

Like note structuring, generation is strictly faithful — questions and answers
must come only from the note's content, never invented. The LLM call goes through
the ``LLMProvider`` port; parsing is defensive and unit-testable with a fake.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from mynote.application.ports import LLMProvider
from mynote.application.search import note_text
from mynote.domain import Note

_FLASHCARD_SYSTEM = """\
You create study flashcards from lecture notes. Output ONLY JSON:
{"cards": [{"front": string, "back": string}, ...]}
Rules: use ONLY facts present in the notes; never invent. Fronts are concise
questions or prompts; backs are the accurate answer from the notes. Write in the
notes' language. Produce 5-12 cards covering the key ideas."""

_QUIZ_SYSTEM = """\
You create multiple-choice quizzes from lecture notes. Output ONLY JSON:
{"questions": [{"question": string, "options": [string, string, string, string],
  "answer_index": 0-3, "explanation": string}, ...]}
Rules: use ONLY facts present in the notes; never invent. Each question has
exactly 4 plausible options with exactly one correct, and answer_index points to
it. Explanations cite the reasoning from the notes. Write in the notes' language.
Produce 4-8 questions."""


@dataclass(frozen=True, slots=True)
class FlashCard:
    front: str
    back: str


@dataclass(frozen=True, slots=True)
class QuizQuestion:
    question: str
    options: tuple[str, ...]
    answer_index: int
    explanation: str | None = None


def _s(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def parse_flashcards(document: dict) -> list[FlashCard]:
    cards: list[FlashCard] = []
    for raw in document.get("cards", []) if isinstance(document, dict) else []:
        if not isinstance(raw, dict):
            continue
        front, back = _s(raw.get("front")), _s(raw.get("back"))
        if front and back:
            cards.append(FlashCard(front=front, back=back))
    return cards


def parse_quiz(document: dict) -> list[QuizQuestion]:
    questions: list[QuizQuestion] = []
    for raw in document.get("questions", []) if isinstance(document, dict) else []:
        if not isinstance(raw, dict):
            continue
        question = _s(raw.get("question"))
        options = [_s(o) for o in raw.get("options", []) if _s(o)]
        if not question or len(options) < 2:
            continue
        idx = raw.get("answer_index", 0)
        if not isinstance(idx, int) or not 0 <= idx < len(options):
            idx = 0
        questions.append(
            QuizQuestion(
                question=question,
                options=tuple(options),
                answer_index=idx,
                explanation=_s(raw.get("explanation")) or None,
            )
        )
    return questions


class StudyAidService:
    def __init__(self, llm: LLMProvider) -> None:
        self._llm = llm

    async def flashcards(self, note: Note) -> list[FlashCard]:
        document = await self._llm.generate(system=_FLASHCARD_SYSTEM, user=self._prompt(note))
        return parse_flashcards(document)

    async def quiz(self, note: Note) -> list[QuizQuestion]:
        document = await self._llm.generate(system=_QUIZ_SYSTEM, user=self._prompt(note))
        return parse_quiz(document)

    @staticmethod
    def _prompt(note: Note) -> str:
        return f"Notes titled '{note.title}':\n\n{note_text(note)}"
