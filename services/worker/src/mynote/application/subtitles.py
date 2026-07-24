"""Pure subtitle parsing (VTT / SRT) into a domain :class:`Transcript`.

These are open, well-specified text formats, so parsing them is orchestration
logic (no vendor SDK, no I/O) and lives in the application layer.
"""

from __future__ import annotations

import re

from mynote.domain import Transcript, TranscriptSegment

_TIMECODE = re.compile(r"(?P<h>\d{1,2}):(?P<m>\d{2}):(?P<s>\d{2})[.,](?P<ms>\d{1,3})")
_CUE_TAG = re.compile(r"<[^>]+>")  # inline tags like <c> or <00:00:01.000>


def _to_seconds(h: str, m: str, s: str, ms: str) -> float:
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms.ljust(3, "0")) / 1000


def _clean_text(text: str) -> str:
    text = _CUE_TAG.sub("", text)
    return " ".join(text.split()).strip()


def _parse_cue_block(block: str) -> TranscriptSegment | None:
    lines = [ln for ln in block.splitlines() if ln.strip()]
    if not lines:
        return None

    # Drop a leading numeric SRT index line.
    if lines[0].strip().isdigit():
        lines = lines[1:]
    if not lines:
        return None

    times = _TIMECODE.findall(lines[0])
    if len(times) < 2 or "-->" not in lines[0]:
        return None

    start = _to_seconds(*times[0])
    end = _to_seconds(*times[1])
    text = _clean_text(" ".join(lines[1:]))
    if not text:
        return None
    return TranscriptSegment(text=text, start=start, end=end)


def parse_subtitles(raw: str) -> list[TranscriptSegment]:
    """Parse VTT or SRT text into ordered segments, de-duplicating repeats.

    Auto-generated captions frequently repeat a line across consecutive cues as
    words roll in; we collapse immediate duplicates to keep the transcript clean.
    """
    body = raw.replace("\r\n", "\n").replace("\r", "\n")
    body = re.sub(r"^WEBVTT.*?\n\n", "", body, count=1, flags=re.DOTALL)

    segments: list[TranscriptSegment] = []
    for block in re.split(r"\n\s*\n", body):
        seg = _parse_cue_block(block)
        if seg is None:
            continue
        if segments and segments[-1].text == seg.text:
            continue
        segments.append(seg)
    return segments


def _pick_language(subtitles: dict[str, str], preferred: str | None) -> str | None:
    if not subtitles:
        return None
    if preferred:
        for key in subtitles:
            if key == preferred or key.startswith(f"{preferred}-"):
                return key
    for key in subtitles:
        if key.startswith("en"):
            return key
    return next(iter(subtitles))


def transcript_from_subtitles(
    subtitles: dict[str, str], preferred_language: str | None
) -> Transcript | None:
    """Choose the best subtitle track and parse it, or ``None`` if unusable."""
    lang = _pick_language(subtitles, preferred_language)
    if lang is None:
        return None
    segments = parse_subtitles(subtitles[lang])
    if not segments:
        return None
    return Transcript(
        segments=tuple(segments),
        language=lang,
        source=f"subtitles:{lang}",
    )
