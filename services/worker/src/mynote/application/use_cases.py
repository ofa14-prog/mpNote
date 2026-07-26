"""Application use cases — the orchestration heart of the worker."""

from __future__ import annotations

import logging
import uuid

from mynote.application.note_factory import note_from_llm_document
from mynote.application.ports import (
    FrameExtractor,
    JobStore,
    LLMProvider,
    NoteRepository,
    Transcriber,
    VersionIndex,
    VideoIngestor,
)
from mynote.application.subtitles import transcript_from_subtitles
from mynote.application.versions import lineage_key
from mynote.application.visuals import place_keyframes
from mynote.domain import (
    DomainError,
    Job,
    JobStatus,
    Note,
    Transcript,
    TranscriptUnavailableError,
    Video,
)

logger = logging.getLogger(__name__)


class GenerateNotesFromVideo:
    """Ingest a video, obtain a transcript, and structure it into a note.

    Depends only on ports, so every collaborator is swappable and the whole
    pipeline is testable with fakes.
    """

    def __init__(
        self,
        *,
        ingestor: VideoIngestor,
        llm: LLMProvider,
        note_repository: NoteRepository,
        job_store: JobStore,
        transcriber: Transcriber | None = None,
        frame_extractor: FrameExtractor | None = None,
        version_index: VersionIndex | None = None,
    ) -> None:
        self._ingestor = ingestor
        self._llm = llm
        self._notes = note_repository
        self._jobs = job_store
        self._transcriber = transcriber
        self._frame_extractor = frame_extractor
        self._versions = version_index

    async def create_job(self, url: str) -> Job:
        job = Job(id=uuid.uuid4().hex, url=url)
        await self._jobs.save(job)
        return job

    async def run(self, job: Job) -> None:
        """Execute the pipeline, persisting job status transitions as it goes."""
        try:
            job.advance(JobStatus.INGESTING)
            await self._jobs.save(job)
            video = await self._ingestor.ingest(job.url)
            job.title = video.metadata.title
            await self._jobs.save(job)

            job.advance(JobStatus.TRANSCRIBING)
            await self._jobs.save(job)
            transcript = await self._resolve_transcript(video)

            job.advance(JobStatus.STRUCTURING)
            await self._jobs.save(job)
            note_id = uuid.uuid4().hex
            document = await self._llm.structure_notes(
                title=video.metadata.title,
                transcript_text=transcript.plain_text(),
                language=transcript.language,
            )
            note = note_from_llm_document(
                note_id=note_id,
                document=document,
                source=video.metadata,
                language=transcript.language,
            )
            note = await self._enrich_with_visuals(note, video, transcript)
            await self._notes.save(note)
            if self._versions is not None:
                await self._versions.add(lineage_key(video.metadata), note.id)

            job.complete(note.id, note.title)
            await self._jobs.save(job)
            logger.info("Job %s completed -> note %s", job.id, note.id)

        except TranscriptUnavailableError as exc:
            job.needs_stt(str(exc))
            await self._jobs.save(job)
            logger.info("Job %s needs STT: %s", job.id, exc)
        except DomainError as exc:
            job.fail(str(exc))
            await self._jobs.save(job)
            logger.warning("Job %s failed: %s", job.id, exc)
        except Exception as exc:  # noqa: BLE001 — last-resort guard for the worker
            job.fail(f"Unexpected error: {exc}")
            await self._jobs.save(job)
            logger.exception("Job %s crashed", job.id)

    async def _resolve_transcript(self, video: Video) -> Transcript:
        transcript = transcript_from_subtitles(video.subtitles, video.metadata.language)
        if transcript is not None and not transcript.is_empty:
            return transcript

        if self._transcriber is not None:
            transcript = await self._transcriber.transcribe(video)
            if transcript is not None and not transcript.is_empty:
                return transcript

        raise TranscriptUnavailableError(
            "No subtitles were found for this video. Enable speech-to-text to "
            "transcribe the audio automatically: set ENABLE_STT=true and build the "
            "worker with the STT extra (docker compose: INSTALL_STT=true)."
        )

    async def _enrich_with_visuals(self, note: Note, video: Video, transcript: Transcript) -> Note:
        """Extract meaningful keyframes and place them beside the text they match.

        Best-effort: visual failures never fail the note — the text stands alone.
        """
        if self._frame_extractor is None:
            return note
        try:
            keyframes = await self._frame_extractor.extract(video)
        except Exception as exc:  # noqa: BLE001 — visuals are optional enrichment
            logger.warning("Frame extraction failed for %s: %s", note.id, exc)
            return note
        if not keyframes:
            return note
        logger.info("Placing %d keyframe(s) into note %s", len(keyframes), note.id)
        return place_keyframes(note, keyframes, transcript)
