import pytest

from mynote.application.search import (
    SearchService,
    blend,
    cosine,
    keyword_score,
    make_snippet,
    note_text,
)
from mynote.domain import HeadingBlock, Note, ParagraphBlock, VideoMetadata


def _note(note_id: str, title: str, body: str) -> Note:
    return Note(
        id=note_id,
        title=title,
        source=VideoMetadata(
            source_url="https://x/y", provider="Test", video_id=note_id, title=title
        ),
        blocks=(HeadingBlock(text=title, level=1), ParagraphBlock(text=body)),
    )


PHOTO = _note(
    "n1", "Photosynthesis", "Plants convert sunlight into chemical energy in chloroplasts."
)
MITO = _note("n2", "Mitochondria", "The mitochondria produce ATP, the cell's energy currency.")


def test_note_text_includes_title_and_body():
    text = note_text(PHOTO)
    assert "Photosynthesis" in text and "chloroplasts" in text


def test_keyword_score_rewards_matches():
    assert keyword_score(PHOTO, ["sunlight"]) > 0
    assert keyword_score(PHOTO, ["mitochondria"]) == 0


def test_cosine_basic():
    assert cosine([1.0, 0.0], [1.0, 0.0]) == pytest.approx(1.0)
    assert cosine([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)
    assert cosine([], [1.0]) == 0.0


def test_blend_normalizes_and_weights():
    kw = {"a": 10.0, "b": 0.0}
    sem = {"a": 0.0, "b": 1.0}
    out = blend(kw, sem, alpha=0.5)
    assert out["a"] == pytest.approx(0.5)
    assert out["b"] == pytest.approx(0.5)


def test_make_snippet_prefers_matching_passage():
    snippet = make_snippet(PHOTO, ["chloroplasts"])
    assert "chloroplasts" in snippet


class FakeRepo:
    def __init__(self, notes):
        self._notes = notes

    async def save(self, note):
        self._notes.append(note)

    async def get(self, note_id):
        return next((n for n in self._notes if n.id == note_id), None)

    async def list_recent(self, limit=20):
        return list(self._notes)[:limit]


@pytest.mark.asyncio
async def test_keyword_only_search_ranks_relevant_note_first():
    service = SearchService(FakeRepo([PHOTO, MITO]))
    hits = await service.search("sunlight energy", limit=5)
    assert hits
    assert hits[0].note_id == "n1"
    assert all(h.score > 0 for h in hits)


@pytest.mark.asyncio
async def test_empty_query_returns_nothing():
    service = SearchService(FakeRepo([PHOTO]))
    assert await service.search("   ") == []


@pytest.mark.asyncio
async def test_related_excludes_self_and_finds_overlap():
    energy_note = _note("n3", "Cellular energy", "Chloroplasts and energy conversion in cells.")
    service = SearchService(FakeRepo([PHOTO, MITO, energy_note]))
    related = await service.related("n1", limit=5)
    ids = [h.note_id for h in related]
    assert "n1" not in ids  # never itself
    assert "n3" in ids  # shares 'energy' / 'chloroplasts'


class FakeEmbedder:
    """Deterministic 2-D embeddings: axis 0 = 'energy', axis 1 = 'atp'."""

    available = True

    async def embed(self, texts):
        vecs = []
        for t in texts:
            low = t.lower()
            energy = "energy" in low or "sunlight" in low
            atp = "atp" in low or "adenosine" in low
            vecs.append([float(energy), float(atp)])
        return vecs


@pytest.mark.asyncio
async def test_hybrid_search_surfaces_semantic_match_without_keyword():
    service = SearchService(FakeRepo([PHOTO, MITO]), embedder=FakeEmbedder())
    # "adenosine" is a keyword miss in both notes, but semantically it maps to
    # ATP -> the Mitochondria note should surface via the embedding signal.
    hits = await service.search("adenosine", limit=5)
    assert hits
    assert hits[0].note_id == "n2"
