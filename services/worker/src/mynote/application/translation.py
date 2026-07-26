"""Translate a note into another language, preserving its structure.

Produces a new note (with the same source lineage, so it shows up as a version).
Translation is faithful: only the natural-language text changes; block types,
order and code are preserved.
"""

from __future__ import annotations

import json
import uuid

from mynote.application.note_factory import note_from_llm_document
from mynote.application.ports import LLMProvider, NoteRepository, VersionIndex
from mynote.application.versions import lineage_key
from mynote.domain import Note
from mynote.infrastructure.persistence.serialization import block_to_dict

_SYSTEM = """\
You are a professional translator. You are given a structured note as JSON with a
title and typed blocks. Translate all natural-language text into the requested
language while:
- keeping the EXACT block structure, order and "type" of every block,
- preserving code blocks verbatim (do not translate code),
- keeping numbers, table shapes and URLs intact,
- never adding, removing or reordering information.
Output ONLY the translated JSON note in the same schema: {"title", "blocks": [...]}."""


class TranslateNoteService:
    def __init__(self, llm: LLMProvider, notes: NoteRepository, versions: VersionIndex) -> None:
        self._llm = llm
        self._notes = notes
        self._versions = versions

    async def translate(self, note: Note, target_language: str) -> Note:
        document = {"title": note.title, "blocks": [block_to_dict(b) for b in note.blocks]}
        user = (
            f"Target language: {target_language}\n\n"
            f"Note JSON:\n{json.dumps(document, ensure_ascii=False)}"
        )
        translated = await self._llm.generate(system=_SYSTEM, user=user)

        new_note = note_from_llm_document(
            note_id=uuid.uuid4().hex,
            document=translated,
            source=note.source,
            language=target_language,
        )
        await self._notes.save(new_note)
        await self._versions.add(lineage_key(note.source), new_note.id)
        return new_note
