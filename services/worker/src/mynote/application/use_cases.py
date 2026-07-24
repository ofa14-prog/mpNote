"""Application use cases — the orchestration heart of the worker."""

from __future__ import annotations

import logging
import uuid

from mynote.application.note_factory import note_from_llm_document
from mynote.application.ports import (
    JobStore,
    LLMProvider,
    NoteRepository,
    Transcriber,
    VideoIngestor,
)
from mynote.application.subtitles import transcript_from_subtitles
from mynote.domain import (
    DomainError,
    Job,
    JobStatus,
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
    ) -> None:
        self._ingestor = ingestor
        self._llm = llm
        self._notes = note_repository
        self._jobs = job_store
        self._transcriber = transcriber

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
            await self._notes.save(note)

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
            "No subtitles were available for this video and speech-to-text is not "
            "enabled yet. STT is planned for a future release."
        )
