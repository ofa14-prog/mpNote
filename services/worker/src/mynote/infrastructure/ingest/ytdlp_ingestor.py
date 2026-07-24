"""Video ingest via ``yt-dlp``.

Extracts provider-agnostic metadata and, crucially, the raw subtitle payloads
(manual captions preferred over auto-generated). No media is downloaded.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx

from mynote.domain import Chapter, Video, VideoIngestError, VideoMetadata

logger = logging.getLogger(__name__)

# Subtitle formats we can parse, in order of preference.
_SUB_FORMATS = ("vtt", "srt", "ttml", "srv3", "srv1")
_MAX_SUB_LANGS = 6


class YtDlpIngestor:
    """Adapter over yt-dlp implementing the ``VideoIngestor`` port."""

    def __init__(self, http_client: httpx.AsyncClient | None = None) -> None:
        self._http = http_client or httpx.AsyncClient(timeout=30.0)

    def supports(self, url: str) -> bool:
        return url.startswith("http://") or url.startswith("https://")

    async def ingest(self, url: str) -> Video:
        info = await asyncio.to_thread(self._extract_info, url)
        metadata = self._build_metadata(url, info)
        subtitles = await self._collect_subtitles(info)
        logger.info(
            "Ingested %s (%s) with %d subtitle track(s)",
            metadata.video_id,
            metadata.provider,
            len(subtitles),
        )
        return Video(metadata=metadata, subtitles=subtitles)

    # -- internals -------------------------------------------------------

    def _extract_info(self, url: str) -> dict[str, Any]:
        # Imported lazily so importing this module never triggers yt-dlp's own
        # heavy import chain unless ingest is actually used.
        from yt_dlp import YoutubeDL
        from yt_dlp.utils import DownloadError

        opts = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
            "writesubtitles": True,
            "writeautomaticsub": True,
            "noplaylist": True,
        }
        try:
            with YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
        except DownloadError as exc:
            raise VideoIngestError(f"Could not fetch video: {exc}") from exc
        except Exception as exc:  # noqa: BLE001
            raise VideoIngestError(f"Ingest failed: {exc}") from exc
        if not isinstance(info, dict):
            raise VideoIngestError("yt-dlp returned no metadata for this URL.")
        return info

    def _build_metadata(self, url: str, info: dict[str, Any]) -> VideoMetadata:
        chapters = tuple(
            Chapter(
                title=str(ch.get("title", "")),
                start=float(ch.get("start_time", 0.0)),
                end=float(ch["end_time"]) if ch.get("end_time") is not None else None,
            )
            for ch in (info.get("chapters") or [])
            if isinstance(ch, dict)
        )
        duration = info.get("duration")
        return VideoMetadata(
            source_url=url,
            provider=str(info.get("extractor_key") or info.get("extractor") or "generic"),
            video_id=str(info.get("id") or ""),
            title=str(info.get("title") or "Untitled video"),
            author=info.get("uploader") or info.get("channel"),
            duration=float(duration) if duration is not None else None,
            language=info.get("language"),
            thumbnail=info.get("thumbnail"),
            chapters=chapters,
        )

    async def _collect_subtitles(self, info: dict[str, Any]) -> dict[str, str]:
        manual = info.get("subtitles") or {}
        automatic = info.get("automatic_captions") or {}

        # Prefer manual captions; fill remaining languages from auto captions.
        chosen: dict[str, dict[str, Any]] = {}
        for lang, tracks in manual.items():
            fmt = self._best_track(tracks)
            if fmt:
                chosen[lang] = fmt
        for lang, tracks in automatic.items():
            if lang in chosen or len(chosen) >= _MAX_SUB_LANGS:
                continue
            fmt = self._best_track(tracks)
            if fmt:
                chosen[lang] = fmt

        results: dict[str, str] = {}
        for lang, track in list(chosen.items())[:_MAX_SUB_LANGS]:
            text = await self._download_track(track)
            if text:
                results[lang] = text
        return results

    @staticmethod
    def _best_track(tracks: Any) -> dict[str, Any] | None:
        if not isinstance(tracks, list):
            return None
        by_ext = {t.get("ext"): t for t in tracks if isinstance(t, dict) and t.get("url")}
        for ext in _SUB_FORMATS:
            if ext in by_ext:
                return by_ext[ext]
        return next(iter(by_ext.values()), None)

    async def _download_track(self, track: dict[str, Any]) -> str | None:
        url = track.get("url")
        if not url:
            return None
        try:
            resp = await self._http.get(url)
            resp.raise_for_status()
            return resp.text
        except httpx.HTTPError as exc:
            logger.warning("Failed to download subtitle track: %s", exc)
            return None

    async def aclose(self) -> None:
        await self._http.aclose()
