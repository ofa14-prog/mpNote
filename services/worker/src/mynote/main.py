"""Uvicorn entry point: ``uvicorn mynote.main:app``."""

from __future__ import annotations

from mynote.interfaces.app import create_app

app = create_app()


def main() -> None:
    import uvicorn

    from mynote.config import get_settings

    settings = get_settings()
    uvicorn.run(
        "mynote.main:app",
        host=settings.worker_host,
        port=settings.worker_port,
        reload=False,
    )


if __name__ == "__main__":
    main()
