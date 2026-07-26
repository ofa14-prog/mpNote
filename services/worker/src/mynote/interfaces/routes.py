"""HTTP routes. Thin controllers that delegate to the use case / repositories."""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, Response

from mynote.application.collections import CollectionNotFoundError, NoteNotFoundError
from mynote.application.versions import lineage_key
from mynote.domain import NoteGenerationError
from mynote.infrastructure.export import EXPORT_EXTENSIONS, EXPORT_MEDIA_TYPES, export_note
from mynote.interfaces.container import Container
from mynote.interfaces.schemas import (
    AddNoteRequest,
    CollectionResponse,
    CollectionSummary,
    CreateCollectionRequest,
    CreateJobRequest,
    FlashCardResponse,
    HealthResponse,
    JobResponse,
    NoteResponse,
    NoteSummary,
    QuizQuestionResponse,
    SearchHitResponse,
    TranslateRequest,
)

router = APIRouter()


def get_container(request: Request) -> Container:
    return request.app.state.container


@router.get("/health", response_model=HealthResponse, tags=["system"])
async def health(container: Container = Depends(get_container)) -> HealthResponse:
    return HealthResponse(
        status="ok",
        llm_provider=container.settings.llm_provider,
        llm_configured=container.llm.available,
        stt_enabled=container.settings.enable_stt,
        visuals_enabled=container.settings.enable_visuals,
        semantic_search_enabled=container.settings.enable_semantic_search,
    )


@router.post("/jobs", response_model=JobResponse, status_code=202, tags=["jobs"])
async def create_job(
    payload: CreateJobRequest,
    background: BackgroundTasks,
    container: Container = Depends(get_container),
) -> JobResponse:
    if not container.ingestor.supports(payload.url):
        raise HTTPException(status_code=422, detail="Unsupported or malformed URL.")
    job = await container.use_case.create_job(payload.url)
    background.add_task(container.use_case.run, job)
    return JobResponse.from_domain(job)


@router.get("/jobs/{job_id}", response_model=JobResponse, tags=["jobs"])
async def get_job(job_id: str, container: Container = Depends(get_container)) -> JobResponse:
    job = await container.jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    return JobResponse.from_domain(job)


@router.get("/notes", response_model=list[NoteSummary], tags=["notes"])
async def list_notes(
    limit: int = Query(default=20, ge=1, le=100),
    container: Container = Depends(get_container),
) -> list[NoteSummary]:
    notes = await container.notes.list_recent(limit)
    return [NoteSummary.from_domain(n) for n in notes]


@router.get("/search", response_model=list[SearchHitResponse], tags=["search"])
async def search(
    q: str = Query(..., min_length=1, description="Search query."),
    limit: int = Query(default=10, ge=1, le=50),
    container: Container = Depends(get_container),
) -> list[SearchHitResponse]:
    hits = await container.search.search(q, limit=limit)
    return [
        SearchHitResponse(
            note_id=h.note_id,
            title=h.title,
            provider=h.provider,
            score=h.score,
            snippet=h.snippet,
        )
        for h in hits
    ]


@router.get("/notes/{note_id}", response_model=NoteResponse, tags=["notes"])
async def get_note(note_id: str, container: Container = Depends(get_container)) -> NoteResponse:
    note = await container.notes.get(note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found.")
    return NoteResponse.from_domain(note)


@router.get("/notes/{note_id}/export", tags=["notes"])
async def export(
    note_id: str,
    format: str = Query(default="md", pattern="^(md|html|json|pdf|txt|obsidian|notion|docx)$"),
    container: Container = Depends(get_container),
) -> Response:
    note = await container.notes.get(note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found.")
    try:
        data = export_note(note, format)
    except RuntimeError as exc:  # e.g. PDF extra not installed
        raise HTTPException(status_code=501, detail=str(exc)) from exc

    safe_title = "".join(c if c.isalnum() or c in "-_" else "-" for c in note.title)[:60]
    filename = f"{safe_title or 'note'}.{EXPORT_EXTENSIONS[format]}"
    return Response(
        content=data,
        media_type=EXPORT_MEDIA_TYPES[format],
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/notes/{note_id}/versions", response_model=list[NoteSummary], tags=["notes"])
async def note_versions(
    note_id: str, container: Container = Depends(get_container)
) -> list[NoteSummary]:
    note = await container.notes.get(note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found.")
    version_ids = await container.versions.versions(lineage_key(note.source))
    summaries: list[NoteSummary] = []
    for vid in version_ids:
        versioned = await container.notes.get(vid)
        if versioned is not None:
            summaries.append(NoteSummary.from_domain(versioned))
    return summaries


# --- Study aids -----------------------------------------------------------


@router.get("/notes/{note_id}/flashcards", response_model=list[FlashCardResponse], tags=["study"])
async def flashcards(
    note_id: str, container: Container = Depends(get_container)
) -> list[FlashCardResponse]:
    note = await container.notes.get(note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found.")
    try:
        cards = await container.study.flashcards(note)
    except NoteGenerationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return [FlashCardResponse(front=c.front, back=c.back) for c in cards]


@router.get("/notes/{note_id}/quiz", response_model=list[QuizQuestionResponse], tags=["study"])
async def quiz(
    note_id: str, container: Container = Depends(get_container)
) -> list[QuizQuestionResponse]:
    note = await container.notes.get(note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found.")
    try:
        questions = await container.study.quiz(note)
    except NoteGenerationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return [
        QuizQuestionResponse(
            question=q.question,
            options=list(q.options),
            answer_index=q.answer_index,
            explanation=q.explanation,
        )
        for q in questions
    ]


@router.get("/notes/{note_id}/related", response_model=list[SearchHitResponse], tags=["notes"])
async def related_notes(
    note_id: str,
    limit: int = Query(default=5, ge=1, le=20),
    container: Container = Depends(get_container),
) -> list[SearchHitResponse]:
    hits = await container.search.related(note_id, limit=limit)
    return [
        SearchHitResponse(
            note_id=h.note_id,
            title=h.title,
            provider=h.provider,
            score=h.score,
            snippet=h.snippet,
        )
        for h in hits
    ]


@router.post("/notes/{note_id}/translate", response_model=NoteResponse, tags=["notes"])
async def translate_note(
    note_id: str,
    payload: TranslateRequest,
    container: Container = Depends(get_container),
) -> NoteResponse:
    note = await container.notes.get(note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found.")
    try:
        translated = await container.translate.translate(note, payload.language)
    except NoteGenerationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return NoteResponse.from_domain(translated)


# --- Collections ----------------------------------------------------------


@router.post(
    "/collections", response_model=CollectionSummary, status_code=201, tags=["collections"]
)
async def create_collection(
    payload: CreateCollectionRequest, container: Container = Depends(get_container)
) -> CollectionSummary:
    collection = await container.collections.create(payload.name)
    return CollectionSummary.from_domain(collection)


@router.get("/collections", response_model=list[CollectionSummary], tags=["collections"])
async def list_collections(
    container: Container = Depends(get_container),
) -> list[CollectionSummary]:
    return [CollectionSummary.from_domain(c) for c in await container.collections.list()]


@router.get("/collections/{collection_id}", response_model=CollectionResponse, tags=["collections"])
async def get_collection(
    collection_id: str, container: Container = Depends(get_container)
) -> CollectionResponse:
    collection = await container.collections.get(collection_id)
    if collection is None:
        raise HTTPException(status_code=404, detail="Collection not found.")
    notes = []
    for note_id in collection.note_ids:
        note = await container.notes.get(note_id)
        if note is not None:
            notes.append(note)
    return CollectionResponse.build(collection, notes)


@router.delete("/collections/{collection_id}", status_code=204, tags=["collections"])
async def delete_collection(
    collection_id: str, container: Container = Depends(get_container)
) -> Response:
    await container.collections.delete(collection_id)
    return Response(status_code=204)


@router.post(
    "/collections/{collection_id}/notes", response_model=CollectionResponse, tags=["collections"]
)
async def add_note_to_collection(
    collection_id: str,
    payload: AddNoteRequest,
    container: Container = Depends(get_container),
) -> CollectionResponse:
    try:
        await container.collections.add_note(collection_id, payload.note_id)
    except CollectionNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Collection not found.") from exc
    except NoteNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Note not found.") from exc
    return await get_collection(collection_id, container)


@router.delete(
    "/collections/{collection_id}/notes/{note_id}",
    response_model=CollectionResponse,
    tags=["collections"],
)
async def remove_note_from_collection(
    collection_id: str,
    note_id: str,
    container: Container = Depends(get_container),
) -> CollectionResponse:
    try:
        await container.collections.remove_note(collection_id, note_id)
    except CollectionNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Collection not found.") from exc
    return await get_collection(collection_id, container)
