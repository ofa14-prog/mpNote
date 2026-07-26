"""LLM adapter for any OpenAI-compatible chat-completions endpoint.

One implementation serves OpenRouter (default), NVIDIA and OpenAI — they all
speak the same ``/chat/completions`` contract; only base URL, key and model id
differ. Selection happens in configuration, not here.
"""

from __future__ import annotations

import json
import logging
import re

import httpx

from mynote.application.prompts import SYSTEM_PROMPT, build_user_prompt
from mynote.domain import NoteGenerationError

logger = logging.getLogger(__name__)

# Rough character budget for the transcript we send. Kept conservative so the
# request fits typical context windows; long transcripts are truncated with a
# marker rather than silently cut. (Chunked map-reduce is a Milestone 2 upgrade.)
_MAX_TRANSCRIPT_CHARS = 48_000
_JSON_OBJECT = re.compile(r"\{.*\}", re.DOTALL)


class OpenAICompatibleLLM:
    """Implements the ``LLMProvider`` port over an OpenAI-compatible API."""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        http_client: httpx.AsyncClient | None = None,
        timeout: float = 120.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._model = model
        self._http = http_client or httpx.AsyncClient(timeout=timeout)

    @property
    def available(self) -> bool:
        return bool(self._api_key)

    async def structure_notes(
        self, *, title: str, transcript_text: str, language: str | None
    ) -> dict:
        if not self.available:
            raise NoteGenerationError(
                "No LLM API key configured. Set LLM_PROVIDER and the matching "
                "API key (e.g. OPENROUTER_API_KEY) to generate notes."
            )

        transcript_text = self._clamp(transcript_text)
        payload = {
            "model": self._model,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": build_user_prompt(
                        title=title,
                        transcript_text=transcript_text,
                        language=language,
                    ),
                },
            ],
        }

        content = await self._chat(payload)
        return self._parse_document(content)

    async def generate(self, *, system: str, user: str) -> dict:
        if not self.available:
            raise NoteGenerationError(
                "No LLM API key configured. Set LLM_PROVIDER and the matching "
                "API key (e.g. OPENROUTER_API_KEY) to use this feature."
            )
        payload = {
            "model": self._model,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": self._clamp(user)},
            ],
        }
        return self._parse_document(await self._chat(payload))

    # -- internals -------------------------------------------------------

    @staticmethod
    def _clamp(text: str) -> str:
        if len(text) <= _MAX_TRANSCRIPT_CHARS:
            return text
        head = text[:_MAX_TRANSCRIPT_CHARS]
        return f"{head}\n\n[Transcript truncated for length.]"

    async def _chat(self, payload: dict) -> str:
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            # Optional attribution headers honored by OpenRouter; harmless elsewhere.
            "HTTP-Referer": "https://github.com/ofa14-prog/mpnote",
            "X-Title": "myNote",
        }
        try:
            resp = await self._http.post(
                f"{self._base_url}/chat/completions", json=payload, headers=headers
            )
            resp.raise_for_status()
        except httpx.HTTPStatusError as exc:
            detail = exc.response.text[:300]
            raise NoteGenerationError(
                f"LLM request failed ({exc.response.status_code}): {detail}"
            ) from exc
        except httpx.HTTPError as exc:
            raise NoteGenerationError(f"LLM request error: {exc}") from exc

        data = resp.json()
        try:
            return data["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError) as exc:
            raise NoteGenerationError("Malformed LLM response.") from exc

    @staticmethod
    def _parse_document(content: str) -> dict:
        content = content.strip()
        # Strip markdown code fences if the model added them despite instructions.
        if content.startswith("```"):
            content = content.strip("`")
            content = re.sub(r"^json\s*", "", content, flags=re.IGNORECASE).strip()
        try:
            document = json.loads(content)
        except json.JSONDecodeError:
            match = _JSON_OBJECT.search(content)
            if not match:
                raise NoteGenerationError("LLM did not return JSON.") from None
            try:
                document = json.loads(match.group(0))
            except json.JSONDecodeError as exc:
                raise NoteGenerationError("LLM returned invalid JSON.") from exc
        if not isinstance(document, dict):
            raise NoteGenerationError("LLM JSON was not an object.")
        return document

    async def aclose(self) -> None:
        await self._http.aclose()
