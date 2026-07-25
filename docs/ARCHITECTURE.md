# Architecture

myNote is a hybrid monorepo with a clear separation between the presentation
layer (web) and the processing engine (worker).

```
┌──────────────┐        HTTP (BFF)        ┌───────────────────────────┐
│  apps/web    │  ───────────────────▶    │   services/worker         │
│  Next.js 15  │                          │   FastAPI                 │
│  design sys  │  ◀───────────────────    │   Clean Architecture      │
└──────────────┘        JSON              └───────────┬───────────────┘
                                                      │
                                        ┌─────────────┴─────────────┐
                                        │  Redis (jobs + notes)     │
                                        └───────────────────────────┘
```

## Web (`apps/web`)

- Next.js App Router, TypeScript, Tailwind.
- A **design system** under `src/components/ui` — every interactive component uses
  a 45px corner radius, supports light/dark and the full range of states.
- **BFF API routes** under `src/app/api/*` proxy the worker so the browser never
  talks to it directly and the worker URL stays server-side.

## Worker (`services/worker`)

Clean Architecture with strict dependency direction (outer depends on inner):

```
interfaces ──▶ application ──▶ domain
     │              ▲
     └──▶ infrastructure ──┘   (adapters implement application ports)
```

### `domain/`

Pure business model — no framework or I/O imports.

- `Video`, `VideoMetadata`, `Chapter`
- `Transcript`, `TranscriptSegment`
- `Note`, and the block union: heading, paragraph, list, table, code, callout
  (`note` / `warning` / `definition`), image
- `Job`, `JobStatus`

### `application/`

- **Ports** (`ports.py`) — protocols the use cases depend on: `VideoIngestor`,
  `Transcriber`, `LLMProvider`, `FrameExtractor`, `NoteRepository`, `JobStore`.
- **Use cases** (`use_cases.py`) — `GenerateNotesFromVideo` orchestrates ingest →
  transcript → structuring → visual enrichment → persistence, updating job status.
- **Prompts** (`prompts.py`) — the anti-hallucination system prompt and the note
  JSON schema description.
- **Visuals** (`visuals.py`) — pure keyframe *selection* (sharpness threshold,
  perceptual-hash dedup) and *placement* (match each frame to the note section it
  illustrates by transcript timestamp + lexical overlap). No OpenCV here.
- **Search** (`search.py`) — pure keyword scoring/snippets plus a `SearchService`
  that optionally blends embedding cosine similarity (`Embedder` port) with the
  keyword signal.
- **Collections** (`collections.py`) — `CollectionService` manages note groupings
  over a `CollectionStore` port. **Versions** (`versions.py`) — `lineage_key`
  groups notes from the same source video; the use case records each into a
  `VersionIndex` port.

### `infrastructure/`

Swappable adapters, each implementing a port:

- `ingest/YtDlpIngestor` — metadata + subtitles via `yt-dlp`; VTT/SRT parsing.
- `transcription/WhisperTranscriber` — optional faster-whisper STT (opt-in via
  `ENABLE_STT`); downloads audio with yt-dlp and produces a timestamped transcript.
- `visual/OpenCVFrameExtractor` — optional keyframe extraction (opt-in via
  `ENABLE_VISUALS`); downloads the video, samples frames, computes sharpness and
  perceptual hashes, and defers selection to `application/visuals`.
- `llm/OpenAICompatibleLLM` — one client for any OpenAI-compatible endpoint;
  `LLM_PROVIDER` selects base URL / key / model. OpenRouter is the default.
- `embeddings/OpenAICompatibleEmbedder` — optional `/embeddings` client for
  semantic search (opt-in via `ENABLE_SEMANTIC_SEARCH`).
- `persistence/` — Redis and in-memory implementations of `JobStore`,
  `NoteRepository`, `CollectionStore` and `VersionIndex`. In-memory is the default
  for tests.
- `export/` — Markdown, HTML, JSON serializers and a PDF renderer.

### `interfaces/`

FastAPI app, routers, Pydantic schemas and a small DI container (`deps.py`) that
wires ports to concrete adapters based on configuration.

## Processing flow

1. `POST /jobs { url }` creates a `Job` (`pending`) and schedules the pipeline as
   a FastAPI background task.
2. The pipeline runs `GenerateNotesFromVideo`, moving the job through
   `ingesting → transcribing → structuring → completed` (or `needs_stt` / `failed`).
3. The client polls `GET /jobs/{id}`; when `completed`, it fetches
   `GET /notes/{id}` and can `GET /notes/{id}/export?format=…`.

Background tasks are deliberately behind the `JobStore` abstraction so a real
queue (Celery / arq) can replace them without touching the use case.
