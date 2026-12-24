"""The landing check: which beat did the incoming deck really come in on?

Two simulated decks play on constant grids against a fake clock, so every
case states exactly where each deck is and what the plan asked for.
"""
import math
from unittest import TestCase

from hands import landing

OUT, IN = "[Channel1]", "[Channel2]"
RATE = 44100.0


class Decks:
    """Two decks on constant beat grids. Every read takes ``latency`` seconds."""

    def __init__(self, *, latency: float = 0.001) -> None:
        self.now = 100.0
        self.latency = latency
        self.decks: dict[str, dict] = {}
        self.writes: list[tuple[str, str, float]] = []
        self.extra: dict[tuple[str, str], float] = {}

    def clock(self) -> float:
        return self.now

    def add(self, group: str, *, file_bpm: float, first: float, seconds: float,
            live_bpm: float | None = None, playing: bool = True, duration: float = 300.0) -> None:
        self.decks[group] = {
            "file_bpm": file_bpm, "first": first, "start_seconds": seconds, "start_time": self.now,
            "live_bpm": live_bpm or file_bpm, "playing": playing, "duration": duration,
        }

    def seconds(self, group: str) -> float:
        d = self.decks[group]
        if not d["playing"]:
            return d["start_seconds"]
        return d["start_seconds"] + (self.now - d["start_time"]) * d["live_bpm"] / d["file_bpm"]

    def beat(self, group: str) -> float:
        d = self.decks[group]
        return (self.seconds(group) - d["first"]) * d["file_bpm"] / 60.0

    def get(self, group: str, key: str) -> float:
        if (group, key) in self.extra:
            return self.extra[(group, key)]
        d = self.decks[group]
        period = 60.0 / d["file_bpm"]
        seconds = self.seconds(group)
        index = math.floor((seconds - d["first"]) / period)
        prev = d["first"] + index * period
        value = {
            "track_samplerate": RATE,
            "duration": d["duration"],
            "bpm": d["live_bpm"],
            "file_bpm": d["file_bpm"],
            "beat_prev": prev * 2.0 * RATE,
            "beat_next": (prev + period) * 2.0 * RATE,
            "beat_distance": (seconds - prev) / period,
            "playposition": seconds / d["duration"],
            "beatjump_size": 4.0,
        }[key]
        self.now += self.latency
        return value

    def set(self, group: str, key: str, value: float) -> None:
        self.writes.append((group, key, value))
        d = self.decks[group]
        period = 60.0 / d["file_bpm"]
        if key.startswith("beatjump_") and key.endswith(("_forward", "_backward")):
            size = key[len("beatjump_"):].rsplit("_", 1)[0]
            beats = float(size) if size not in ("", "forward", "backward") else self.extra.get((group, "beatjump_size"), 4.0)
            sign = 1.0 if key.endswith("_forward") else -1.0
            d["start_seconds"] = self.seconds(group) + sign * beats * period
            d["start_time"] = self.now
        elif key in ("beatjump_forward", "beatjump_backward"):
            beats = self.extra.get((group, "beatjump_size"), 4.0)
            sign = 1.0 if key == "beatjump_forward" else -1.0
            d["start_seconds"] = self.seconds(group) + sign * beats * period
            d["start_time"] = self.now
        elif key == "beatjump_size":
            self.extra[(group, key)] = value


def started(*, out_bpm=90.0, in_bpm=90.0, in_file_bpm=None, out_first=0.5, in_first=0.24,
            anchor_beat=400, cue_beat=0, in_offset_beats=0.0, anchor_offset_beats=0.0,
            elapsed=0.4, late=0.03):
    """A blend ``elapsed`` seconds after its anchor.

    ``anchor_offset_beats``: the real anchor beat minus the planned one.
    ``in_offset_beats``: how far ahead of plan the incoming deck is.
    ``late``: fraction of an outgoing beat by which the start command lagged.
    """
    world = Decks()
    in_file_bpm = in_file_bpm or in_bpm
    out_period = 60.0 / out_bpm
    in_period = 60.0 / in_file_bpm
    ratio = in_bpm / out_bpm
    anchor_time = world.now + late * out_period
    # outgoing: at its (real) anchor beat when the world starts
    world.add(OUT, file_bpm=out_bpm, first=out_first,
              seconds=out_first + (anchor_beat + anchor_offset_beats) * out_period)
    # incoming: in phase with the outgoing, ``in_offset_beats`` ahead of plan
    world.add(IN, file_bpm=in_file_bpm, live_bpm=in_bpm, first=in_first,
              seconds=in_first + (cue_beat + in_offset_beats) * in_period)
    world.now += elapsed
    planned = out_first + anchor_beat * out_period
    cue = in_first + cue_beat * in_period
    return world, planned, cue, anchor_time, ratio


def check(world, planned, cue, anchor_time, *, guarded=True, jump=0.0, nudge_ms=0.0):
    measured = landing.measure(
        world, out_group=OUT, in_group=IN, planned_anchor_seconds=planned, cue_grid_seconds=cue,
        jump_beats=jump, nudge_ms=nudge_ms, anchor_time=anchor_time, clock=world.clock,
    )
    return measured, landing.judge(measured, guarded=guarded)


class LandingMeasureTest(TestCase):
    def test_a_start_that_lands_as_planned_reads_on_plan(self):
        world, planned, cue, at, _ = started()
        measured, verdict = check(world, planned, cue, at)
        self.assertEqual(verdict["status"], "on_plan")
        self.assertEqual(verdict["correction_beats"], 0.0)
        self.assertEqual(measured["anchor_slip"], 0)
        self.assertAlmostEqual(measured["start_slip"], 0.0, places=2)
        self.assertAlmostEqual(measured["anchor_late_beats"], 0.03, places=2)

    def test_a_song_parked_one_beat_early_is_one_beat_late_and_jumps_forward(self):
        # The 2026-12-23 fault: the deck sat on Mixxx's intro marker, one beat before its cue.
        world, planned, cue, at, _ = started(in_offset_beats=-1.0)
        measured, verdict = check(world, planned, cue, at)
        self.assertEqual(verdict["status"], "slipped")
        self.assertEqual(verdict["correction_beats"], 1.0)
        self.assertIn("late", verdict["detail"])
        self.assertAlmostEqual(measured["start_slip"], 1.0, places=2)

    def test_a_song_parked_one_beat_late_jumps_back(self):
        world, planned, cue, at, _ = started(in_offset_beats=1.0)
        measured, verdict = check(world, planned, cue, at)
        self.assertEqual(verdict["correction_beats"], -1.0)
        self.assertEqual(
            landing.repair_beats(verdict, measured, incoming_beat_seconds=60 / 90.0, guarded=True), -1.0)

    def test_a_planned_one_beat_jump_that_was_made_reads_on_plan(self):
        world, planned, cue, at, _ = started(in_offset_beats=1.0)
        _, verdict = check(world, planned, cue, at, jump=1.0)
        self.assertEqual(verdict["status"], "on_plan")

    def test_a_planned_jump_that_was_lost_is_repaired(self):
        world, planned, cue, at, _ = started(in_offset_beats=0.0)
        _, verdict = check(world, planned, cue, at, jump=1.0)
        self.assertEqual((verdict["status"], verdict["correction_beats"]), ("slipped", 1.0))

    def test_a_planned_jump_made_twice_is_taken_back(self):
        world, planned, cue, at, _ = started(in_offset_beats=2.0)
        _, verdict = check(world, planned, cue, at, jump=1.0)
        self.assertEqual((verdict["status"], verdict["correction_beats"]), ("slipped", -1.0))

    def test_a_ride_the_bar_guard_shortened_by_a_bar_is_not_a_slip(self):
        world, planned, cue, at, _ = started(anchor_offset_beats=-4.0)
        measured, verdict = check(world, planned, cue, at)
        self.assertEqual(measured["anchor_slip"], -4)
        self.assertEqual(verdict["status"], "on_plan")

    def test_a_missed_anchor_beat_is_repaired_only_under_the_bar_guard(self):
        # The anchor came one outgoing beat late; the incoming started cleanly on it.
        world, planned, cue, at, _ = started(anchor_offset_beats=1.0)
        measured, guarded = check(world, planned, cue, at, guarded=True)
        self.assertEqual(measured["anchor_slip"], 1)
        self.assertAlmostEqual(measured["start_slip"], 0.0, places=2)
        self.assertEqual((guarded["status"], guarded["correction_beats"]), ("slipped", 1.0))
        _, unguarded = check(world, planned, cue, at, guarded=False)
        self.assertEqual(unguarded["status"], "on_plan")

    def test_half_a_bar_out_is_repaired_forward(self):
        world, planned, cue, at, _ = started(anchor_offset_beats=2.0)
        _, verdict = check(world, planned, cue, at)
        self.assertEqual((verdict["status"], verdict["correction_beats"]), ("slipped", 2.0))

    def test_a_millisecond_nudge_is_not_mistaken_for_a_slip(self):
        period = 60.0 / 90.0
        world, planned, cue, at, _ = started(in_offset_beats=0.110 / period)
        _, plain = check(world, planned, cue, at)
        self.assertEqual(plain["status"], "on_plan")  # 0.165 of a beat rounds to the same beat
        measured, nudged = check(world, planned, cue, at, nudge_ms=110.0)
        self.assertEqual(nudged["status"], "on_plan")
        self.assertAlmostEqual(measured["start_slip"], 0.0, places=2)

    def test_a_slip_that_is_not_a_whole_beat_is_left_alone(self):
        world, planned, cue, at, _ = started(in_offset_beats=-0.45)
        _, verdict = check(world, planned, cue, at)
        self.assertEqual((verdict["status"], verdict["correction_beats"]), ("unclear", 0.0))

    def test_incoming_double_time_grid_one_grid_beat_out_is_half_a_real_beat(self):
        # Firm Family: a 170 BPM grid on an 85 BPM song.
        world, planned, cue, at, ratio = started(out_bpm=85.0, in_bpm=170.0, in_first=0.0441,
                                                 cue_beat=1, in_offset_beats=-1.0)
        self.assertEqual(ratio, 2.0)
        measured, verdict = check(world, planned, cue, at)
        self.assertEqual(measured["ratio"], 2.0)
        self.assertEqual((verdict["status"], verdict["correction_beats"]), ("slipped", 1.0))

    def test_incoming_double_time_grid_on_plan(self):
        world, planned, cue, at, _ = started(out_bpm=85.0, in_bpm=170.0, in_first=0.0441, cue_beat=1)
        _, verdict = check(world, planned, cue, at)
        self.assertEqual(verdict["status"], "on_plan")

    def test_outgoing_double_time_grid_missed_edge_is_half_an_incoming_beat(self):
        world, planned, cue, at, ratio = started(out_bpm=170.0, in_bpm=85.0, anchor_beat=642,
                                                 anchor_offset_beats=1.0)
        self.assertEqual(ratio, 0.5)
        _, verdict = check(world, planned, cue, at)
        self.assertEqual((verdict["status"], verdict["correction_beats"]), ("slipped", 0.5))

    def test_outgoing_double_time_grid_whole_guard_step_is_not_a_slip(self):
        world, planned, cue, at, _ = started(out_bpm=170.0, in_bpm=85.0, anchor_beat=642,
                                             anchor_offset_beats=-4.0)
        _, verdict = check(world, planned, cue, at)
        self.assertEqual(verdict["status"], "on_plan")

    def test_synced_tempo_with_a_different_file_tempo_still_measures(self):
        # incoming is a 93.9 BPM file played at the outgoing's 91.7
        world, planned, cue, at, _ = started(out_bpm=91.7, in_bpm=91.7, in_file_bpm=93.9,
                                             in_offset_beats=-1.0)
        _, verdict = check(world, planned, cue, at)
        self.assertEqual((verdict["status"], verdict["correction_beats"]), ("slipped", 1.0))

    def test_unlocked_tempos_are_not_judged(self):
        world, planned, cue, at, _ = started(out_bpm=90.0, in_bpm=97.0)
        measured, verdict = check(world, planned, cue, at)
        self.assertFalse(measured["locked"])
        self.assertEqual((verdict["status"], verdict["correction_beats"]), ("not_locked", 0.0))

    def test_without_a_planned_anchor_the_start_itself_is_still_judged(self):
        world, _, cue, at, _ = started(in_offset_beats=-1.0, anchor_offset_beats=3.0)
        measured = landing.measure(world, out_group=OUT, in_group=IN, planned_anchor_seconds=None,
                                   cue_grid_seconds=cue, anchor_time=at, clock=world.clock)
        self.assertIsNone(measured["total_slip"])
        verdict = landing.judge(measured, guarded=False)
        self.assertEqual((verdict["status"], verdict["correction_beats"]), ("slipped", 1.0))

    def test_a_deck_that_cannot_be_read_is_not_measured_and_nothing_is_written(self):
        class Bare:
            writes: list = []

            def get(self, group, key):
                return 0.0

            def set(self, *args):
                self.writes.append(args)

        bare = Bare()
        measured = landing.measure(bare, out_group=OUT, in_group=IN, planned_anchor_seconds=10.0,
                                   cue_grid_seconds=0.2, anchor_time=0.0)
        self.assertIsNone(measured)
        self.assertEqual(landing.judge(measured, guarded=True)["status"], "not_measured")
        self.assertEqual(bare.writes, [])

    def test_a_read_that_raises_is_not_measured(self):
        class Broken:
            def get(self, group, key):
                raise OSError("control connection lost")

        self.assertIsNone(landing.deck_clock(Broken(), OUT))
        self.assertIsNone(landing.parked_cue(Broken(), IN, 0.5))

    def test_a_beat_passing_between_reads_is_read_again(self):
        world, planned, cue, at, _ = started(elapsed=0.4)
        # Put the outgoing deck a hair before a beat, so the slow reads cross it.
        world.latency = 0.004
        period = 60.0 / 90.0
        d = world.decks[OUT]
        d["start_seconds"] = d["first"] + 420 * period - 0.006
        d["start_time"] = world.now
        clock = landing.deck_clock(world, OUT, clock=world.clock)
        self.assertIsNotNone(clock)
        # where the deck was at the instant the clock says it read it
        expected = d["start_seconds"] + (clock["at"] - d["start_time"])
        self.assertAlmostEqual(clock["seconds"], expected, delta=0.006)
        self.assertGreater(clock["seconds"], d["first"] + 420 * period)  # past the beat, not a beat behind

    def test_slow_reads_are_refused_rather_than_trusted(self):
        world, planned, cue, at, _ = started()
        world.latency = 0.05  # 50 ms per read: the two decks are not one instant
        self.assertIsNone(landing.measure(world, out_group=OUT, in_group=IN, planned_anchor_seconds=planned,
                                          cue_grid_seconds=cue, anchor_time=at, clock=world.clock))


class LandingRepairTest(TestCase):
    def test_repair_jump_moves_the_incoming_deck_back_onto_plan(self):
        world, planned, cue, at, _ = started(in_offset_beats=-1.0)
        measured, verdict = check(world, planned, cue, at)
        beats = landing.repair_beats(verdict, measured, incoming_beat_seconds=60 / 90.0, guarded=True)
        landing.jump(world, IN, beats, sleep=lambda s: None)
        self.assertEqual(world.writes, [(IN, "beatjump_1_forward", 1)])
        _, after = check(world, planned, cue, at)
        self.assertEqual(after["status"], "on_plan")

    def test_direct_jump_controls_for_common_sizes(self):
        world, *_ = started()
        for beats, key in ((0.5, "beatjump_0.5_forward"), (2.0, "beatjump_2_forward"),
                           (-1.0, "beatjump_1_backward"), (4.0, "beatjump_4_forward")):
            world.writes.clear()
            landing.jump(world, IN, beats, sleep=lambda s: None)
            self.assertEqual(world.writes, [(IN, key, 1)])

    def test_an_odd_size_uses_the_jump_size_control_and_puts_it_back(self):
        world, *_ = started()
        landing.jump(world, IN, 3.0, sleep=lambda s: None)
        self.assertEqual(world.writes, [(IN, "beatjump_size", 3.0), (IN, "beatjump_forward", 1),
                                        (IN, "beatjump_size", 4.0)])

    def test_no_jump_for_zero(self):
        world, *_ = started()
        landing.jump(world, IN, 0.0)
        self.assertEqual(world.writes, [])

    def test_a_backward_repair_off_the_front_of_the_file_goes_forward_a_bar_under_the_guard(self):
        # The anchor came a beat early: the incoming should be a beat further back,
        # which would be before the start of the file.
        world, planned, cue, at, _ = started(anchor_offset_beats=-1.0, elapsed=0.2)
        measured, verdict = check(world, planned, cue, at)
        self.assertEqual(verdict["correction_beats"], -1.0)
        self.assertEqual(
            landing.repair_beats(verdict, measured, incoming_beat_seconds=60 / 90.0, guarded=True), 3.0)

    def test_a_backward_repair_off_the_front_is_left_alone_without_the_guard(self):
        world, planned, cue, at, _ = started(in_offset_beats=1.0, elapsed=0.2)
        measured, verdict = check(world, planned, cue, at, guarded=False)
        self.assertEqual(verdict["correction_beats"], -1.0)
        measured = {**measured, "incoming_seconds": 0.3}
        self.assertEqual(
            landing.repair_beats(verdict, measured, incoming_beat_seconds=60 / 90.0, guarded=False), 0.0)

    def test_a_slip_further_than_a_repair_goes_is_left_alone(self):
        world, planned, cue, at, _ = started(in_offset_beats=-6.0)
        _, verdict = check(world, planned, cue, at, guarded=False)
        self.assertEqual((verdict["status"], verdict["correction_beats"]), ("unclear", 0.0))


class ParkedCueTest(TestCase):
    def test_a_cue_on_a_grid_beat_names_that_beat(self):
        world = Decks()
        world.add(IN, file_bpm=90.0, first=0.5973, seconds=0.5973, playing=False)
        parked = landing.parked_cue(world, IN, 0.5973)
        self.assertAlmostEqual(parked["grid_beat_seconds"], 0.5973, places=4)
        self.assertAlmostEqual(parked["actual_seconds"], 0.5973, places=4)

    def test_a_deck_parked_one_beat_early_still_names_the_requested_beat(self):
        world = Decks()
        period = 60.0 / 90.0
        world.add(IN, file_bpm=90.0, first=0.5973, seconds=0.5973 - period, playing=False)
        parked = landing.parked_cue(world, IN, 0.5973)
        self.assertAlmostEqual(parked["grid_beat_seconds"], 0.5973, places=4)
        self.assertAlmostEqual(parked["actual_seconds"], 0.5973 - period, places=4)

    def test_a_cue_between_beats_names_no_beat(self):
        # Say I: a 0:00 request 0.39 of a beat after grid beat -1.
        world = Decks()
        world.add(IN, file_bpm=100.0, first=0.3686, seconds=0.0, playing=False)
        parked = landing.parked_cue(world, IN, 0.0)
        self.assertIsNone(parked["grid_beat_seconds"])
        self.assertAlmostEqual(abs(parked["off_grid_beats"]), 0.386, places=2)


class LandingWordsTest(TestCase):
    def test_mode_defaults_to_fix_and_ignores_junk(self):
        self.assertEqual(landing.mode("check"), "check")
        self.assertEqual(landing.mode("OFF"), "off")
        self.assertEqual(landing.mode("sideways"), "fix")

    def test_lines_are_plain(self):
        on_plan = landing.describe({"status": "on_plan", "correction_beats": 0.0, "detail": ""}, to_deck=2)
        self.assertEqual(on_plan, "  landing: deck 2 came in on its planned beat")
        slipped = {"status": "slipped", "correction_beats": 1.0, "detail": "1 beat late against the start"}
        self.assertIn("jumped it 1 beat forward before the fade", landing.describe(slipped, to_deck=2, repaired=True))
        self.assertIn("WARNING", landing.describe(slipped, to_deck=2, repaired=False))
