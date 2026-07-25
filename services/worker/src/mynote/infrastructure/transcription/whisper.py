"""Speech-to-text transcription with faster-whisper (Milestone 2).

Used when a video has no subtitles. It downloads the audio track with yt-dlp and
runs a Whisper model to produce a timestamped transcript. Both the model and
ffmpeg/PyAV decoding are heavy, so everything is imported lazily and the whole
feature is opt-in via configuration (``ENABLE_STT``).
"""

from __future__ import annotations

import asyncio
import logging
import tempfile
from collections.abc import Iterable
from pathlib import Path
from typing import Protocol

from mynote.domain import Transcript, TranscriptSegment, TranscriptUnavailableError, Video

logger = logging.getLogger(__name__)


class _WhisperSegment(Protocol):
    """The subset of a faster-whisper segment we depend on."""

    start: float
    end: float
    text: str


def build_transcript(segments: Iterable[_WhisperSegment], language: str | None) -> Transcript:
    """Convert raw Whisper segments into a domain :class:`Transcript`.

    Pure and dependency-free so it can be unit-tested without loading a model.
    """
    parsed: list[TranscriptSegment] = []
    for seg in segments:
        text = (seg.text or "").strip()
        if not text:
            continue
        parsed.append(TranscriptSegment(text=text, start=float(seg.start), end=float(seg.end)))
    return Transcript(
        segments=tuple(parsed),
        language=language,
        source="stt:whisper",
    )


class WhisperTranscriber:
    """Implements the ``Transcriber`` port using a Whisper model.

    ``model`` may be injected (e.g. in tests); otherwise it is created lazily the
    first time transcription runs.
    """

    def __init__(
        self,
        *,
        model_size: str = "base",
        device: str = "cpu",
        compute_type: str = "int8",
        model: object | None = None,
    ) -> None:
        self._model_size = model_size
        self._device = device
        self._compute_type = compute_type
        self._model = model

    async def transcribe(self, video: Video) -> Transcript:
        model = self._ensure_model()
        audio_path = await asyncio.to_thread(_download_audio, video.metadata.source_url)
        try:
            segments, language = await asyncio.to_thread(self._run, model, audio_path)
            transcript = build_transcript(segments, language)
        finally:
            _cleanup(audio_path)

        if transcript.is_empty:
            raise TranscriptUnavailableError("Whisper produced no speech from the audio.")
        logger.info(
            "Transcribed %s via Whisper (%d segments)",
            video.metadata.video_id,
            len(transcript.segments),
        )
        return transcript

    # -- internals -------------------------------------------------------

    def _ensure_model(self) -> object:
        if self._model is not None:
            return self._model
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:  # pragma: no cover - depends on optional extra
            raise TranscriptUnavailableError(
                "Speech-to-text is enabled but faster-whisper is not installed. "
                "Install the 'stt' extra: pip install '.[stt]'"
            ) from exc
        logger.info(
            "Loading Whisper model '%s' (%s/%s)", self._model_size, self._device, self._compute_type
        )
        self._model = WhisperModel(
            self._model_size, device=self._device, compute_type=self._compute_type
        )
        return self._model

    @staticmethod
    def _run(model: object, audio_path: Path) -> tuple[list[_WhisperSegment], str | None]:
        # faster-whisper returns a lazy generator plus an info object.
        segments, info = model.transcribe(str(audio_path), vad_filter=True)  # type: ignore[attr-defined]
        language = getattr(info, "language", None)
        return list(segments), language


def _download_audio(url: str) -> Path:
    """Download the best audio track to a temp file and return its path."""
    from yt_dlp import YoutubeDL
    from yt_dlp.utils import DownloadError

    tmp_dir = Path(tempfile.mkdtemp(prefix="mynote-stt-"))
    outtmpl = str(tmp_dir / "audio.%(ext)s")
    opts = {
        "quiet": True,
        "no_warnings": True,
        "format": "bestaudio/best",
        "outtmpl": outtmpl,
        "noplaylist": True,
    }
    try:
        with YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            path = Path(ydl.prepare_filename(info))
    except DownloadError as exc:
        raise TranscriptUnavailableError(
            f"Could not download audio for transcription: {exc}"
        ) from exc
    if not path.exists():
        # prepare_filename may guess the wrong extension; fall back to any file.
        candidates = list(tmp_dir.iterdir())
        if not candidates:
            raise TranscriptUnavailableError("Audio download produced no file.")
        path = candidates[0]
    return path


def _cleanup(audio_path: Path) -> None:
    try:
        audio_path.unlink(missing_ok=True)
        audio_path.parent.rmdir()
    except OSError:
        logger.debug("Could not clean up temp audio at %s", audio_path)
