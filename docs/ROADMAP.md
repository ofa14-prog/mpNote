# Roadmap

myNote is built in milestones. Each one is independently useful and keeps the
architecture ready for the next.

## Milestone 1 — Working vertical slice ✅ (current)

- Monorepo, Docker-first stack (web + worker + redis).
- YouTube ingest (metadata + subtitles), subtitle-first transcript.
- Provider-abstracted LLM note structuring (OpenRouter default; NVIDIA / OpenAI).
- Anti-hallucination, order-preserving note generation.
- Premium design system, note rendering, automatic TOC.
- Exports: Markdown, HTML, PDF, JSON.
- OSS scaffolding + CI.

## Milestone 2 — Speech-to-text ✅

- Whisper-based transcription (faster-whisper) behind the `Transcriber` port.
- Opt-in via `ENABLE_STT`; audio downloaded with yt-dlp, VAD filtering, segment
  timestamps. Missing subtitles now transcribe instead of stopping at `needs_stt`.
- Follow-ups: word-level timestamps, technical-term correction, speaker diarization.

## Milestone 3 — Visual understanding ✅

- OpenCV frame extraction with quality filtering: Laplacian-variance sharpness
  drops blurry/transition frames; perceptual-hash dedup collapses repeated slides.
- Each kept frame is placed beside the note text it illustrates, matched by
  transcript timestamp + lexical overlap. Opt-in via `ENABLE_VISUALS`.
- Follow-ups: a vision model to classify *semantic* frame types (code vs. chart
  vs. talking head) and richer, model-driven frame↔paragraph matching.

## Milestone 4 — Search & organization ✅

- Keyword search across all notes with snippets, plus optional semantic/hybrid
  search via an `Embedder` port (opt-in `ENABLE_SEMANTIC_SEARCH`). Web search page
  with a debounced, shareable search bar.
- Collections (projects) to group notes, and version history that tracks every
  note generated from the same source video.
- Internal linking ✅ — "Related notes" on each note page (reuses search ranking).
- Still to come: a persistent vector index (search currently embeds candidates
  per query) for large libraries.

## Milestone 5 — More providers & exports ◑

- Exports ✅ — Word (.docx), plain text, Obsidian and Notion-compatible Markdown
  added alongside Markdown / HTML / PDF / JSON.
- Providers: yt-dlp already handles many sources (Vimeo, Dailymotion, direct
  MP4/M3U8, …) via the generic ingestor. Still to add: first-class local upload
  and per-provider polish.

## Later

- Flashcards & quizzes ✅ (AI study aids from a note). Still: mind maps, knowledge graphs.
- Multilingual notebooks ✅ (translate a note into another language as a version).
- Speaker diarization (needs a diarization model + tokens).
- Collaborative editing, plugin architecture, public REST API and SDKs (the REST
  API is already available and self-documented at `/docs`).
- Live transcription and podcast processing.
