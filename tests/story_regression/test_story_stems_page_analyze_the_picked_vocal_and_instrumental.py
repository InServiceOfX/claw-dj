"""Generated story-backed regression tests.

This file is deterministic and safe to run without LLM/cloud credentials.
"""
import hashlib
from pathlib import Path
import re
import unittest

PDD_STORY_ID = "stems_page_analyze_the_picked_vocal_and_instrumental"
PDD_STORY_HASH = "a98a14979edb4724"
STORY_PATH = Path(__file__).resolve().parent / "../../user_stories/story__stems_page_analyze_the_picked_vocal_and_instrumental.md"
CONTRACT_PATH = Path(__file__).resolve().parent / "../../user_stories/contracts/stems_page_analyze_the_picked_vocal_and_instrumental.contract.md"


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
def test_story_stems_page_analyze_the_picked_vocal_and_instrumental_r1_oracle_contract():
    assert _bundle_hash() == PDD_STORY_HASH
    expected = [
    'These details matter for pass/fail:',
    'A single user-visible Analyze action applies to the currently selected vocal and instrumental rather than requiring separate per-track actions.',
    "The analysis request includes related full mixes of the selected vocal's song when such tracks are available.",
    'BPM and key analysis is performed through the muted Mixxx analysis path, with no playback-start operation.',
    'The resulting persisted or returned analysis state can contain BPM, key, lyrics, chroma, phrases, and beat timing for the applicable tracks.',
    'Progress is observable while analysis runs, and success or failure is clearly distinguishable.',
    'Successful completion triggers or yields refreshed stem-list data in which updated BPM and key are visible.',
    'Missing-tempo or missing-analysis errors identify the problem in user-facing language and point to the Analyze action.',
    'No audio render operation is initiated by analysis, planning-error handling, or playback-error handling.'
]
    bundle = _story_bundle()
    assert expected, "story has no Oracle or Acceptance Criteria clauses"
    for clause in expected:
        assert clause in bundle


@pytest.mark.story(story_id=PDD_STORY_ID)
def test_story_stems_page_analyze_the_picked_vocal_and_instrumental_negative_cases():
    assert _bundle_hash() == PDD_STORY_HASH
    expected = [
    'Analyze processes only one selected stem while silently leaving the other unanalyzed.',
    "Related full mixes of the vocal's song are omitted when they are available and required for vocal metadata population.",
    'The page reports completion without exposing updated list data or without making successful BPM and key updates visible.',
    'A missing-tempo or missing-analysis failure tells the user to pass a command-line flag or otherwise requires command-line remediation.',
    'Analysis starts audible playback, performs the requested live layer, or renders an audio file.',
    'Progress is absent during a running operation, or an analysis failure is presented as success.',
    'Planning or playback proceeds as though required tempo or analysis exists when it is still missing.'
]
    bundle = _story_bundle()
    for clause in expected:
        assert clause in bundle


class StoryRegressionTest(unittest.TestCase):
    """Expose PDD's deterministic story checks to the repository test lane."""

    def test_oracle_contract(self) -> None:
        test_story_stems_page_analyze_the_picked_vocal_and_instrumental_r1_oracle_contract()

    def test_negative_cases(self) -> None:
        test_story_stems_page_analyze_the_picked_vocal_and_instrumental_negative_cases()
