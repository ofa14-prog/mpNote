"""Composition root: wires ports to concrete adapters based on configuration.

This is the ONLY place that decides which implementation of each port is used,
keeping the rest of the code dependency-inversion clean.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from mynote.application.collections import CollectionService
from mynote.application.ports import (
    CollectionStore,
    Embedder,
    FrameExtractor,
    JobStore,
    LLMProvider,
    NoteRepository,
    Transcriber,
    VersionIndex,
    VideoIngestor,
)
from mynote.application.search import SearchService
from mynote.application.study import StudyAidService
from mynote.application.translation import TranslateNoteService
from mynote.application.use_cases import GenerateNotesFromVideo
from mynote.config import Settings
from mynote.infrastructure.embeddings import OpenAICompatibleEmbedder
from mynote.infrastructure.ingest import YtDlpIngestor
from mynote.infrastructure.llm import OpenAICompatibleLLM
from mynote.infrastructure.persistence import (
    InMemoryCollectionStore,
    InMemoryJobStore,
    InMemoryNoteRepository,
    InMemoryVersionIndex,
    RedisCollectionStore,
    RedisJobStore,
    RedisNoteRepository,
    RedisVersionIndex,
)
from mynote.infrastructure.persistence.redis_store import create_redis_client
from mynote.infrastructure.transcription import WhisperTranscriber
from mynote.infrastructure.visual import OpenCVFrameExtractor

logger = logging.getLogger(__name__)


@dataclass
class Container:
    settings: Settings
    ingestor: VideoIngestor
    llm: LLMProvider
    notes: NoteRepository
    jobs: JobStore
    use_case: GenerateNotesFromVideo
    search: SearchService
    study: StudyAidService
    translate: TranslateNoteService
    collections: CollectionService
    versions: VersionIndex
    _closers: list[object]

    async def aclose(self) -> None:
        for closer in self._closers:
            aclose = getattr(closer, "aclose", None)
            if aclose is not None:
                await aclose()
            close = getattr(closer, "close", None)
            if close is not None and aclose is None:
                await close()


def build_container(settings: Settings) -> Container:
    ingestor = YtDlpIngestor()
    llm = OpenAICompatibleLLM(
        base_url=settings.resolved_base_url,
        api_key=settings.resolved_api_key,
        model=settings.llm_model,
    )

    closers: list[object] = [ingestor, llm]

    collection_store: CollectionStore
    versions: VersionIndex
    if settings.redis_url:
        client = create_redis_client(settings.redis_url)
        notes: NoteRepository = RedisNoteRepository(client)
        jobs: JobStore = RedisJobStore(client)
        collection_store = RedisCollectionStore(client)
        versions = RedisVersionIndex(client)
        closers.append(client)
        logger.info("Persistence: Redis (%s)", settings.redis_url)
    else:
        notes = InMemoryNoteRepository()
        jobs = InMemoryJobStore()
        collection_store = InMemoryCollectionStore()
        versions = InMemoryVersionIndex()
        logger.info("Persistence: in-memory (set REDIS_URL for shared storage)")

    # Speech-to-text is opt-in. When disabled, missing subtitles => needs_stt.
    transcriber: Transcriber | None = None
    if settings.enable_stt:
        transcriber = WhisperTranscriber(
            model_size=settings.whisper_model,
            device=settings.whisper_device,
            compute_type=settings.whisper_compute_type,
        )
        logger.info("Speech-to-text: enabled (Whisper '%s')", settings.whisper_model)
    else:
        logger.info("Speech-to-text: disabled (set ENABLE_STT=true to enable)")

    # Visual keyframe extraction is opt-in too.
    frame_extractor: FrameExtractor | None = None
    if settings.enable_visuals:
        frame_extractor = OpenCVFrameExtractor(
            sample_interval=settings.visuals_sample_interval,
            max_frames=settings.visuals_max_frames,
            min_sharpness=settings.visuals_min_sharpness,
            max_resolution=settings.visuals_max_resolution,
        )
        logger.info("Visual keyframes: enabled (every %.0fs)", settings.visuals_sample_interval)
    else:
        logger.info("Visual keyframes: disabled (set ENABLE_VISUALS=true to enable)")

    use_case = GenerateNotesFromVideo(
        ingestor=ingestor,
        llm=llm,
        note_repository=notes,
        job_store=jobs,
        transcriber=transcriber,
        frame_extractor=frame_extractor,
        version_index=versions,
    )

    # Semantic search is opt-in; keyword search always works.
    embedder: Embedder | None = None
    if settings.enable_semantic_search:
        embedder = OpenAICompatibleEmbedder(
            base_url=settings.resolved_base_url,
            api_key=settings.resolved_api_key,
            model=settings.embedding_model,
        )
        closers.append(embedder)
        logger.info("Semantic search: enabled (%s)", settings.embedding_model)
    else:
        logger.info("Semantic search: disabled (keyword only)")

    search = SearchService(notes, embedder)
    study = StudyAidService(llm)
    translate = TranslateNoteService(llm, notes, versions)
    collections = CollectionService(collection_store, notes)

    return Container(
        settings=settings,
        ingestor=ingestor,
        llm=llm,
        notes=notes,
        jobs=jobs,
        use_case=use_case,
        search=search,
        study=study,
        translate=translate,
        collections=collections,
        versions=versions,
        _closers=closers,
    )
