"""Generated story-backed regression tests.

This file is deterministic and safe to run without LLM/cloud credentials.
"""
import hashlib
from pathlib import Path
import re
import unittest

PDD_STORY_ID = "stems_separate_any_full_song_into_stems_and_layer_them_live"
PDD_STORY_HASH = "863c4a54b700801d"
STORY_PATH = Path(__file__).resolve().parent / "../../user_stories/story__stems_separate_any_full_song_into_stems_and_layer_them_live.md"
CONTRACT_PATH = Path(__file__).resolve().parent / "../../user_stories/contracts/stems_separate_any_full_song_into_stems_and_layer_them_live.contract.md"


class _StoryMark:
    """Keep PDD's AST marker without adding pytest as a project dependency."""

    @staticmethod
    def story(**_metadata):
        return lambda function: function


class _PytestCompatibility:
    mark = _StoryMark()


pytest = _PytestCompatibility()


def _story_bundle() -> str:
    story = STORY_PATH.read_text(encoding="utf-8")
    if CONTRACT_PATH is not None and CONTRACT_PATH.exists():
        return story + "\n\n" + CONTRACT_PATH.read_text(encoding="utf-8")
    return story


def _bundle_hash() -> str:
    # Mirror PDD's small canonical primitive locally so the repository's
    # stdlib-only test lane does not need PDD installed in its virtualenv.
    metadata = re.compile(
        r"<!--\s*pdd-story-(?:prompts|dev-units):.*?\s*-->",
        flags=re.IGNORECASE,
    )

    def normalized(text: str) -> str:
        without_metadata = metadata.sub("", text)
        lines = [line.rstrip() for line in without_metadata.strip().splitlines()]
        return "\n".join(line for line in lines if line.strip())

    story = normalized(STORY_PATH.read_text(encoding="utf-8"))
    if CONTRACT_PATH.exists():
        story += "\n\n" + normalized(CONTRACT_PATH.read_text(encoding="utf-8"))
    return hashlib.sha256(story.encode("utf-8")).hexdigest()[:16]


@pytest.mark.story(story_id=PDD_STORY_ID)
def test_story_stems_separate_any_full_song_into_stems_and_layer_them_live_r1_r2_r3_oracle_contract():
    assert _bundle_hash() == PDD_STORY_HASH
    expected = [
    'These details matter for pass/fail:',
    'A completed separation yields independently selectable vocal and instrumental results backed by a valid Native Instruments stem file containing the required stem manifest, not merely multiple unlabelled audio streams.',
    'The stem channels are interpreted in drums, bass, other, vocals order; vocal playback mutes drums, bass, and other, while instrumental playback mutes vocals.',
    'Stem mute states changed for a live layer are restored after the layer finishes or is stopped, including failure cleanup.',
    'The separation job is asynchronous from the page request, reports observable status or progress, and enforces at most one active separation job.',
    'Separation occurs before playback and outside the Mixxx audio engine; it is not sample-by-sample or real-time separation.',
    "The original source file's bytes and metadata are not modified by separation.",
    'Generated audio is lossless and sample-aligned with the source, and timing uses source analysis with offset `0` rather than guessing a backbeat from the separated vocal.',
    'The sidecar identifies the source track and separation model and records measured loudness for the separated parts.',
    'The cache is outside music-library folders and the repository, defaults to `~/Music/claw-dj/stems`, and honors `CLAWDJ_STEMS_DIR`.',
    'A cached result ceases to count as valid when the source file size or modification time differs from its recorded provenance.',
    'The worker uses an isolated uv-managed environment so PyTorch and Demucs are not base-install dependencies, and it does not select the PyTorch MPS execution path.',
    'Explicit vocal-level input takes precedence over automatic loudness compensation.',
    'Missing or stale stems produce a user-facing instruction naming `Make stems` and do not direct the user to a CLI flag.'
]
    bundle = _story_bundle()
    assert expected, "story has no Oracle or Acceptance Criteria clauses"
    for clause in expected:
        assert clause in bundle


@pytest.mark.story(story_id=PDD_STORY_ID)
def test_story_stems_separate_any_full_song_into_stems_and_layer_them_live_negative_cases():
    assert _bundle_hash() == PDD_STORY_HASH
    expected = [
    'Separation modifies, replaces, tags, or writes alongside the original library song.',
    'Separation runs inside the audio callback, blocks live playback as a real-time separator, or uses the known-invalid Apple GPU path.',
    'Multiple separation workers process songs concurrently despite the one-song-at-a-time requirement.',
    'A file containing several stereo streams but no stem manifest is treated as a valid playable stem file.',
    'A stale cache remains selectable after the source size or modification time changes.',
    "A separated vocal derives timing by guessing from vocal audio instead of reusing the source's measured beat and snare analysis.",
    'Automatic loudness normalization overrides an explicit vocal level chosen by the operator.',
    'Stem mutes leak into later playback after the live layer ends or fails.',
    'Studio acapellas or instrumentals are relabelled as separated, or separated parts are indistinguishable from them.',
    'Missing stems produce only a command-line instruction, silently fall back to the full mix, or attempt separation during playback.'
]
    bundle = _story_bundle()
    for clause in expected:
        assert clause in bundle


class StoryRegressionTest(unittest.TestCase):
    """Expose PDD's deterministic story checks to the repository test lane."""

    def test_oracle_contract(self) -> None:
        test_story_stems_separate_any_full_song_into_stems_and_layer_them_live_r1_r2_r3_oracle_contract()

    def test_negative_cases(self) -> None:
        test_story_stems_separate_any_full_song_into_stems_and_layer_them_live_negative_cases()
