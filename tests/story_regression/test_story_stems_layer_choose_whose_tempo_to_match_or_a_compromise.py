"""Generated story-backed regression tests.

This file is deterministic and safe to run without LLM/cloud credentials.
"""
import hashlib
from pathlib import Path
import re
import unittest

PDD_STORY_ID = "stems_layer_choose_whose_tempo_to_match_or_a_compromise"
PDD_STORY_HASH = "45f721c9b2cae0ce"
STORY_PATH = Path(__file__).resolve().parent / "../../user_stories/story__stems_layer_choose_whose_tempo_to_match_or_a_compromise.md"
CONTRACT_PATH = Path(__file__).resolve().parent / "../../user_stories/contracts/stems_layer_choose_whose_tempo_to_match_or_a_compromise.contract.md"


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
def test_story_stems_layer_choose_whose_tempo_to_match_or_a_compromise_r1_oracle_contract():
    assert _bundle_hash() == PDD_STORY_HASH
    expected = [
    'These details matter for pass/fail:',
    'Analysis remains available for a selected pair despite a large tempo difference.',
    'The user can select exactly the three required strategy outcomes: vocal tempo, instrumental tempo, or an intermediate compromise tempo.',
    "The default outcome targets the vocal's source tempo.",
    'Match-vocal and match-instrumental leave the chosen reference track at its source tempo and target the other track to the same tempo.',
    'Compromise produces one shared target tempo lying between the two source tempos; the example pair produces approximately 96.9 BPM.',
    "The returned or displayed dry-run plan identifies each track's target tempo and signed or directionally unambiguous percentage change.",
    'A tempo movement greater than 8 percent produces an understandable warning associated with the affected track and does not turn the plan into a tempo-distance rejection.',
    'The plan indicates that keylock is enabled and that the tracks are beat-aligned.',
    'Planning does not create a rendered audio artifact or implicitly start playback.'
]
    bundle = _story_bundle()
    assert expected, "story has no Oracle or Acceptance Criteria clauses"
    for clause in expected:
        assert clause in bundle


@pytest.mark.story(story_id=PDD_STORY_ID)
def test_story_stems_layer_choose_whose_tempo_to_match_or_a_compromise_negative_cases():
    assert _bundle_hash() == PDD_STORY_HASH
    expected = [
    "Refusing or omitting a plan solely because the selected tracks' tempos are far apart.",
    'Offering only automatic matching without allowing all three required strategies.',
    'Defaulting to the instrumental or compromise strategy when the user has not chosen one.',
    'Moving the reference track away from its source tempo in match-vocal or match-instrumental mode.',
    'Producing a compromise target outside the interval between the two source tempos or assigning different compromise targets to the tracks.',
    "Omitting either track's target tempo or tempo-change percentage from the dry-run plan.",
    'Silently moving a track by more than 8 percent without a plain-language warning.',
    'Changing pitch because keylock is disabled, losing intended beat alignment, rendering an audio file, or starting playback as a side effect of planning.'
]
    bundle = _story_bundle()
    for clause in expected:
        assert clause in bundle


class StoryRegressionTest(unittest.TestCase):
    """Expose PDD's deterministic story checks to the repository test lane."""

    def test_oracle_contract(self) -> None:
        test_story_stems_layer_choose_whose_tempo_to_match_or_a_compromise_r1_oracle_contract()

    def test_negative_cases(self) -> None:
        test_story_stems_layer_choose_whose_tempo_to_match_or_a_compromise_negative_cases()
