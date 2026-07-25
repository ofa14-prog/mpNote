<div align="center">

# myNote

**Turn videos into premium, human-quality notes.**

myNote ingests a video, understands its structure, and produces clean,
well-organized documentation — not a raw transcript dump, and never
invented content.

[Architecture](docs/ARCHITECTURE.md) · [Roadmap](docs/ROADMAP.md) · [Contributing](CONTRIBUTING.md)

</div>

---

## What it does

Paste a video URL (YouTube today; more providers on the roadmap). myNote:

1. **Extracts metadata** — title, author, duration, language, chapters, thumbnail.
2. **Retrieves the transcript** — subtitles first (via `yt-dlp`); optional Whisper
   speech-to-text (`ENABLE_STT`) when a video has no captions.
3. **Structures the content** — an LLM reorganizes the transcript into headings,
   lists, tables, definitions, callouts and code blocks. It only *reorganizes*:
   the logical order is preserved and **no new facts are invented**.
4. **Illustrates it** *(optional, `ENABLE_VISUALS`)* — extracts clear, meaningful
   frames (slides, diagrams, charts), drops blurry and duplicate ones, and places
   each beside the text it illustrates.
5. **Renders premium notes** — a calm, minimalist reading experience with a real
   design system, light/dark themes and an automatic table of contents.
6. **Search & organize** — keyword search (optional semantic/hybrid via
   `ENABLE_SEMANTIC_SEARCH`), collections to group notes, and version history for
   notes regenerated from the same video.
7. **Exports** — Markdown, HTML, PDF and JSON.

## Why it is not "just a summarizer"

- The chronological and logical order of the source is preserved.
- Conversational artifacts (greetings, filler, repetition) are removed while every
  meaningful piece of information is kept.
- The system prompt forbids hallucination: examples, facts and explanations that
  were not in the source must never appear.

## Architecture at a glance

myNote is a hybrid monorepo:

| Part | Stack | Responsibility |
| --- | --- | --- |
| `apps/web` | Next.js 15, TypeScript, Tailwind | UI, design system, BFF that proxies the worker |
| `services/worker` | Python, FastAPI | Ingest → transcript → LLM structuring → export |

The worker follows Clean Architecture / DDD: a pure `domain`, an `application`
layer of use cases and ports, and swappable `infrastructure` adapters (yt-dlp,
LLM providers, storage). See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

The LLM layer is **provider-abstracted** over any OpenAI-compatible API.
OpenRouter is the default; NVIDIA and OpenAI are supported by changing `.env`.

## Quick start

Prerequisites: Docker + Docker Compose.

```bash
git clone https://github.com/ofa14-prog/mpnote.git
cd mpnote
cp .env.example .env
# edit .env → set LLM_PROVIDER and the matching API key (e.g. OPENROUTER_API_KEY)
docker compose up --build
```

- Web UI: <http://localhost:3000>
- Worker API: <http://localhost:8000> (`GET /health`, docs at `/docs`)

Without an API key the worker still ingests and transcribes; note generation
returns a clear "API key required" error and the UI surfaces it.

### Local development (without Docker)

```bash
# worker
cd services/worker
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
uvicorn mynote.main:app --reload

# web (separate shell)
cd apps/web
pnpm install
pnpm dev
```

## Testing

```bash
# worker
cd services/worker && pytest

# web
cd apps/web && pnpm test
```

CI runs both suites on every push and pull request.

## Roadmap

Milestone 1 (this release) ships the working vertical slice above. Speech-to-text,
visual frame analysis, semantic search and more export formats are planned — see
[docs/ROADMAP.md](docs/ROADMAP.md).

## License

[MIT](LICENSE).
