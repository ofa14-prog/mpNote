"""Collection (a.k.a. project): an ordered grouping of notes."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass(frozen=True, slots=True)
class Collection:
    """A named, ordered set of note ids.

    Membership is stored here rather than on the note, so notes stay immutable
    value objects and a note can belong to several collections.
    """

    id: str
    name: str
    note_ids: tuple[str, ...] = ()
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def with_note(self, note_id: str) -> Collection:
        if note_id in self.note_ids:
            return self
        return self._replace(note_ids=(*self.note_ids, note_id))

    def without_note(self, note_id: str) -> Collection:
        if note_id not in self.note_ids:
            return self
        return self._replace(note_ids=tuple(n for n in self.note_ids if n != note_id))

    def _replace(self, **changes: object) -> Collection:
        return Collection(
            id=changes.get("id", self.id),  # type: ignore[arg-type]
            name=changes.get("name", self.name),  # type: ignore[arg-type]
            note_ids=changes.get("note_ids", self.note_ids),  # type: ignore[arg-type]
            created_at=changes.get("created_at", self.created_at),  # type: ignore[arg-type]
        )
