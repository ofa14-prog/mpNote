"""Job aggregate: tracks a single video-to-notes request through the pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum


class JobStatus(StrEnum):
    PENDING = "pending"
    INGESTING = "ingesting"
    TRANSCRIBING = "transcribing"
    STRUCTURING = "structuring"
    COMPLETED = "completed"
    NEEDS_STT = "needs_stt"
    FAILED = "failed"


# Coarse progress percentages per status, so the UI can show a meaningful bar
# without the pipeline having to report fine-grained progress.
_PROGRESS: dict[JobStatus, int] = {
    JobStatus.PENDING: 0,
    JobStatus.INGESTING: 25,
    JobStatus.TRANSCRIBING: 50,
    JobStatus.STRUCTURING: 75,
    JobStatus.COMPLETED: 100,
    JobStatus.NEEDS_STT: 100,
    JobStatus.FAILED: 100,
}


def _now() -> datetime:
    return datetime.now(UTC)


@dataclass(slots=True)
class Job:
    """Mutable record of pipeline progress for one request."""

    id: str
    url: str
    status: JobStatus = JobStatus.PENDING
    note_id: str | None = None
    title: str | None = None
    error: str | None = None
    created_at: datetime = field(default_factory=_now)
    updated_at: datetime = field(default_factory=_now)

    @property
    def progress(self) -> int:
        return _PROGRESS[self.status]

    @property
    def is_terminal(self) -> bool:
        return self.status in {
            JobStatus.COMPLETED,
            JobStatus.NEEDS_STT,
            JobStatus.FAILED,
        }

    def advance(self, status: JobStatus) -> None:
        self.status = status
        self.updated_at = _now()

    def complete(self, note_id: str, title: str) -> None:
        self.note_id = note_id
        self.title = title
        self.advance(JobStatus.COMPLETED)

    def fail(self, message: str) -> None:
        self.error = message
        self.advance(JobStatus.FAILED)

    def needs_stt(self, message: str) -> None:
        self.error = message
        self.advance(JobStatus.NEEDS_STT)
