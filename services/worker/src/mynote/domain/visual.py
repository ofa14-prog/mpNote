"""Visual keyframe extracted from a video."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Keyframe:
    """A meaningful still image pulled from the video.

    ``image`` is a self-contained ``data:`` URI (base64 JPEG) so notes stay
    portable across storage, export formats and the web renderer without a
    separate media server.
    """

    timestamp: float
    image: str
    caption: str | None = None
