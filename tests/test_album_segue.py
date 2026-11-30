"""Album segue: play the outgoing record to the end of its music and echo its last words.

Ernest, 2026-11-29, about Nas "Album Intro" into "The Message" (It Was
Written): "play the intro all the way the entire way, and could you use one
of our combos or transitions to echo the last part where Nas says verbally
'It was Written'". Nothing here starts Mixxx.
"""
from __future__ import annotations

import unittest

from hands import run_mix_plan as rmp

SEGUE = {"album_segue": {"outgoing_end_seconds": 142.45, "echo": {
    "from_seconds": 140.85, "feed_until_seconds": 141.8, "delay_beats": 2, "feedback": 0.55,
    "send": 0.8, "wet": 0.5, "tail_seconds": 6}}}


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += max(0.001, seconds)


class FakeMixxx:
    """Deck 1 plays from 130 s at normal speed; every write is kept with its source time."""

    def __init__(self, clock: Clock, *, echo_loaded: bool = True) -> None:
        self.clock = clock
        self.values: dict[tuple[str, str], float] = {
            ("[Channel1]", "duration"): 145.47, ("[Channel1]", "play"): 1.0,
            ("[Channel2]", "bpm"): 89.22, ("[Channel2]", "file_bpm"): 89.22,
            ("[Master]", "crossfader"): -1.0,
            (rmp.ECHO_SLOT, "loaded"): 1.0 if echo_loaded else 0.0,
        }
        self.writes: list[tuple[float, str, str, float]] = []
        self.offset = 130.0              # source seconds at clock 0; a seek moves it

    def source(self) -> float:
        return self.offset + self.clock.now

    def get(self, group, key):
        if (group, key) == ("[Channel1]", "playposition"):
            return min(1.0, self.source() / 145.47)
        if (group, key) == ("[Channel1]", "play"):
            return 1.0 if self.source() < 145.47 and self.values[("[Channel1]", "play")] else 0.0
        return self.values.get((group, key), 0.0)

    def set(self, group, key, value):
        if (group, key) == ("[Channel1]", "playposition"):
            self.offset = value * 145.47 - self.clock.now
        self.values[(group, key)] = value
        self.writes.append((self.source(), group, key, value))


def _event(**extra) -> dict:
    return {"op": "transition", "from_deck": 1, "to_deck": 2, "technique": "album_segue",
            "transition_beats": 16, "moves": ["crossfade"], "effects": SEGUE, "incoming_bpm_target": 89.22,
            **extra}


class AlbumSegueTests(unittest.TestCase):
    def _run(self, fake: FakeMixxx, clock: Clock, event: dict | None = None) -> None:
        rmp.perform_album_segue(fake, event or _event(), clock=clock, sleep=clock.sleep)

    def test_only_the_last_words_feed_the_echo_and_the_next_record_starts_at_the_end_of_the_music(self) -> None:
        clock = Clock()
        fake = FakeMixxx(clock)
        self._run(fake, clock)
        at = {(g, k, v): t for t, g, k, v in fake.writes}
        route = f"group_[Channel1]_enable"
        self.assertAlmostEqual(at[(rmp.ECHO_UNIT, route, 1)], 140.85, delta=0.02)
        sends = [(t, v) for t, g, k, v in fake.writes if (g, k) == (rmp.ECHO_SLOT, "parameter4")]
        self.assertEqual([v for _, v in sends], [0.8, 0.0])
        self.assertAlmostEqual(sends[1][0], 141.8, delta=0.02)               # feed closes after "written"
        self.assertAlmostEqual(at[("[Channel2]", "play", 1)], 142.45, delta=0.02)
        self.assertEqual(fake.values[(rmp.ECHO_SLOT, "parameter1")], 2)
        # the outgoing record is never faded or stopped before its music ends
        early = [(t, k, v) for t, g, k, v in fake.writes if g == "[Channel1]" and t < 142.45 and k in ("volume", "play")]
        self.assertEqual(early, [])
        # repeats ring on after the segue, then the unit is closed and the crossfader is on the new deck
        self.assertGreater(at[(rmp.ECHO_UNIT, route, 0)], 142.45 + 5.0)
        self.assertEqual(fake.values[(rmp.ECHO_UNIT, "mix")], 0.0)
        self.assertEqual(fake.values[("[Master]", "crossfader")], rmp.crossfader_target(2))

    def test_without_an_echo_loaded_the_segue_still_plays(self) -> None:
        clock = Clock()
        fake = FakeMixxx(clock, echo_loaded=False)
        self._run(fake, clock)
        self.assertNotIn((rmp.ECHO_UNIT, "group_[Channel1]_enable"), fake.values)
        self.assertEqual(fake.values[("[Channel2]", "play")], 1)

    def test_a_cue_repeat_plays_the_last_words_again_quieter_over_the_next_record(self) -> None:
        clock = Clock()
        fake = FakeMixxx(clock, echo_loaded=False)
        effects = {"album_segue": {"outgoing_end_seconds": 142.45, "repeat": {
            "from_seconds": 140.9, "until_seconds": 141.75, "every_seconds": 1.5, "gains": [0.8, 0.55]}}}
        self._run(fake, clock, _event(effects=effects))
        seeks = [(t, v * 145.47) for t, g, k, v in fake.writes if (g, k) == ("[Channel1]", "playposition")]
        self.assertEqual(len(seeks), 2)
        self.assertTrue(all(abs(at - 140.9) < 0.01 for at, _ in seeks))
        levels = [v for t, g, k, v in fake.writes if (g, k) == ("[Channel1]", "volume")]
        self.assertEqual(max(levels[:6]), 0.8)
        self.assertIn(0.55, levels)
        self.assertEqual(levels[-1], 1.0)                      # put back for the next track on that deck
        # each repeat closes over a few steps, never a single jump from full to silent
        closing = [v for v in levels if 0.0 < v < 0.55]
        self.assertGreaterEqual(len(closing), 4)
        play = {(g, k, v): t for t, g, k, v in fake.writes}
        self.assertAlmostEqual(play[("[Channel2]", "play", 1)], 142.45, delta=0.02)
        self.assertEqual(fake.values[("[Channel1]", "play")], 0)

    def test_bad_values_refuse_the_plan_before_anything_plays(self) -> None:
        with self.assertRaises(ValueError):          # repeats closer together than the words last
            rmp.album_segue(_event(effects={"album_segue": {"outgoing_end_seconds": 142.45, "repeat": {
                "from_seconds": 140.9, "until_seconds": 141.75, "every_seconds": 0.5, "gains": [0.8]}}}))
        bad = {"album_segue": {"outgoing_end_seconds": 142.45, "echo": {
            "from_seconds": 141.9, "feed_until_seconds": 141.8}}}
        with self.assertRaises(ValueError):
            rmp.album_segue(_event(effects=bad))
        with self.assertRaises(ValueError):
            rmp.album_segue(_event(effects={"album_segue": {"outgoing_end_seconds": 142.45,
                                                            "echo": {**SEGUE["album_segue"]["echo"], "feedback": 0.95}}}))
        self.assertIsNone(rmp.album_segue({"op": "transition"}))
        checked = rmp.album_segue(_event())
        self.assertEqual(checked["echo"]["delay_beats"], 2.0)

    def test_a_plan_with_a_segue_passes_the_runners_own_checks(self) -> None:
        events = [_event()]
        rmp.check_gentle_blends(events)
        rmp.check_no_abrupt_exits(events)


if __name__ == "__main__":
    unittest.main()
