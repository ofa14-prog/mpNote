"""HTTP routes. Thin controllers that delegate to the use case / repositories."""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, Response

from mynote.infrastructure.export import EXPORT_MEDIA_TYPES, export_note
from mynote.interfaces.container import Container
from mynote.interfaces.schemas import (
    CreateJobRequest,
    HealthResponse,
    JobResponse,
    NoteResponse,
    NoteSummary,
    SearchHitResponse,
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
    format: str = Query(default="md", pattern="^(md|html|json|pdf)$"),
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
    filename = f"{safe_title or 'note'}.{format}"
    return Response(
        content=data,
        media_type=EXPORT_MEDIA_TYPES[format],
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
