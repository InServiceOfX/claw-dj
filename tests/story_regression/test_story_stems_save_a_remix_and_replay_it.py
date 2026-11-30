"""Generated story-backed regression tests.

This file is deterministic and safe to run without LLM/cloud credentials.
"""
import hashlib
from pathlib import Path
import re
import unittest

PDD_STORY_ID = "stems_save_a_remix_and_replay_it"
PDD_STORY_HASH = "03d188868eaadfdf"
STORY_PATH = Path(__file__).resolve().parent / "../../user_stories/story__stems_save_a_remix_and_replay_it.md"
CONTRACT_PATH = Path(__file__).resolve().parent / "../../user_stories/contracts/stems_save_a_remix_and_replay_it.contract.md"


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
def test_story_stems_save_a_remix_and_replay_it_r1_r2_r3_oracle_contract():
    assert _bundle_hash() == PDD_STORY_HASH
    expected = [
    'These details matter for pass/fail:',
    'The saved record is durable across reloads and contains identifiers or paths for both tracks, vocal start, instrumental-only bar count, count shift, ending, tempo mode, the resolved numeric vocal level, and the complete successful layer plan.',
    'Loading a saved remix restores the saved pair and options into an editable state rather than merely displaying metadata or creating a new plan implicitly.',
    'Replay and dry-run consume the stored plan without invoking analysis, measurement, level calculation, or planning that could change the saved performance.',
    'Live replay occurs only after the explicit `Play in Mixxx now` authorization used by ordinary stem-layer playback.',
    'Invalid replay dependencies produce a refusal before any Mixxx connection, command, transport change, or other playback side effect.',
    'Saving creates JSON decision data only and has no playback, recording, rendering, or Mixxx side effect.',
    'A naming collision produces a new numbered save and does not overwrite or mutate the existing remix.',
    'Only a successful dry run or successful live play can become the session state eligible for saving.',
    'The saved-remix list is ordered newest first, and dry-run and live replay accept a saved remix file through the command-line interface.'
]
    bundle = _story_bundle()
    assert expected, "story has no Oracle or Acceptance Criteria clauses"
    for clause in expected:
        assert clause in bundle


@pytest.mark.story(story_id=PDD_STORY_ID)
def test_story_stems_save_a_remix_and_replay_it_negative_cases():
    assert _bundle_hash() == PDD_STORY_HASH
    expected = [
    'Saving a failed, refused, or otherwise unsuccessful plan as though it were the last successful remix.',
    'Saving only track names or form options while omitting the resolved vocal level or full executable layer plan.',
    'Recomputing tempo, timing, cues, beat maps, ending, or vocal level during replay and thereby changing the saved performance.',
    'Overwriting an existing saved remix because another save requested the same name.',
    'Recording, rendering, embedding, or otherwise storing audio in a saved remix.',
    'Starting playback or touching Mixxx as a side effect of saving, loading, listing, or validating a remix.',
    'Attempting live replay without explicit live-play authorization.',
    'Contacting or altering Mixxx before detecting a missing track or missing or stale separated stem.',
    'Losing saved remixes merely because the Stems page, server, or command-line process restarts.'
]
    bundle = _story_bundle()
    for clause in expected:
        assert clause in bundle


class StoryRegressionTest(unittest.TestCase):
    """Expose PDD's deterministic story checks to the repository test lane."""

    def test_oracle_contract(self) -> None:
        test_story_stems_save_a_remix_and_replay_it_r1_r2_r3_oracle_contract()

    def test_negative_cases(self) -> None:
        test_story_stems_save_a_remix_and_replay_it_negative_cases()
