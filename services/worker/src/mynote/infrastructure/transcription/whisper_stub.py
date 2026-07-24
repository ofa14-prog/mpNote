"""Placeholder speech-to-text transcriber (Milestone 2).

This class exists so the ``Transcriber`` port has a concrete home and the wiring
is ready. It is intentionally NOT registered by default; when subtitles are
missing the pipeline reports ``needs_stt`` instead. Implementing ``transcribe``
(e.g. with faster-whisper) is the only change needed to enable STT.
"""

from __future__ import annotations

from mynote.domain import Transcript, TranscriptUnavailableError, Video


class WhisperTranscriber:
    """Not yet implemented — download audio and run Whisper here in Milestone 2."""

    async def transcribe(self, video: Video) -> Transcript:  # noqa: ARG002
        raise TranscriptUnavailableError(
            "Speech-to-text is not implemented yet (planned for Milestone 2)."
        )
