"""The runner parks a cue exactly and checks the landing before it fades.

Root cause found 2026-12-23: about one load in forty, Mixxx re-seeks a freshly
loaded deck to its own beat-snapped intro marker just after the runner's cue
seek. The runner accepted any position within a second as "verified", so the
song then came in exactly one beat early. These tests pin the two guards.
"""
import io
import json
import os
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from hands import run_mix_plan as runner
from hands.run_log import RunLog, open_run_log
from tests.test_landing import IN, OUT, Decks


class DriftingDeck:
    """A stopped deck that Mixxx moves off the cue once, some reads after the seek."""

    def __init__(self, *, duration=281.0, moves_to=None, after_reads=2, sticky=False):
        self.duration = duration
        self.position = 0.9
        self.moves_to = moves_to
        self.after_reads = after_reads
        self.sticky = sticky  # every seek ends up displaced, for ever
        self.reads = 0
        self.writes = []

    def get(self, group, key):
        if key == "duration":
            return self.duration
        if key == "playposition":
            self.reads += 1
            if self.moves_to is not None and self.reads == self.after_reads:
                self.position = self.moves_to / self.duration
                if not self.sticky:
                    self.moves_to = None
            return self.position
        return 0.0

    def set(self, group, key, value):
        self.writes.append((group, key, value))
        if key == "playposition":
            self.position = value
            if self.sticky and self.moves_to is not None:
                self.position = self.moves_to / self.duration


class CueParkingTest(TestCase):
    def test_a_deck_moved_one_beat_off_its_cue_after_loading_is_put_back(self):
        # Street Dreams, 2026-12-23: cue 0.5973 s, found parked at -0.0626 s, one beat early,
        # about 70 ms after the seek. The half-second hold is what catches it.
        deck = DriftingDeck(moves_to=-0.0626)
        out = io.StringIO()
        clock = [0.0]

        def sleep(seconds):
            clock[0] += seconds

        with patch("hands.run_mix_plan.time.sleep", side_effect=sleep), \
                patch("hands.run_mix_plan.time.monotonic", side_effect=lambda: clock[0]), redirect_stdout(out):
            position, label = runner.cue_deck(deck, 2, cue_seconds=0.5973, duration=281.0)
        self.assertAlmostEqual(position * 281.0, 0.5973, places=4)
        seeks = [w for w in deck.writes if w[1] == "playposition"]
        self.assertEqual(len(seeks), 2)  # the first seek, and the one that puts it back
        self.assertIn("put back", out.getvalue())
        self.assertIn("verified at 0.60s", label)

    def test_a_cue_that_holds_is_sought_once_and_says_nothing(self):
        deck = DriftingDeck()
        out = io.StringIO()
        with patch("hands.run_mix_plan.time.sleep"), redirect_stdout(out):
            position, _ = runner.cue_deck(deck, 2, cue_seconds=0.5973, duration=281.0, settle_s=0.0)
        self.assertAlmostEqual(position * 281.0, 0.5973, places=6)
        self.assertEqual(len(deck.writes), 1)
        self.assertEqual(out.getvalue(), "")

    def test_a_deck_one_beat_off_is_no_longer_called_verified(self):
        # Before: anything within a second of the cue passed. 0.66 s is one beat at 91 BPM.
        deck = DriftingDeck(moves_to=-0.0626, after_reads=1, sticky=True)
        out = io.StringIO()
        with patch("hands.run_mix_plan.time.sleep"), redirect_stdout(out):
            position, _ = runner.cue_deck(deck, 2, cue_seconds=0.5973, duration=281.0, settle_s=0.0, timeout_s=0.05)
        self.assertAlmostEqual(position * 281.0, -0.0626, places=4)  # reported truthfully
        self.assertIn("WARNING", out.getvalue())
        self.assertIn("not its cue", out.getvalue())
        self.assertGreater(len(deck.writes), 1)  # it kept trying rather than accepting it

    def test_a_cue_given_as_a_fraction_keeps_its_loose_check(self):
        deck = DriftingDeck(moves_to=0.1 * 281.0 + 0.4, after_reads=1, sticky=True)
        with patch("hands.run_mix_plan.time.sleep"):
            runner.cue_deck(deck, 2, cue_fraction=0.1, duration=281.0, settle_s=0.0, timeout_s=0.05)
        self.assertEqual(len(deck.writes), 1)

    def test_the_tolerance_is_a_small_part_of_a_beat(self):
        # 12 ms is under 4% of a beat at 180 BPM: no neighbouring beat can pass.
        self.assertLessEqual(runner.CUE_PARK_TOLERANCE_S, 0.02)


class World(Decks):
    """The two-deck simulation, plus the handful of controls a blend touches."""

    def __init__(self):
        super().__init__(latency=0.0005)
        self.values = {("[Master]", "crossfader"): -1.0}
        self.dropped = set()

    def get(self, group, key):
        if group in self.decks and key in {
            "track_samplerate", "duration", "bpm", "file_bpm", "beat_prev", "beat_next",
            "beat_distance", "playposition", "beatjump_size",
        }:
            return super().get(group, key)
        return self.values.get((group, key), 0.0)

    def set(self, group, key, value):
        if key in self.dropped:
            self.writes.append((group, key, "DROPPED"))
            return
        if group in self.decks and key == "play":
            d = self.decks[group]
            d["start_seconds"] = self.seconds(group)
            d["start_time"] = self.now
            d["playing"] = bool(value)
            self.writes.append((group, key, value))
            return
        if group in self.decks and key == "beatsync":
            # tempo to the other deck's, phase to the nearest beat (what Mixxx does)
            other = self.decks[OUT if group == IN else IN]
            d = self.decks[group]
            d["start_seconds"] = self.seconds(group)
            d["start_time"] = self.now
            d["live_bpm"] = other["live_bpm"]
            period = 60.0 / d["file_bpm"]
            mine = ((d["start_seconds"] - d["first"]) / period) % 1.0
            theirs = self.beat(OUT if group == IN else IN) % 1.0
            d["start_seconds"] += ((theirs - mine + 0.5) % 1.0 - 0.5) * period
            self.writes.append((group, key, value))
            return
        if group in self.decks and key.startswith("beatjump"):
            return super().set(group, key, value)
        self.values[(group, key)] = value
        self.writes.append((group, key, value))


def blend_world(*, parked_beats_off=0.0, out_bpm=90.0, in_file_bpm=93.9, anchor_beat=400):
    """Outgoing deck just before its planned anchor; incoming parked on (or off) its cue."""
    world = World()
    out_first, in_first, cue_beat = 0.5, 0.5973, 0
    out_period, in_period = 60.0 / out_bpm, 60.0 / in_file_bpm
    world.add(OUT, file_bpm=out_bpm, first=out_first, seconds=out_first + (anchor_beat - 0.3) * out_period)
    cue = in_first + cue_beat * in_period
    world.add(IN, file_bpm=in_file_bpm, first=in_first, seconds=cue + parked_beats_off * in_period, playing=False)
    world.values[(OUT, "bpm")] = out_bpm
    phase_anchor = {"grid_bpm": out_bpm, "first_beat_seconds": out_first,
                    "planned_anchor_beat_index": anchor_beat, "target_beat_mod4": anchor_beat % 4}
    # what load_deck would have noted: requested cue, and where the deck really sits
    world.parked_cues = {2: {"requested_seconds": cue, "actual_seconds": world.seconds(IN),
                             "beat_seconds": in_period, "grid_beat_seconds": cue, "off_grid_beats": 0.0}}
    return world, phase_anchor, cue


def run_blend(world, phase_anchor, *, moves=("sync", "crossfade"), guarded=True, extra=None, log=None):
    event = {"from_deck": 1, "to_deck": 2, "transition_beats": 16, "technique": "smooth_blend",
             "moves": list(moves), "from_track": "A", "to_track": "B", **(extra or {})}

    def wait_for_anchor(port, group, timeout_s=10.0):
        # arrive just after the outgoing deck's next beat, as the real wait does
        period = 60.0 / world.decks[OUT]["live_bpm"]
        to_next = (1.0 - world.beat(OUT) % 1.0) * period
        world.now += to_next + 0.02

    def sleep(seconds):
        world.now += seconds

    out = io.StringIO()
    with patch("hands.run_mix_plan.wait_for_next_beat", side_effect=wait_for_anchor), \
            patch("hands.run_mix_plan.time.sleep", side_effect=sleep), \
            patch("hands.run_mix_plan.time.monotonic", side_effect=lambda: world.now), \
            patch("hands.run_mix_plan.time.perf_counter", side_effect=lambda: world.now), \
            redirect_stdout(out):
        runner.perform_transition(
            world, event, port=9995,
            context={"ride": {"phase_anchor": phase_anchor, "guarded": guarded}, "number": 7, "log": log},
        )
    return out.getvalue()


def incoming_beats_from_plan(world, phase_anchor, cue, jump=0.0):
    """How far the incoming deck is from where the plan puts it, in beats (0 = as planned)."""
    out_period = 60.0 / phase_anchor["grid_bpm"]
    anchor = phase_anchor["first_beat_seconds"] + phase_anchor["planned_anchor_beat_index"] * out_period
    since_anchor = (world.seconds(OUT) - anchor) / out_period
    since_cue = (world.seconds(IN) - cue) / (60.0 / world.decks[IN]["file_bpm"]) - jump
    return since_cue - since_anchor


class LandingInTheBlendTest(TestCase):
    def test_a_normal_start_is_reported_on_plan_and_nothing_extra_is_written(self):
        world, anchor, cue = blend_world()
        text = run_blend(world, anchor)
        self.assertIn("landing: deck 2 came in on its planned beat", text)
        self.assertFalse(any(k.startswith("beatjump") for _, k, _ in world.writes))
        self.assertAlmostEqual(incoming_beats_from_plan(world, anchor, cue), 0.0, places=2)

    def test_a_song_parked_one_beat_early_is_jumped_back_onto_plan_before_the_fade(self):
        world, anchor, cue = blend_world(parked_beats_off=-1.0)
        text = run_blend(world, anchor)
        self.assertIn("1 beat late", text)
        self.assertIn("jumped it 1 beat forward before the fade", text)
        self.assertIn("it was parked at", text)
        keys = [k for g, k, _ in world.writes]
        jump_at = keys.index("beatjump_1_forward")
        first_fade_move = next(i for i, (g, k, _) in enumerate(world.writes) if g == "[Master]" and k == "crossfader")
        self.assertLess(jump_at, first_fade_move)  # repaired while the fader is still closed
        self.assertAlmostEqual(incoming_beats_from_plan(world, anchor, cue), 0.0, places=2)

    def test_the_planned_one_beat_jump_is_made_at_once_and_verified(self):
        world, anchor, cue = blend_world()
        text = run_blend(world, anchor, moves=("sync", "snare_align", "crossfade"))
        self.assertIn("snare-align: jumped incoming deck 2 1 beat", text)
        self.assertIn("came in on its planned beat", text)
        self.assertEqual([k for _, k, _ in world.writes].count("beatjump_1_forward"), 1)
        self.assertAlmostEqual(incoming_beats_from_plan(world, anchor, cue, jump=1.0), 0.0, places=2)

    def test_a_planned_jump_that_mixxx_lost_is_made_again(self):
        world, anchor, cue = blend_world()

        class OneDrop:
            left = 1

        real_set = world.set

        def set_once_dropped(group, key, value):
            if key == "beatjump_1_forward" and OneDrop.left:
                OneDrop.left -= 1
                world.writes.append((group, key, "LOST"))
                return
            real_set(group, key, value)

        world.set = set_once_dropped
        text = run_blend(world, anchor, moves=("sync", "snare_align", "crossfade"))
        self.assertIn("jumped it 1 beat forward before the fade", text)
        self.assertAlmostEqual(incoming_beats_from_plan(world, anchor, cue, jump=1.0), 0.0, places=2)

    def test_a_planned_jump_cancelled_by_a_song_parked_a_beat_early_is_caught(self):
        # What the 0.6 s pause of 2026-12-21 was really chasing.
        world, anchor, cue = blend_world(parked_beats_off=-1.0)
        text = run_blend(world, anchor, moves=("sync", "snare_align", "crossfade"))
        self.assertIn("jumped it 1 beat forward before the fade", text)
        self.assertAlmostEqual(incoming_beats_from_plan(world, anchor, cue, jump=1.0), 0.0, places=2)

    def test_check_mode_reports_but_does_not_jump(self):
        world, anchor, cue = blend_world(parked_beats_off=-1.0)
        text = run_blend(world, anchor, extra={"landing": "check"})
        self.assertIn("1 beat late", text)
        self.assertIn("(not repaired)", text)
        self.assertFalse(any(k.startswith("beatjump") for _, k, _ in world.writes))

    def test_off_mode_reads_nothing(self):
        world, anchor, cue = blend_world(parked_beats_off=-1.0)
        text = run_blend(world, anchor, extra={"landing": "off"})
        self.assertNotIn("landing:", text)
        self.assertFalse(any(k.startswith("beatjump") for _, k, _ in world.writes))

    def test_an_environment_switch_turns_it_off_too(self):
        world, anchor, cue = blend_world(parked_beats_off=-1.0)
        with patch.dict(os.environ, {"CLAWDJ_LANDING": "off"}):
            text = run_blend(world, anchor)
        self.assertNotIn("landing:", text)

    def test_a_blend_without_sync_is_not_judged(self):
        world, anchor, cue = blend_world(parked_beats_off=-1.0)
        text = run_blend(world, anchor, moves=("rate_nudge_in", "crossfade"))
        self.assertNotIn("landing:", text)

    def test_a_deck_someone_moved_since_loading_is_judged_from_where_it_is(self):
        world, anchor, cue = blend_world()
        # moved two beats on, deliberately, after the load note was written
        period = 60.0 / world.decks[IN]["file_bpm"]
        world.decks[IN]["start_seconds"] = cue + 2 * period
        text = run_blend(world, anchor)
        self.assertIn("came in on its planned beat", text)
        self.assertFalse(any(k.startswith("beatjump") for _, k, _ in world.writes))

    def test_a_cue_between_beats_is_not_judged(self):
        world, anchor, cue = blend_world()
        period = 60.0 / world.decks[IN]["file_bpm"]
        world.decks[IN]["start_seconds"] = cue - 0.45 * period
        world.parked_cues = {}
        text = run_blend(world, anchor)
        self.assertIn("not judged: its cue is not on a grid beat", text)

    def test_a_blend_after_a_fill_is_judged_on_its_start_only(self):
        # A stutter fill plays out beats before the anchor: the planned anchor no longer applies.
        world, anchor, cue = blend_world(anchor_beat=399)  # the real anchor will be one beat past "planned"
        with patch("hands.run_mix_plan.rust_gesture", return_value=False):
            text = run_blend(world, anchor, moves=("sync", "stutter_fill", "crossfade"))
        self.assertIn("came in on its planned beat", text)
        self.assertFalse(any(k.startswith("beatjump") for _, k, _ in world.writes))

    def test_a_deck_that_cannot_be_read_changes_nothing(self):
        # The plain fakes used across the runner tests report no grid: the check stays out of the way.
        from tests.test_mix_runner import FakeMixxx

        mixxx = FakeMixxx()
        out = io.StringIO()
        with patch("hands.run_mix_plan.wait_for_next_beat"), patch("hands.run_mix_plan.time.sleep"), \
                patch("hands.run_mix_plan.time.monotonic", side_effect=[0.0, 0.0, 30.0, 30.0]), redirect_stdout(out):
            runner.perform_transition(mixxx, {"from_deck": 1, "to_deck": 2, "transition_beats": 16,
                                              "technique": "smooth_blend", "moves": ["sync", "crossfade"]}, port=9995)
        self.assertNotIn("landing:", out.getvalue())
        self.assertEqual([k for _, k, _ in mixxx.writes if k.startswith("beatjump")], [])

    def test_the_landing_is_written_to_the_run_log(self):
        world, anchor, cue = blend_world(parked_beats_off=-1.0)
        with tempfile.TemporaryDirectory() as folder:
            log = RunLog(Path(folder) / "run.jsonl")
            with redirect_stdout(io.StringIO()):
                pass
            run_blend(world, anchor, log=log)
            lines = [json.loads(line) for line in (Path(folder) / "run.jsonl").read_text().splitlines()]
        self.assertEqual(len(lines), 1)
        record = lines[0]
        self.assertEqual((record["kind"], record["transition"], record["status"]), ("landing", 7, "slipped"))
        self.assertEqual(record["correction_beats"], 1.0)
        self.assertTrue(record["repaired"])
        self.assertEqual((record["from"], record["to"]), ("A", "B"))


class RideContextTest(TestCase):
    """Which rides may be judged against their planned anchor."""

    def run_events(self, body_extra=None):
        seen = {}
        events = [
            {"op": "play_body", "deck": 1, "beats": 32, "track": "A", "track_id": "a.mp3",
             "phase_anchor": {"grid_bpm": 90.0, "first_beat_seconds": 0.5,
                              "planned_anchor_beat_index": 400, "target_beat_mod4": 0, "target_beat_parity": 0},
             **(body_extra or {})},
            {"op": "transition", "from_deck": 1, "to_deck": 2, "transition_beats": 16,
             "technique": "smooth_blend", "moves": ["sync", "crossfade"]},
        ]

        class Quiet:
            def get(self, group, key):
                return {"play": 1.0, "bpm": 90.0, "duration": 300.0, "playposition": 0.5}.get(key, 0.0)

            def set(self, *args):
                pass

        def capture(mixxx, event, *, port, context=None):
            seen.update(context or {})

        with patch("hands.run_mix_plan.wait_for_beats"), patch("hands.run_mix_plan.perform_transition", side_effect=capture), \
                patch("hands.run_mix_plan.settle_rate"), patch("hands.run_mix_plan.apply_moves"), \
                redirect_stdout(io.StringIO()):
            runner._run_events_impl(Quiet(), events, {}, port=9995, first_transition=12)
        return seen

    def test_a_plain_ride_under_the_bar_guard_is_judged_against_its_anchor(self):
        seen = self.run_events()
        self.assertTrue(seen["ride"]["guarded"])
        self.assertEqual(seen["ride"]["phase_anchor"]["planned_anchor_beat_index"], 400)
        self.assertEqual(seen["number"], 12)  # numbering continues from --start-at

    def test_a_listener_locked_ride_is_judged_on_its_start_only(self):
        self.assertFalse(self.run_events({"trust_ride_beats": True})["ride"]["guarded"])

    def test_a_ride_with_a_skip_is_judged_on_its_start_only(self):
        seen = self.run_events({"skip_beats": 16, "skip_after_beats": 8})
        self.assertFalse(seen["ride"]["guarded"])


class RunLogTest(TestCase):
    def test_nothing_is_created_until_a_line_is_written(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch.dict(os.environ, {"CLAWDJ_RUN_LOG": ""}, clear=False):
                log = open_run_log({"plan_slug": "hip hop/anthology"}, directory=Path(folder), now=0)
            self.assertEqual(list(Path(folder).iterdir()), [])
            with redirect_stdout(io.StringIO()):
                log.write({"kind": "landing", "status": "on_plan"})
            files = list(Path(folder).iterdir())
            self.assertEqual([f.name for f in files], ["mix-19700101T000000Z-hip-hop-anthology.jsonl"])
            self.assertEqual(json.loads(files[0].read_text())["status"], "on_plan")

    def test_it_can_be_switched_off(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {"CLAWDJ_RUN_LOG": "off"}):
            log = open_run_log({"plan_slug": "x"}, directory=Path(folder))
            log.write({"kind": "landing"})
            self.assertEqual(list(Path(folder).iterdir()), [])

    def test_a_log_that_cannot_be_written_never_raises(self):
        log = RunLog(Path("/nonexistent-volume/claw-dj/run.jsonl"))
        with redirect_stdout(io.StringIO()):
            log.write({"kind": "landing"})
            log.write({"kind": "landing"})
        self.assertIsNone(log.path)


class ComboFailureTest(TestCase):
    """A refused or failed FX handoff no longer ends a long set."""

    EVENT = {"op": "transition", "from_deck": 1, "to_deck": 2, "transition_beats": 16,
             "technique": "fx_combo", "moves": [], "fx_combo": {"recipe": "echo_high_pass"},
             "from_track": "A", "to_track": "B"}

    def decks(self, *, out_playing, in_playing):
        from tests.test_mix_runner import FakeMixxx

        mixxx = FakeMixxx()
        mixxx.values[("[Channel1]", "play")] = 1.0 if out_playing else 0.0
        mixxx.values[("[Channel2]", "play")] = 1.0 if in_playing else 0.0
        mixxx.values[("[Channel1]", "bpm")] = 90.0
        return mixxx

    def perform(self, mixxx, error, mode="continue"):
        out = io.StringIO()
        context = {"combo_failure": mode} if mode else None
        with patch("hands.fx_handoff.perform", side_effect=error), \
                patch("hands.run_mix_plan.wait_for_next_beat"), patch("hands.run_mix_plan.time.sleep"), \
                patch("hands.run_mix_plan.time.monotonic", side_effect=[0.0, 0.0, 30.0, 30.0]), \
                redirect_stdout(out):
            runner.perform_transition(mixxx, dict(self.EVENT), port=9995, context=context)
        return out.getvalue()

    def test_a_handoff_refused_before_it_touched_anything_becomes_a_plain_gentle_blend(self):
        mixxx = self.decks(out_playing=True, in_playing=False)
        text = self.perform(mixxx, ValueError("Incoming cue changed; no guessed repair"))
        self.assertIn("FX handoff not performed", text)
        self.assertIn("plain 16-count blend instead", text)
        self.assertIn(("[Channel2]", "play", 1), mixxx.writes)
        self.assertIn(("[Channel2]", "beatsync", 1), mixxx.writes)
        self.assertIn(("[Channel1]", "play", 0), mixxx.writes)   # the outgoing song is faded out, then stopped
        self.assertEqual(mixxx.values[("[Master]", "crossfader")], 1.0)

    def test_a_handoff_that_stopped_both_decks_restarts_the_incoming_song(self):
        mixxx = self.decks(out_playing=False, in_playing=False)
        text = self.perform(mixxx, RuntimeError("late handoff acknowledgement"))
        self.assertIn("both decks had been stopped; started deck 2", text)
        self.assertEqual(mixxx.writes[-1], ("[Channel2]", "play", 1))
        self.assertIn(("[Channel2]", "mute", 0), mixxx.writes)
        self.assertEqual(mixxx.values[("[Master]", "crossfader")], 1.0)
        self.assertNotIn(("[Channel2]", "beatsync", 1), mixxx.writes)  # no effect retried, no guessed timing

    def test_an_incoming_song_already_playing_is_left_to_play(self):
        mixxx = self.decks(out_playing=False, in_playing=True)
        text = self.perform(mixxx, RuntimeError("Handoff transport completion unverified"))
        self.assertIn("already playing", text)
        self.assertNotIn(("[Channel2]", "play", 1), mixxx.writes)

    def test_an_audition_or_any_direct_call_still_stops_on_a_failed_combo(self):
        # Only the full-mix command asks to carry on; a failure must not hide behind a blend.
        mixxx = self.decks(out_playing=True, in_playing=False)
        with self.assertRaises(ValueError):
            self.perform(mixxx, ValueError("refused"), mode=None)
        self.assertEqual(mixxx.writes, [])
        self.assertEqual(runner.combo_failure_mode(), "stop")
        self.assertEqual(runner.combo_failure_mode("continue"), "continue")
        self.assertEqual(runner.combo_failure_mode("whatever"), "stop")

    def test_a_recovery_that_fails_raises_the_original_error(self):
        class Dead:
            def get(self, group, key):
                raise OSError("control connection lost")

            def set(self, *args):
                raise OSError("control connection lost")

        out = io.StringIO()
        with patch("hands.fx_handoff.perform", side_effect=RuntimeError("combo failed")), redirect_stdout(out):
            with self.assertRaises(RuntimeError) as raised:
                runner.perform_transition(Dead(), dict(self.EVENT), port=9995, context={"combo_failure": "continue"})
        self.assertIn("combo failed", str(raised.exception))
        self.assertIn("could not carry on", out.getvalue())


class FillKeepsTheBarTest(TestCase):
    def beats_waited(self, moves):
        from tests.test_mix_runner import FakeMixxx

        mixxx = FakeMixxx()
        with patch("hands.run_mix_plan.rust_gesture", return_value=True), \
                patch("hands.run_mix_plan.wait_for_next_beat") as wait, patch("hands.run_mix_plan.time.sleep"), \
                patch("hands.run_mix_plan.time.monotonic", side_effect=[0.0, 0.0, 30.0, 30.0]), \
                redirect_stdout(io.StringIO()):
            runner.perform_transition(mixxx, {"from_deck": 1, "to_deck": 2, "transition_beats": 16,
                                              "technique": "smooth_blend", "moves": list(moves)}, port=9995)
        return wait.call_count

    def test_a_censor_fill_is_padded_to_a_whole_bar_before_the_anchor(self):
        # gesture: 1 beat + 2 reversed. Plus the padding beat and the anchor: 4 past the plan, not 3.
        self.assertEqual(self.beats_waited(("sync", "censor_fill", "crossfade")), 2)

    def test_a_stutter_fill_already_takes_a_whole_bar(self):
        self.assertEqual(self.beats_waited(("sync", "stutter_fill", "crossfade")), 1)

    def test_a_plain_blend_waits_only_for_its_anchor(self):
        self.assertEqual(self.beats_waited(("sync", "crossfade")), 1)
