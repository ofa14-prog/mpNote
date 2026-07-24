# Contributing to myNote

Thanks for your interest in improving myNote! This guide covers the essentials.

## Development setup

myNote is a hybrid monorepo. See the [Quick start](README.md#quick-start) for the
Docker workflow, or run each service directly for local development.

- **Web** (`apps/web`): Node 20+, pnpm 10+.
- **Worker** (`services/worker`): Python 3.11+.

## Branching & commits

- Create feature branches off `main`.
- We follow [Conventional Commits](https://www.conventionalcommits.org/):
  `feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`, etc.
- Keep pull requests focused and reasonably small.

Example: `feat(worker): add SRT subtitle parser`

## Quality gates

Before opening a PR, make sure the relevant checks pass locally — CI runs the
same ones.

```bash
# worker
cd services/worker
ruff check . && ruff format --check . && mypy src && pytest

# web
cd apps/web
pnpm lint && pnpm typecheck && pnpm test
```

## Architecture guidelines

The worker follows Clean Architecture (see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)):

- `domain/` stays pure — no framework, no I/O, no third-party SDK imports.
- `application/` depends only on ports (protocols), never on concrete adapters.
- New integrations (providers, storage, ingest sources) go in `infrastructure/`
  behind an existing port so they stay swappable and testable.

## Reporting bugs & requesting features

Use the GitHub issue templates. Please search existing issues first.

## Code of Conduct

Participation is governed by our [Code of Conduct](CODE_OF_CONDUCT.md).
