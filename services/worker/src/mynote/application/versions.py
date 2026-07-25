"""Version lineage helpers.

A note's *lineage* groups every note generated from the same source video, so
re-running a video keeps the older notes as retrievable versions.
"""

from __future__ import annotations

from mynote.domain import VideoMetadata


def lineage_key(metadata: VideoMetadata) -> str:
    """Stable key identifying the source video across regenerations."""
    return f"{metadata.provider}:{metadata.video_id}".lower()
