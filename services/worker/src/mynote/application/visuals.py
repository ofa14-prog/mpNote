"""Pure visual-selection and placement logic.

The heavy computer-vision work (decoding frames, measuring sharpness, hashing) is
done in ``infrastructure`` and reduced to plain numbers/hashes. Everything here
operates on those primitives, so the *policy* — which frames to keep and where to
place them in the note — is pure and unit-testable without OpenCV or a video.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from mynote.domain import (
    Block,
    HeadingBlock,
    ImageBlock,
    Keyframe,
    ListBlock,
    Note,
    ParagraphBlock,
    Transcript,
)


@dataclass(frozen=True, slots=True)
class FrameCandidate:
    """A sampled frame reduced to selection metrics."""

    timestamp: float
    sharpness: float
    phash: int


def hamming(a: int, b: int) -> int:
    """Bit-difference between two perceptual hashes."""
    return bin(a ^ b).count("1")


def select_keyframes(
    candidates: list[FrameCandidate],
    *,
    min_sharpness: float,
    max_frames: int,
    phash_distance: int,
) -> list[FrameCandidate]:
    """Choose clear, non-duplicate frames spread across the timeline.

    1. Drop blurry frames (Laplacian-variance sharpness below ``min_sharpness``) —
       this removes motion blur and transitions.
    2. Collapse near-identical frames (perceptual-hash Hamming distance within
       ``phash_distance``), keeping the sharpest of each cluster — this removes
       a slide repeated across many samples.
    3. Cap to ``max_frames``, favouring the sharpest while staying spread out in
       time so the notes are illustrated evenly, not clustered.
    """
    sharp = [c for c in candidates if c.sharpness >= min_sharpness]
    sharp.sort(key=lambda c: c.timestamp)

    deduped: list[FrameCandidate] = []
    for cand in sharp:
        dup_index = next(
            (
                i
                for i, kept in enumerate(deduped)
                if hamming(kept.phash, cand.phash) <= phash_distance
            ),
            None,
        )
        if dup_index is None:
            deduped.append(cand)
        elif cand.sharpness > deduped[dup_index].sharpness:
            deduped[dup_index] = cand

    if len(deduped) <= max_frames:
        return deduped

    # Keep the sharpest, then restore chronological order.
    strongest = sorted(deduped, key=lambda c: c.sharpness, reverse=True)[:max_frames]
    return sorted(strongest, key=lambda c: c.timestamp)


# --- Placement ------------------------------------------------------------

# fmt: off
_STOPWORDS = frozenset({
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "is", "are",
    "be", "this", "that", "it", "as", "with", "at", "by", "from", "we", "you", "i",
})
# fmt: on


def _tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if len(w) > 2 and w not in _STOPWORDS}


def _window_text(transcript: Transcript, timestamp: float, radius: float) -> str:
    lo, hi = timestamp - radius, timestamp + radius
    return " ".join(seg.text for seg in transcript.segments if lo <= seg.start <= hi)


@dataclass
class _Section:
    heading_index: int
    tokens: set[str]


def _sections(blocks: tuple[Block, ...]) -> list[_Section]:
    sections: list[_Section] = []
    current: _Section | None = None
    for i, block in enumerate(blocks):
        if isinstance(block, HeadingBlock):
            current = _Section(heading_index=i, tokens=_tokens(block.text))
            sections.append(current)
        elif current is not None:
            if isinstance(block, ParagraphBlock):
                current.tokens |= _tokens(block.text)
            elif isinstance(block, ListBlock):
                current.tokens |= _tokens(" ".join(block.items))
    return sections


def _timecode(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m:02d}:{s:02d}"


def place_keyframes(
    note: Note,
    keyframes: list[Keyframe],
    transcript: Transcript,
    *,
    window_radius: float = 25.0,
    max_per_section: int = 2,
) -> Note:
    """Insert each keyframe after the note heading that best explains it.

    Matching aligns a frame's timestamp to the transcript text around it, then
    picks the section whose text overlaps that window most (lexical Jaccard).
    When there is no transcript signal, frames fall back to a proportional,
    timestamp-based placement so they are still ordered sensibly. Frame order and
    the note's own order are always preserved.
    """
    sections = _sections(note.blocks)
    if not sections or not keyframes:
        return note

    duration = transcript.duration or (keyframes[-1].timestamp if keyframes else 0.0)
    per_section_count: dict[int, int] = {}
    # heading_index -> list of ImageBlocks to insert after it
    inserts: dict[int, list[ImageBlock]] = {}

    for frame in sorted(keyframes, key=lambda k: k.timestamp):
        target = _best_section(frame, sections, transcript, window_radius, duration)
        if target is None:
            continue
        if per_section_count.get(target.heading_index, 0) >= max_per_section:
            continue
        per_section_count[target.heading_index] = per_section_count.get(target.heading_index, 0) + 1
        image = ImageBlock(
            url=frame.image,
            caption=frame.caption or f"Frame at {_timecode(frame.timestamp)}",
            timestamp=frame.timestamp,
        )
        inserts.setdefault(target.heading_index, []).append(image)

    if not inserts:
        return note

    new_blocks: list[Block] = []
    for i, block in enumerate(note.blocks):
        new_blocks.append(block)
        for image in inserts.get(i, []):
            new_blocks.append(image)

    return Note(
        id=note.id,
        title=note.title,
        blocks=tuple(new_blocks),
        source=note.source,
        language=note.language,
        created_at=note.created_at,
    )


def _best_section(
    frame: Keyframe,
    sections: list[_Section],
    transcript: Transcript,
    window_radius: float,
    duration: float,
) -> _Section | None:
    window = _tokens(_window_text(transcript, frame.timestamp, window_radius))
    if window:
        best: _Section | None = None
        best_score = 0.0
        for section in sections:
            score = _jaccard(window, section.tokens)
            if score > best_score:
                best_score, best = score, section
        if best is not None and best_score > 0.0:
            return best

    # Fallback: map the frame's position in the timeline to a section.
    if duration <= 0:
        return sections[0]
    fraction = min(max(frame.timestamp / duration, 0.0), 0.999)
    return sections[int(fraction * len(sections))]


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)
