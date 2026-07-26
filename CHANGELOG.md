# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project adheres
to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- Subtitles are now retrieved reliably: the HTTP client follows redirects (subtitle
  track URLs frequently 302, which previously returned an empty body and forced a
  spurious "needs STT" result). The ingestor also now selects the video's original
  language (then English) instead of an arbitrary track, so notes come out in the
  correct language. Clearer message when a video genuinely has no captions.

### Added

- Export formats (Milestone 5): added Word (`.docx`, via python-docx), plain text,
  Obsidian Markdown (admonition callouts) and Notion-compatible Markdown, alongside
  the existing Markdown / HTML / PDF / JSON. The note page export menu offers all of them.
- Study aids: AI-generated flashcards and multiple-choice quizzes from a note,
  strictly faithful to its content. New `StudyAidService` over the LLM port, a
  generic `LLMProvider.generate`, endpoints `GET /notes/{id}/flashcards` and
  `/quiz`, and a `/notes/{id}/study` page with flip cards and an interactive quiz.
- Multilingual notes: `TranslateNoteService` re-renders a note into another
  language, preserving structure and staying faithful, saving the result as a new
  note in the same source lineage (so it appears under Versions). Endpoint
  `POST /notes/{id}/translate` and a "Translate" language picker on the note page.
- Internal linking: "Related notes" on each note page via `GET /notes/{id}/related`
  (reuses the search ranking, excluding the note itself). Provider-neutral URL copy.

- Speech-to-text (Milestone 2): optional Whisper transcription via faster-whisper
  behind the existing `Transcriber` port, enabled with `ENABLE_STT`. Videos
  without subtitles are now transcribed from audio instead of stopping at
  `needs_stt`. Worker image builds STT support with `--build-arg INSTALL_STT=true`.
- Visual keyframes (Milestone 3): optional `FrameExtractor` port with an OpenCV
  adapter that samples video frames, drops blurry/duplicate ones (Laplacian
  sharpness + perceptual-hash dedup), and places the clearest frames beside the
  note text they illustrate (transcript-timestamp + lexical matching). Enabled
  with `ENABLE_VISUALS`; worker image builds it with `--build-arg INSTALL_VISUALS=true`.
  Frames are embedded as self-contained JPEG data URIs.
- Search (Milestone 4): keyword search across all notes (title + block text) with
  length-normalized ranking and snippets, exposed at `GET /search`. Optional
  semantic/hybrid search blends embedding cosine similarity via a new `Embedder`
  port (OpenAI-compatible adapter), enabled with `ENABLE_SEMANTIC_SEARCH`. New web
  search page (`/search`) with a debounced, shareable search bar.
- Organization (Milestone 4): collections (projects) to group notes — `Collection`
  domain model, `CollectionStore` port (in-memory + Redis), `CollectionService`,
  and `/collections` CRUD + membership endpoints. Version history via a
  `VersionIndex` port that tracks every note generated from the same source video;
  `GET /notes/{id}/versions` lists them. New web pages: `/collections`,
  `/collections/{id}`, plus "Add to collection" and a versions list on the note page.
- `/health` now reports `stt_enabled`, `visuals_enabled` and `semantic_search_enabled`.

## [0.1.0] - 2026-07-24

### Added

- Initial working vertical slice (Milestone 1).
- Hybrid monorepo: Next.js web app + FastAPI worker.
- Video ingest via `yt-dlp` (metadata + subtitles), subtitle-first transcript.
- Provider-abstracted LLM note structuring over any OpenAI-compatible API
  (OpenRouter default; NVIDIA and OpenAI supported).
- Anti-hallucination note generation preserving source order.
- Note rendering with a reusable design system (light/dark, 45px radius).
- Exports: Markdown, HTML, PDF, JSON.
- Docker Compose stack (web, worker, redis) with health checks.
- OSS scaffolding: license, contributing, security policy, CI, issue/PR templates.

[Unreleased]: https://github.com/ofa14-prog/mpnote/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/ofa14-prog/mpnote/releases/tag/v0.1.0
