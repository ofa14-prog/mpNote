"""Keyframe extraction with OpenCV (Milestone 3).

Downloads the video at a modest resolution, samples frames at a fixed interval,
reduces each to sharpness + perceptual-hash metrics, then defers *which* frames
to keep to the pure policy in ``application.visuals``. Chosen frames are encoded
as self-contained JPEG data URIs.

Heavy and opt-in (``ENABLE_VISUALS``): OpenCV/numpy are imported lazily and the
video is only downloaded when this adapter runs.
"""

from __future__ import annotations

import base64
import logging
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING, Any

from mynote.application.visuals import FrameCandidate, select_keyframes
from mynote.domain import Keyframe, Video

if TYPE_CHECKING:
    import numpy as np

logger = logging.getLogger(__name__)

_ENCODE_WIDTH = 640  # downscale stored frames to keep notes light


class OpenCVFrameExtractor:
    """Implements the ``FrameExtractor`` port using OpenCV."""

    def __init__(
        self,
        *,
        sample_interval: float = 4.0,
        max_frames: int = 8,
        min_sharpness: float = 100.0,
        phash_distance: int = 6,
        max_resolution: int = 480,
    ) -> None:
        self._sample_interval = sample_interval
        self._max_frames = max_frames
        self._min_sharpness = min_sharpness
        self._phash_distance = phash_distance
        self._max_resolution = max_resolution

    async def extract(self, video: Video) -> list[Keyframe]:
        import asyncio

        return await asyncio.to_thread(self._extract_sync, video)

    # -- internals (run in a worker thread) ------------------------------

    def _extract_sync(self, video: Video) -> list[Keyframe]:
        import cv2

        path = _download_video(video.metadata.source_url, self._max_resolution)
        try:
            candidates, frames = self._sample(cv2, path)
        finally:
            _cleanup(path)

        if not candidates:
            return []

        chosen = select_keyframes(
            candidates,
            min_sharpness=self._min_sharpness,
            max_frames=self._max_frames,
            phash_distance=self._phash_distance,
        )
        keyframes: list[Keyframe] = []
        for cand in chosen:
            frame = frames.get(cand.timestamp)
            if frame is None:
                continue
            keyframes.append(Keyframe(timestamp=cand.timestamp, image=_encode(cv2, frame)))
        return keyframes

    def _sample(self, cv2: Any, path: Path) -> tuple[list[FrameCandidate], dict[float, Any]]:
        cap = cv2.VideoCapture(str(path))
        candidates: list[FrameCandidate] = []
        frames: dict[float, Any] = {}
        try:
            duration = self._duration(cap)
            t = 0.0
            while t <= duration:
                cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000.0)
                ok, frame = cap.read()
                if not ok or frame is None:
                    break
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                candidates.append(
                    FrameCandidate(
                        timestamp=round(t, 2),
                        sharpness=float(cv2.Laplacian(gray, cv2.CV_64F).var()),
                        phash=_average_hash(cv2, gray),
                    )
                )
                frames[round(t, 2)] = frame
                t += self._sample_interval
        finally:
            cap.release()
        return candidates, frames

    @staticmethod
    def _duration(cap: Any) -> float:
        import cv2

        fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
        count = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0
        return (count / fps) if fps > 0 else 0.0


def _average_hash(cv2: Any, gray: np.ndarray) -> int:
    small = cv2.resize(gray, (8, 8), interpolation=cv2.INTER_AREA)
    avg = small.mean()
    bits = (small >= avg).flatten()
    value = 0
    for bit in bits:
        value = (value << 1) | int(bit)
    return value


def _encode(cv2: Any, frame: np.ndarray) -> str:
    h, w = frame.shape[:2]
    if w > _ENCODE_WIDTH:
        scale = _ENCODE_WIDTH / w
        frame = cv2.resize(frame, (_ENCODE_WIDTH, int(h * scale)), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
    if not ok:
        raise RuntimeError("Failed to encode keyframe.")
    return "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode("ascii")


def _download_video(url: str, max_resolution: int) -> Path:
    from yt_dlp import YoutubeDL
    from yt_dlp.utils import DownloadError

    tmp_dir = Path(tempfile.mkdtemp(prefix="mynote-visual-"))
    opts = {
        "quiet": True,
        "no_warnings": True,
        "format": f"best[height<={max_resolution}]/best",
        "outtmpl": str(tmp_dir / "video.%(ext)s"),
        "noplaylist": True,
    }
    try:
        with YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            path = Path(ydl.prepare_filename(info))
    except DownloadError as exc:
        raise RuntimeError(f"Could not download video for frame extraction: {exc}") from exc
    if not path.exists():
        candidates = list(tmp_dir.iterdir())
        if not candidates:
            raise RuntimeError("Video download produced no file.")
        path = candidates[0]
    return path


def _cleanup(path: Path) -> None:
    try:
        path.unlink(missing_ok=True)
        path.parent.rmdir()
    except OSError:
        logger.debug("Could not clean up temp video at %s", path)
