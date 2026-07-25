from mynote.application.visuals import (
    FrameCandidate,
    hamming,
    place_keyframes,
    select_keyframes,
)
from mynote.domain import (
    HeadingBlock,
    ImageBlock,
    Keyframe,
    Note,
    ParagraphBlock,
    Transcript,
    TranscriptSegment,
    VideoMetadata,
)

META = VideoMetadata(
    source_url="https://example.com/v", provider="Test", video_id="v1", title="Lesson"
)


def test_hamming_counts_bit_differences():
    assert hamming(0b0000, 0b0000) == 0
    assert hamming(0b0000, 0b1011) == 3


def test_select_drops_blurry_frames():
    cands = [
        FrameCandidate(timestamp=0.0, sharpness=40.0, phash=0),  # blurry -> dropped
        FrameCandidate(timestamp=4.0, sharpness=250.0, phash=0xFFFF),
    ]
    kept = select_keyframes(cands, min_sharpness=100.0, max_frames=8, phash_distance=6)
    assert [c.timestamp for c in kept] == [4.0]


def test_select_dedupes_near_identical_keeping_sharper():
    cands = [
        FrameCandidate(timestamp=0.0, sharpness=200.0, phash=0b0000),
        FrameCandidate(timestamp=4.0, sharpness=300.0, phash=0b0001),  # dup, sharper
        FrameCandidate(timestamp=8.0, sharpness=150.0, phash=0xFFFF),  # distinct
    ]
    kept = select_keyframes(cands, min_sharpness=100.0, max_frames=8, phash_distance=6)
    assert len(kept) == 2
    # The sharper of the near-identical pair survives, chronological order kept.
    assert kept[0].timestamp == 4.0
    assert kept[1].timestamp == 8.0


def test_select_caps_to_max_frames_by_sharpness_then_time():
    cands = [
        FrameCandidate(timestamp=0.0, sharpness=110.0, phash=0x1),
        FrameCandidate(timestamp=4.0, sharpness=500.0, phash=0x2),
        FrameCandidate(timestamp=8.0, sharpness=300.0, phash=0x4),
    ]
    kept = select_keyframes(cands, min_sharpness=100.0, max_frames=2, phash_distance=1)
    assert [c.timestamp for c in kept] == [4.0, 8.0]  # two sharpest, in time order


def _note() -> Note:
    return Note(
        id="n1",
        title="Trig",
        source=META,
        blocks=(
            HeadingBlock(text="Sine", level=2),
            ParagraphBlock(text="The sine ratio relates angle to opposite over hypotenuse."),
            HeadingBlock(text="Cosine", level=2),
            ParagraphBlock(text="The cosine ratio uses the adjacent side."),
        ),
    )


def test_place_keyframes_matches_by_transcript_timestamp():
    transcript = Transcript(
        segments=(
            TranscriptSegment(text="here is the sine ratio table", start=5.0, end=8.0),
            TranscriptSegment(text="now the cosine adjacent side", start=60.0, end=63.0),
        ),
        language="en",
    )
    frames = [
        Keyframe(timestamp=6.0, image="data:image/jpeg;base64,AAA"),
        Keyframe(timestamp=61.0, image="data:image/jpeg;base64,BBB"),
    ]
    enriched = place_keyframes(_note(), frames, transcript)
    blocks = enriched.blocks
    # Image after the Sine heading (index 0 -> image at 1).
    assert isinstance(blocks[1], ImageBlock)
    assert blocks[1].url == "data:image/jpeg;base64,AAA"
    # Cosine section now shifted; its image sits right after the Cosine heading.
    cosine_idx = next(
        i for i, b in enumerate(blocks) if isinstance(b, HeadingBlock) and b.text == "Cosine"
    )
    assert isinstance(blocks[cosine_idx + 1], ImageBlock)
    assert blocks[cosine_idx + 1].url == "data:image/jpeg;base64,BBB"


def test_place_keyframes_falls_back_without_transcript():
    frames = [Keyframe(timestamp=100.0, image="data:image/jpeg;base64,ZZZ")]
    enriched = place_keyframes(_note(), frames, Transcript(segments=()))
    # No transcript overlap -> proportional placement puts a late frame in the
    # second (Cosine) section.
    images = [b for b in enriched.blocks if isinstance(b, ImageBlock)]
    assert len(images) == 1
    cosine_idx = next(
        i
        for i, b in enumerate(enriched.blocks)
        if isinstance(b, HeadingBlock) and b.text == "Cosine"
    )
    assert enriched.blocks[cosine_idx + 1].url == "data:image/jpeg;base64,ZZZ"


def test_place_keyframes_respects_max_per_section():
    transcript = Transcript(
        segments=(TranscriptSegment(text="sine ratio", start=5.0, end=6.0),), language="en"
    )
    frames = [
        Keyframe(timestamp=5.0, image="a"),
        Keyframe(timestamp=5.5, image="b"),
        Keyframe(timestamp=6.0, image="c"),
    ]
    enriched = place_keyframes(_note(), frames, transcript, max_per_section=2)
    images = [b for b in enriched.blocks if isinstance(b, ImageBlock)]
    assert len(images) == 2  # capped
