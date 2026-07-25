"""Embedding adapter for any OpenAI-compatible ``/embeddings`` endpoint.

Mirrors the LLM adapter: one client serves OpenRouter / OpenAI / others, chosen
by configuration. Implements the ``Embedder`` port for semantic search.
"""

from __future__ import annotations

import logging

import httpx

logger = logging.getLogger(__name__)

# Keep request payloads bounded; embedding endpoints have token limits per input.
_MAX_INPUT_CHARS = 8_000


class OpenAICompatibleEmbedder:
    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        http_client: httpx.AsyncClient | None = None,
        timeout: float = 60.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._model = model
        self._http = http_client or httpx.AsyncClient(timeout=timeout)

    @property
    def available(self) -> bool:
        return bool(self._api_key)

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        payload = {"model": self._model, "input": [t[:_MAX_INPUT_CHARS] for t in texts]}
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        resp = await self._http.post(f"{self._base_url}/embeddings", json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
        # OpenAI returns items in request order, but sort by index defensively.
        items = sorted(data["data"], key=lambda d: d.get("index", 0))
        return [item["embedding"] for item in items]

    async def aclose(self) -> None:
        await self._http.aclose()
