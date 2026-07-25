import pytest

from mynote.application.use_cases import GenerateNotesFromVideo
from mynote.domain import JobStatus, Video, VideoMetadata
from mynote.infrastructure.persistence.memory import (
    InMemoryJobStore,
    InMemoryNoteRepository,
)

VTT = """WEBVTT

00:00:00.000 --> 00:00:03.000
Photosynthesis converts light into energy.
"""

META = VideoMetadata(
    source_url="https://youtube.com/watch?v=abc",
    provider="Youtube",
    video_id="abc",
    title="Biology 101",
    language="en",
)


class FakeIngestor:
    def __init__(self, video: Video) -> None:
        self._video = video

    def supports(self, url: str) -> bool:
        return True

    async def ingest(self, url: str) -> Video:
        return self._video


class FakeLLM:
    def __init__(self, available: bool = True) -> None:
        self._available = available
        self.seen_transcript: str | None = None

    @property
    def available(self) -> bool:
        return self._available

    async def structure_notes(self, *, title, transcript_text, language):
        self.seen_transcript = transcript_text
        return {
            "title": "Photosynthesis",
            "blocks": [
                {"type": "heading", "level": 2, "text": "Overview"},
                {"type": "paragraph", "text": "Light becomes chemical energy."},
            ],
        }


async def _run(ingestor, llm):
    jobs = InMemoryJobStore()
    notes = InMemoryNoteRepository()
    use_case = GenerateNotesFromVideo(
        ingestor=ingestor, llm=llm, note_repository=notes, job_store=jobs
    )
    job = await use_case.create_job("https://youtube.com/watch?v=abc")
    await use_case.run(job)
    return job, notes


@pytest.mark.asyncio
async def test_full_pipeline_completes_and_persists_note():
    llm = FakeLLM()
    video = Video(metadata=META, subtitles={"en": VTT})
    job, notes = await _run(FakeIngestor(video), llm)

    assert job.status is JobStatus.COMPLETED
    assert job.note_id is not None
    assert "Photosynthesis converts light" in (llm.seen_transcript or "")

    note = await notes.get(job.note_id)
    assert note is not None
    assert note.title == "Photosynthesis"
    assert note.source.provider == "Youtube"


@pytest.mark.asyncio
async def test_missing_subtitles_yields_needs_stt():
    video = Video(metadata=META, subtitles={})
    job, _ = await _run(FakeIngestor(video), FakeLLM())
    assert job.status is JobStatus.NEEDS_STT
    assert "speech-to-text" in (job.error or "").lower()


@pytest.mark.asyncio
async def test_unconfigured_llm_fails_cleanly():
    video = Video(metadata=META, subtitles={"en": VTT})

    class Unconfigured(FakeLLM):
        async def structure_notes(self, *, title, transcript_text, language):
            from mynote.domain import NoteGenerationError

            raise NoteGenerationError("No LLM API key configured.")

    job, _ = await _run(FakeIngestor(video), Unconfigured(available=False))
    assert job.status is JobStatus.FAILED
    assert "api key" in (job.error or "").lower()


@pytest.mark.asyncio
async def test_stt_fills_in_when_subtitles_missing():
    from mynote.domain import Transcript, TranscriptSegment

    class FakeTranscriber:
        async def transcribe(self, video: Video) -> Transcript:
            return Transcript(
                segments=(TranscriptSegment(text="Spoken content.", start=0.0, end=2.0),),
                language="en",
                source="stt:whisper",
            )

    llm = FakeLLM()
    jobs = InMemoryJobStore()
    notes = InMemoryNoteRepository()
    use_case = GenerateNotesFromVideo(
        ingestor=FakeIngestor(Video(metadata=META, subtitles={})),
        llm=llm,
        note_repository=notes,
        job_store=jobs,
        transcriber=FakeTranscriber(),
    )
    job = await use_case.create_job("https://youtube.com/watch?v=abc")
    await use_case.run(job)

    assert job.status is JobStatus.COMPLETED
    assert "Spoken content." in (llm.seen_transcript or "")


@pytest.mark.asyncio
async def test_visuals_enrich_note_when_extractor_present():
    from mynote.domain import ImageBlock, Keyframe

    class FakeExtractor:
        async def extract(self, video: Video):
            return [Keyframe(timestamp=1.0, image="data:image/jpeg;base64,AAA")]

    llm = FakeLLM()  # emits an "Overview" heading + a paragraph
    jobs = InMemoryJobStore()
    notes = InMemoryNoteRepository()
    use_case = GenerateNotesFromVideo(
        ingestor=FakeIngestor(Video(metadata=META, subtitles={"en": VTT})),
        llm=llm,
        note_repository=notes,
        job_store=jobs,
        frame_extractor=FakeExtractor(),
    )
    job = await use_case.create_job("https://youtube.com/watch?v=abc")
    await use_case.run(job)

    note = await notes.get(job.note_id)
    assert note is not None
    assert any(isinstance(b, ImageBlock) for b in note.blocks)


@pytest.mark.asyncio
async def test_visual_failure_does_not_fail_note():
    class BrokenExtractor:
        async def extract(self, video: Video):
            raise RuntimeError("gpu exploded")

    jobs = InMemoryJobStore()
    notes = InMemoryNoteRepository()
    use_case = GenerateNotesFromVideo(
        ingestor=FakeIngestor(Video(metadata=META, subtitles={"en": VTT})),
        llm=FakeLLM(),
        note_repository=notes,
        job_store=jobs,
        frame_extractor=BrokenExtractor(),
    )
    job = await use_case.create_job("https://youtube.com/watch?v=abc")
    await use_case.run(job)

    assert job.status is JobStatus.COMPLETED  # visuals are best-effort
