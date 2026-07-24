from mynote.application.subtitles import parse_subtitles, transcript_from_subtitles

VTT = """WEBVTT

00:00:00.000 --> 00:00:02.000
Hello and welcome

00:00:02.000 --> 00:00:04.000
Hello and welcome

00:00:04.000 --> 00:00:07.500
today we discuss <c>sine</c> and cosine
"""

SRT = """1
00:00:00,000 --> 00:00:02,000
First line

2
00:00:02,000 --> 00:00:05,000
Second line
"""


def test_parse_vtt_strips_header_tags_and_dedupes():
    segments = parse_subtitles(VTT)
    assert [s.text for s in segments] == [
        "Hello and welcome",
        "today we discuss sine and cosine",
    ]
    assert segments[0].start == 0.0
    assert segments[1].end == 7.5


def test_parse_srt_drops_index_lines():
    segments = parse_subtitles(SRT)
    assert [s.text for s in segments] == ["First line", "Second line"]
    assert segments[1].start == 2.0


def test_transcript_prefers_english_and_reports_source():
    transcript = transcript_from_subtitles({"es": SRT, "en": VTT}, preferred_language=None)
    assert transcript is not None
    assert transcript.language == "en"
    assert transcript.source == "subtitles:en"
    assert "cosine" in transcript.plain_text()


def test_transcript_none_when_empty():
    assert transcript_from_subtitles({}, None) is None
