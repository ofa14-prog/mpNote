from dataclasses import dataclass

from mynote.infrastructure.transcription import build_transcript


@dataclass
class FakeSeg:
    start: float
    end: float
    text: str


def test_build_transcript_maps_segments_and_marks_source():
    raw = [FakeSeg(0.0, 1.5, "Hello world"), FakeSeg(1.5, 3.0, "second line")]
    transcript = build_transcript(raw, language="en")
    assert transcript.source == "stt:whisper"
    assert transcript.language == "en"
    assert [s.text for s in transcript.segments] == ["Hello world", "second line"]
    assert transcript.segments[0].end == 1.5


def test_build_transcript_drops_blank_segments():
    raw = [FakeSeg(0.0, 1.0, "   "), FakeSeg(1.0, 2.0, "kept")]
    transcript = build_transcript(raw, language=None)
    assert [s.text for s in transcript.segments] == ["kept"]
