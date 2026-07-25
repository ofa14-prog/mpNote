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

## Milestone 3 — Visual understanding

- Frame extraction with semantic filtering (slides, diagrams, code, charts).
- Match each meaningful frame to the paragraph it illustrates.

## Milestone 4 — Search & organization

- Keyword, semantic and hybrid search (embeddings).
- Projects, internal linking, version history.

## Milestone 5 — More providers & exports

- Vimeo, Loom, Dailymotion, direct MP4 / M3U8, local upload.
- DOCX, Obsidian, Notion-compatible Markdown, plain text.

## Later

- Speaker diarization, flashcards, quizzes, mind maps, knowledge graphs.
- Collaborative editing, plugin architecture, public REST API and SDKs.
- Live transcription and podcast processing.
