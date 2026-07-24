"""Video and its extracted metadata."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class Chapter:
    """A named segment of the video timeline (seconds)."""

    title: str
    start: float
    end: float | None = None


@dataclass(frozen=True, slots=True)
class VideoMetadata:
    """Everything we learned about the source video, provider-agnostic."""

    source_url: str
    provider: str
    video_id: str
    title: str
    author: str | None = None
    duration: float | None = None
    language: str | None = None
    thumbnail: str | None = None
    chapters: tuple[Chapter, ...] = field(default_factory=tuple)


@dataclass(frozen=True, slots=True)
class Video:
    """A video plus whatever raw subtitle payloads the ingestor found.

    ``subtitles`` maps a language code to the raw subtitle text (VTT/SRT). It may
    be empty, in which case the transcript stage must fall back to STT.
    """

    metadata: VideoMetadata
    subtitles: dict[str, str] = field(default_factory=dict)
