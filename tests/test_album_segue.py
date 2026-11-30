"""Album segue: play the outgoing record to its chosen end and echo or repeat its last words.

Ernest, 2026-11-29, about Nas "Album Intro" into "The Message" (It Was
Written): "play the intro all the way the entire way, and could you use one
of our combos or transitions to echo the last part where Nas says verbally
'It was Written'"; then, when no echo sounded (Mixxx had no Echo loaded):
"maybe just do a basic cue on it". And about Biggie's "Warning": "we want to
hear Biggie's last verse and last word ... echo effect we could do on his
last phrase of his last verse and echo out". Nothing here starts Mixxx.
"""
from __future__ import annotations

import unittest
from unittest import mock

from hands import run_mix_plan as rmp

ECHO = {"from_seconds": 140.85, "feed_until_seconds": 141.8, "delay_beats": 2, "feedback": 0.55,
        "send": 0.8, "wet": 0.5, "tail_seconds": 6}
SEGUE = {"album_segue": {"outgoing_end_seconds": 142.45, "echo": ECHO}}
ROUTE1 = "group_[Channel1]_enable"
ROUTE2 = "group_[Channel2]_enable"


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += max(0.001, seconds)


class FakeMixxx:
    """Deck 1 plays from 130 s at normal speed; every write is kept with its source time.

    The effect unit starts as it was found on Ernest's Mac: wet level at full,
    still routed to deck 2 by an earlier run, its slots empty.
    """

    def __init__(self, clock: Clock, *, slot_effect: int = 0) -> None:
        self.clock = clock
        self.values: dict[tuple[str, str], float] = {
            ("[Channel1]", "duration"): 145.47, ("[Channel1]", "play"): 1.0,
            ("[Channel2]", "bpm"): 89.22, ("[Channel2]", "file_bpm"): 89.22,
            ("[Master]", "crossfader"): -1.0,
            (rmp.ECHO_UNIT, "mix"): 1.0, (rmp.ECHO_UNIT, "enabled"): 1.0, (rmp.ECHO_UNIT, ROUTE2): 1.0,
            (rmp.ECHO_SLOT, "loaded"): 1.0 if slot_effect else 0.0,
            (rmp.ECHO_SLOT, "loaded_effect"): float(slot_effect),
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
        if (group, key) == (rmp.ECHO_SLOT, "loaded_effect"):
            self.values[(rmp.ECHO_SLOT, "loaded")] = 1.0 if value else 0.0
        if (group, key, value) == (rmp.ECHO_SLOT, "clear", 1):
            self.values[(rmp.ECHO_SLOT, "loaded")] = 0.0
            self.values[(rmp.ECHO_SLOT, "loaded_effect")] = 0.0
        self.values[(group, key)] = value
        self.writes.append((self.source(), group, key, value))


def _event(**extra) -> dict:
    return {"op": "transition", "from_deck": 1, "to_deck": 2, "technique": "album_segue",
            "transition_beats": 16, "moves": ["crossfade"], "effects": SEGUE, "incoming_bpm_target": 89.22,
            **extra}


class AlbumSegueTests(unittest.TestCase):
    def _run(self, fake: FakeMixxx, clock: Clock, event: dict | None = None, *, position: int | None = 17) -> None:
        with mock.patch.object(rmp, "echo_list_position", return_value=position):
            rmp.perform_album_segue(fake, event or _event(), clock=clock, sleep=clock.sleep)

    def test_only_the_last_words_feed_the_echo_and_the_next_record_starts_at_the_end(self) -> None:
        clock = Clock()
        fake = FakeMixxx(clock)
        self._run(fake, clock)
        at = {(g, k, v): t for t, g, k, v in fake.writes}
        self.assertAlmostEqual(at[(rmp.ECHO_UNIT, ROUTE1, 1)], 140.85, delta=0.02)
        sends = [(t, v) for t, g, k, v in fake.writes if (g, k) == (rmp.ECHO_SLOT, "parameter4")]
        self.assertEqual([v for _, v in sends], [0.8, 0.0])
        self.assertAlmostEqual(sends[1][0], 141.8, delta=0.02)               # feed closes after "written"
        self.assertAlmostEqual(at[("[Channel2]", "play", 1)], 142.45, delta=0.02)
        self.assertEqual(fake.values[(rmp.ECHO_SLOT, "parameter1")], 2)
        # the outgoing record is at full level, untouched, until its chosen end
        early = [(t, k, v) for t, g, k, v in fake.writes if g == "[Channel1]" and t < 142.45 and k in ("volume", "play")]
        self.assertEqual(early, [])
        # there its dry signal closes over a few steps and the deck stops: nothing after it can sound
        closing = [(t, v) for t, g, k, v in fake.writes if (g, k) == ("[Channel1]", "volume") and t < 142.6]
        self.assertEqual([v for _, v in closing], [0.75, 0.5, 0.25, 0.0])
        stopped = min(t for t, g, k, v in fake.writes if (g, k, v) == ("[Channel1]", "play", 0))
        self.assertLess(stopped, 142.6)
        # the repeats ring on for seconds after that, and only then is the unit closed
        unrouted = max(t for t, g, k, v in fake.writes if (g, k, v) == (rmp.ECHO_UNIT, ROUTE1, 0))
        self.assertGreater(unrouted, 142.45 + 5.0)
        self.assertEqual(fake.values[("[Master]", "crossfader")], rmp.crossfader_target(2))
        self.assertEqual(fake.values[("[Channel1]", "volume")], 1.0)          # ready for the next track

    def test_an_empty_slot_gets_echo_for_the_move_and_mixxx_is_left_as_it_was_found(self) -> None:
        clock = Clock()
        fake = FakeMixxx(clock)
        self._run(fake, clock)
        loads = [(t, v) for t, g, k, v in fake.writes if (g, k) == (rmp.ECHO_SLOT, "loaded_effect")]
        self.assertEqual([v for _, v in loads], [17])
        self.assertLess(loads[0][0], 140.85)                    # loaded ahead of the throw, not during it
        # while it is being loaded the unit is silent and routed to no deck
        before_throw = {(g, k): v for t, g, k, v in fake.writes if t < 140.8}
        self.assertEqual((before_throw[(rmp.ECHO_UNIT, "mix")], before_throw[(rmp.ECHO_UNIT, ROUTE2)]), (0.0, 0))
        # afterwards: Echo taken out again, and the unit exactly as found (even its stale route)
        self.assertEqual(fake.values[(rmp.ECHO_SLOT, "loaded")], 0.0)
        self.assertEqual((fake.values[(rmp.ECHO_UNIT, "mix")], fake.values[(rmp.ECHO_UNIT, ROUTE2)],
                          fake.values[(rmp.ECHO_UNIT, ROUTE1)]), (1.0, 1.0, 0.0))

    def test_a_hand_loaded_echo_is_used_and_left_in_place(self) -> None:
        clock = Clock()
        fake = FakeMixxx(clock, slot_effect=17)
        self._run(fake, clock)
        self.assertIn((rmp.ECHO_UNIT, ROUTE1, 1), {(g, k, v) for _, g, k, v in fake.writes})
        self.assertNotIn((rmp.ECHO_SLOT, "clear"), {(g, k) for _, g, k, _ in fake.writes})
        self.assertEqual(fake.values[(rmp.ECHO_SLOT, "loaded")], 1.0)

    def test_another_effect_in_the_slot_is_never_replaced_or_used_as_an_echo(self) -> None:
        clock = Clock()
        fake = FakeMixxx(clock, slot_effect=5)
        self._run(fake, clock)
        written = {(g, k) for _, g, k, _ in fake.writes}
        self.assertNotIn((rmp.ECHO_SLOT, "loaded_effect"), written)
        self.assertNotIn((rmp.ECHO_SLOT, "parameter4"), written)
        self.assertNotIn((rmp.ECHO_UNIT, ROUTE1, 1), {(g, k, v) for _, g, k, v in fake.writes})
        self.assertEqual(fake.values[("[Channel2]", "play")], 1)          # the segue itself still plays

    def test_without_a_readable_effect_list_the_segue_plays_without_its_echo(self) -> None:
        clock = Clock()
        fake = FakeMixxx(clock)
        self._run(fake, clock, position=None)
        self.assertNotIn((rmp.ECHO_SLOT, "loaded_effect"), {(g, k) for _, g, k, _ in fake.writes})
        self.assertEqual(fake.values[("[Channel2]", "play")], 1)
        self.assertEqual(fake.values[(rmp.ECHO_UNIT, "mix")], 1.0)

    def test_a_cue_repeat_plays_the_last_words_again_quieter_over_the_next_record(self) -> None:
        clock = Clock()
        fake = FakeMixxx(clock)
        effects = {"album_segue": {"outgoing_end_seconds": 142.45, "repeat": {
            "from_seconds": 140.9, "until_seconds": 141.75, "every_seconds": 1.5, "gains": [0.8, 0.55]}}}
        self._run(fake, clock, _event(effects=effects))
        seeks = [(t, v * 145.47) for t, g, k, v in fake.writes if (g, k) == ("[Channel1]", "playposition")]
        self.assertEqual(len(seeks), 2)
        self.assertTrue(all(abs(at - 140.9) < 0.01 for at, _ in seeks))
        levels = [v for t, g, k, v in fake.writes if (g, k) == ("[Channel1]", "volume")]
        self.assertEqual(levels[:5], [0.75, 0.5, 0.25, 0.0, 0.8])
        self.assertIn(0.55, levels)
        self.assertEqual(levels[-1], 1.0)                      # put back for the next track on that deck
        # each repeat closes over a few steps, never a single jump from full to silent
        self.assertGreaterEqual(len([v for v in levels if 0.0 < v < 0.55]), 4)
        play = {(g, k, v): t for t, g, k, v in fake.writes}
        self.assertAlmostEqual(play[("[Channel2]", "play", 1)], 142.45, delta=0.02)
        self.assertEqual(fake.values[("[Channel1]", "play")], 0)
        self.assertNotIn((rmp.ECHO_SLOT, "loaded_effect"), {(g, k) for _, g, k, _ in fake.writes})

    def test_bad_values_refuse_the_plan_before_anything_plays(self) -> None:
        with self.assertRaises(ValueError):          # repeats closer together than the words last
            rmp.album_segue(_event(effects={"album_segue": {"outgoing_end_seconds": 142.45, "repeat": {
                "from_seconds": 140.9, "until_seconds": 141.75, "every_seconds": 0.5, "gains": [0.8]}}}))
        with self.assertRaises(ValueError):          # the echo window is backwards
            rmp.album_segue(_event(effects={"album_segue": {"outgoing_end_seconds": 142.45, "echo": {
                "from_seconds": 141.9, "feed_until_seconds": 141.8}}}))
        with self.assertRaises(ValueError):          # feedback that never dies away
            rmp.album_segue(_event(effects={"album_segue": {"outgoing_end_seconds": 142.45,
                                                            "echo": {**ECHO, "feedback": 0.95}}}))
        self.assertIsNone(rmp.album_segue({"op": "transition"}))
        self.assertEqual(rmp.album_segue(_event())["echo"]["delay_beats"], 2.0)

    def test_a_plan_with_a_segue_passes_the_runners_own_checks(self) -> None:
        events = [_event()]
        rmp.check_gentle_blends(events)
        rmp.check_no_abrupt_exits(events)

    def test_the_echo_position_is_read_from_this_machines_effect_list(self) -> None:
        import tempfile
        from pathlib import Path

        folder = Path(tempfile.mkdtemp())
        manifest = folder / "effects.xml"
        manifest.write_text(
            "<MixxxEffects><VisibleEffects>"
            "<Effect><Id>org.mixxx.effects.reverb</Id><BackendType>Built-In</BackendType></Effect>"
            "<Effect><Id>org.mixxx.effects.echo</Id><BackendType>Built-In</BackendType></Effect>"
            "</VisibleEffects></MixxxEffects>")
        self.assertEqual(rmp.echo_list_position(paths=(str(manifest),)), 2)
        self.assertIsNone(rmp.echo_list_position(paths=(str(folder / "missing.xml"),)))
        manifest.write_text("<MixxxEffects><VisibleEffects></VisibleEffects></MixxxEffects>")
        self.assertIsNone(rmp.echo_list_position(paths=(str(manifest),)))


if __name__ == "__main__":
    unittest.main()
