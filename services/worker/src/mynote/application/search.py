"""Note search: keyword, semantic and hybrid.

Scoring and ranking are pure functions (unit-testable without any model). The
only external dependency is the optional :class:`Embedder`, used by
:class:`SearchService` to add a semantic signal; keyword search always works.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

from mynote.application.ports import Embedder, NoteRepository
from mynote.domain import (
    CalloutBlock,
    CodeBlock,
    HeadingBlock,
    ListBlock,
    Note,
    ParagraphBlock,
    TableBlock,
)

_CANDIDATE_POOL = 50  # cap on notes we embed per query


@dataclass(frozen=True, slots=True)
class SearchHit:
    note_id: str
    title: str
    provider: str
    score: float
    snippet: str


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def note_text(note: Note) -> str:
    """Flatten a note's searchable text (title + block contents)."""
    parts: list[str] = [note.title]
    for block in note.blocks:
        if isinstance(block, HeadingBlock | ParagraphBlock):
            parts.append(block.text)
        elif isinstance(block, ListBlock):
            parts.append(" ".join(block.items))
        elif isinstance(block, CalloutBlock):
            parts.append(f"{block.title or ''} {block.text}")
        elif isinstance(block, CodeBlock):
            parts.append(block.code)
        elif isinstance(block, TableBlock):
            parts.append(" ".join(block.headers))
            parts.extend(" ".join(row) for row in block.rows)
    return " ".join(parts)


def keyword_score(note: Note, query_terms: list[str]) -> float:
    """Term-frequency score, length-normalized so long notes don't dominate."""
    if not query_terms:
        return 0.0
    tokens = _tokenize(note_text(note))
    if not tokens:
        return 0.0
    counts = 0
    for term in query_terms:
        counts += tokens.count(term)
    return counts / math.sqrt(len(tokens))


def make_snippet(note: Note, query_terms: list[str], *, length: int = 180) -> str:
    """Return the first passage mentioning a query term, else the note's opening."""
    passages = [note.title]
    for block in note.blocks:
        if isinstance(block, HeadingBlock | ParagraphBlock | CalloutBlock):
            passages.append(block.text)

    lowered_terms = set(query_terms)
    for passage in passages:
        tokens = set(_tokenize(passage))
        if tokens & lowered_terms:
            return _truncate(passage, length)
    return _truncate(passages[0] if passages else "", length)


def _truncate(text: str, length: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= length else text[: length - 1].rstrip() + "…"


def cosine(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def _normalize(scores: dict[str, float]) -> dict[str, float]:
    if not scores:
        return {}
    lo = min(scores.values())
    hi = max(scores.values())
    if hi <= lo:
        return dict.fromkeys(scores, 1.0)
    return {k: (v - lo) / (hi - lo) for k, v in scores.items()}


def blend(
    keyword_scores: dict[str, float],
    semantic_scores: dict[str, float],
    *,
    alpha: float = 0.5,
) -> dict[str, float]:
    """Combine normalized keyword and semantic scores (alpha weights keyword)."""
    kw = _normalize(keyword_scores)
    sem = _normalize(semantic_scores)
    keys = set(kw) | set(sem)
    return {k: alpha * kw.get(k, 0.0) + (1 - alpha) * sem.get(k, 0.0) for k in keys}


class SearchService:
    """Search a set of notes by keyword, optionally blended with semantics."""

    def __init__(self, notes: NoteRepository, embedder: Embedder | None = None) -> None:
        self._notes = notes
        self._embedder = embedder

    async def search(self, query: str, *, limit: int = 10) -> list[SearchHit]:
        query = query.strip()
        if not query:
            return []
        terms = _tokenize(query)
        notes = await self._notes.list_recent(200)
        if not notes:
            return []

        keyword_scores = {n.id: keyword_score(n, terms) for n in notes}
        matched = {nid: s for nid, s in keyword_scores.items() if s > 0}

        by_id = {n.id: n for n in notes}
        use_semantic = self._embedder is not None and self._embedder.available

        if use_semantic:
            ranked = await self._hybrid(query, notes, keyword_scores, matched, by_id)
        else:
            ranked = sorted(matched.items(), key=lambda kv: kv[1], reverse=True)

        hits: list[SearchHit] = []
        for note_id, score in ranked[:limit]:
            note = by_id[note_id]
            hits.append(
                SearchHit(
                    note_id=note.id,
                    title=note.title,
                    provider=note.source.provider,
                    score=round(score, 4),
                    snippet=make_snippet(note, terms),
                )
            )
        return hits

    async def related(self, note_id: str, *, limit: int = 5) -> list[SearchHit]:
        """Find other notes similar to this one (internal linking).

        Uses the note's own text as the query and excludes itself, reusing the
        same keyword/semantic ranking as free-text search.
        """
        target = await self._notes.get(note_id)
        if target is None:
            return []
        query = " ".join(note_text(target).split()[:120])
        hits = await self.search(query, limit=limit + 1)
        return [h for h in hits if h.note_id != note_id][:limit]

    async def _hybrid(
        self,
        query: str,
        notes: list[Note],
        keyword_scores: dict[str, float],
        matched: dict[str, float],
        by_id: dict[str, Note],
    ) -> list[tuple[str, float]]:
        # Prefer keyword matches; fall back to all notes when nothing matched.
        pool_ids = list(matched) if matched else [n.id for n in notes]
        pool_ids = sorted(pool_ids, key=lambda i: keyword_scores[i], reverse=True)[:_CANDIDATE_POOL]

        assert self._embedder is not None
        vectors = await self._embedder.embed([query] + [note_text(by_id[i]) for i in pool_ids])
        query_vec, note_vecs = vectors[0], vectors[1:]
        semantic_scores = {
            note_id: cosine(query_vec, vec)
            for note_id, vec in zip(pool_ids, note_vecs, strict=False)
        }
        pool_keyword = {i: keyword_scores[i] for i in pool_ids}
        blended = blend(pool_keyword, semantic_scores)
        return sorted(blended.items(), key=lambda kv: kv[1], reverse=True)
