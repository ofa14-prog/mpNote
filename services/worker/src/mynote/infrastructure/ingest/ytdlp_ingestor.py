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

# Subtitle formats our parser understands, in order of preference. We only
# accept these so we never pick a track we can't turn into text.
_SUB_FORMATS = ("vtt", "srt")
_MAX_SUB_LANGS = 6
# Some providers (notably YouTube) serve subtitle URLs behind a redirect and
# behave better with a browser-like User-Agent.
_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)


class YtDlpIngestor:
    """Adapter over yt-dlp implementing the ``VideoIngestor`` port."""

    def __init__(self, http_client: httpx.AsyncClient | None = None) -> None:
        # follow_redirects is essential: subtitle track URLs frequently 302, and
        # without it httpx returns an empty body, leaving the video with no
        # transcript and forcing a needless "needs STT" result.
        self._http = http_client or httpx.AsyncClient(
            timeout=30.0, follow_redirects=True, headers={"User-Agent": _UA}
        )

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
        """Download the single best subtitle track for the video's language.

        Crucially, this prefers the video's ORIGINAL language (then English, then
        anything), rather than whichever languages happen to come first — auto
        captions often list dozens of translated tracks, and picking arbitrarily
        would produce notes in the wrong language.
        """
        manual = info.get("subtitles") or {}
        automatic = info.get("automatic_captions") or {}
        video_lang = info.get("language")

        candidates = self._rank_candidates(manual, automatic, video_lang)
        # Try candidates in priority order; keep the first that yields real text.
        for lang, track in candidates[:_MAX_SUB_LANGS]:
            text = await self._download_track(track)
            if text and text.strip():
                logger.info("Using '%s' subtitle track", lang)
                return {lang: text}
        return {}

    def _rank_candidates(
        self,
        manual: dict[str, Any],
        automatic: dict[str, Any],
        video_lang: str | None,
    ) -> list[tuple[str, dict[str, Any]]]:
        base_lang = (video_lang or "").split("-")[0].lower()

        def priority(lang: str, is_manual: bool) -> tuple[int, int, str]:
            base = lang.split("-")[0].lower()
            if base_lang and base == base_lang:
                lang_rank = 0
            elif base == "en":
                lang_rank = 1
            else:
                lang_rank = 2
            return (0 if is_manual else 1, lang_rank, lang)

        entries: list[tuple[tuple[int, int, str], str, dict[str, Any]]] = []
        for source, is_manual in ((manual, True), (automatic, False)):
            for lang, tracks in source.items():
                track = self._best_track(tracks)
                if track:
                    entries.append((priority(lang, is_manual), lang, track))
        entries.sort(key=lambda e: e[0])
        return [(lang, track) for _, lang, track in entries]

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
