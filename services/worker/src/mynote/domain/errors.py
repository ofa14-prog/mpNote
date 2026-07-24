"""Domain-level errors, independent of any transport or framework."""

from __future__ import annotations


class DomainError(Exception):
    """Base class for all expected domain errors."""


class VideoIngestError(DomainError):
    """The video could not be fetched or its metadata could not be read."""


class TranscriptUnavailableError(DomainError):
    """No subtitles/transcript could be obtained for the video.

    This is an *expected* outcome (not a bug): the pipeline surfaces it as the
    ``needs_stt`` job status so the UI can explain that speech-to-text is
    required.
    """


class NoteGenerationError(DomainError):
    """The LLM provider failed to produce a valid structured note."""
