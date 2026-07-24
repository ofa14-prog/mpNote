"""Transcript model: an ordered list of timestamped segments."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class TranscriptSegment:
    """A single utterance with its start/end time in seconds."""

    text: str
    start: float
    end: float | None = None
    speaker: str | None = None


@dataclass(frozen=True, slots=True)
class Transcript:
    """The full transcript for a video, in chronological order.

    ``source`` records how it was obtained (e.g. ``"subtitles:en"`` or
    ``"stt:whisper"``) — useful for provenance and debugging.
    """

    segments: tuple[TranscriptSegment, ...] = field(default_factory=tuple)
    language: str | None = None
    source: str = "unknown"

    @property
    def is_empty(self) -> bool:
        return not self.segments

    def plain_text(self) -> str:
        """Concatenate segments into a single, whitespace-normalized string."""
        return "\n".join(seg.text for seg in self.segments if seg.text.strip())

    @property
    def duration(self) -> float:
        if not self.segments:
            return 0.0
        last = self.segments[-1]
        return last.end if last.end is not None else last.start
