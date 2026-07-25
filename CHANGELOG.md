# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project adheres
to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Speech-to-text (Milestone 2): optional Whisper transcription via faster-whisper
  behind the existing `Transcriber` port, enabled with `ENABLE_STT`. Videos
  without subtitles are now transcribed from audio instead of stopping at
  `needs_stt`. Worker image builds STT support with `--build-arg INSTALL_STT=true`.
- `/health` now reports `stt_enabled`.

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
