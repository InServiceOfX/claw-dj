"""An FX handoff inside a long set: it may fail, the set may not.

Fake controls only; nothing here connects to Mixxx or plays anything.
"""
from __future__ import annotations

import io
from contextlib import contextmanager, redirect_stdout
from unittest import TestCase
from unittest.mock import Mock, patch

from hands import run_mix_plan as runner
from hands.run_mix_plan import CueVerificationError
from tests.test_mix_runner import FakeMixxx

ANCHOR = {"grid_bpm": 90.0, "first_beat_seconds": 0.5, "planned_anchor_beat_index": 280,
          "target_beat_mod4": 0, "target_beat_parity": 0}
ORIGINAL = {"op": "transition", "from_deck": 2, "to_deck": 1, "technique": "standard_blend",
            "transition_beats": 24, "moves": ["sync", "snare_align", "eq_dip_out_mid", "crossfade", "eq_restore"],
            "showcase_move": "bass_swap", "author": "agent", "from_track": "A", "to_track": "B"}
COMBO = {"op": "transition", "from_deck": 2, "to_deck": 1, "technique": "echo_filter_exit",
         "transition_beats": 16, "moves": ["eq_restore"], "from_track": "A", "to_track": "B",
         "fx_combo": {"name": "echo_high_pass", "entry_after_fade": True},
         "outgoing_phase_anchor": {**ANCHOR, "planned_anchor_beat_index": 279},
         "fx_combo_fallback": {**ORIGINAL, "phase_anchor": dict(ANCHOR)}}


def decks(*, out_playing=True, in_playing=False):
    mixxx = FakeMixxx()
    mixxx.values[("[Channel2]", "play")] = 1.0 if out_playing else 0.0
    mixxx.values[("[Channel1]", "play")] = 1.0 if in_playing else 0.0
    return mixxx


class OriginalBlendFallbackTest(TestCase):
    def carry_on(self, event, *, wait=None):
        mixxx, out = decks(), io.StringIO()
        with patch.object(runner, "perform_transition") as blend, \
                patch.object(runner, "wait_for_source_anchor", side_effect=wait) as waited, redirect_stdout(out):
            runner.carry_on_after_failed_combo(
                mixxx, event, ValueError("refused"), port=9995,
                context={"combo_failure": "continue", "number": 36, "ride": {"phase_anchor": None, "guarded": False}},
            )
        return blend, waited, out.getvalue()

    def test_a_refused_handoff_plays_the_blend_the_transition_was_before(self):
        blend, waited, text = self.carry_on(dict(COMBO))
        plain = blend.call_args.args[1]
        # the saved recipe, move for move: the one-beat snare jump is not lost
        self.assertEqual(plain["moves"], ORIGINAL["moves"])
        self.assertEqual((plain["technique"], plain["transition_beats"]), ("standard_blend", 24))
        for gone in ("fx_combo", "fx_combo_fallback", "phase_anchor", "outgoing_phase_anchor"):
            self.assertNotIn(gone, plain)
        self.assertIn("its original 24-count blend instead", text)
        # it waits for the beat that blend was planned on, not the handoff's own start
        self.assertEqual(waited.call_args.args[1]["phase_anchor"]["planned_anchor_beat_index"], 280)
        self.assertEqual(waited.call_args.args[1]["deck"], 2)
        # and the start is judged against that beat, so a late one is put back on its bar
        context = blend.call_args.kwargs["context"]
        self.assertEqual(context["ride"], {"phase_anchor": ANCHOR, "guarded": True})
        self.assertEqual((context["number"], context["combo_failure"]), (36, "continue"))

    def test_a_planned_beat_already_passed_does_not_stop_the_blend(self):
        blend, _, text = self.carry_on(dict(COMBO), wait=CueVerificationError("source-clock fade anchor already missed"))
        self.assertEqual(blend.call_count, 1)
        self.assertIn("not waiting for the planned beat", text)
        self.assertTrue(blend.call_args.kwargs["context"]["ride"]["guarded"])

    def test_without_a_saved_blend_a_plain_gentle_one_starts_on_the_planned_beat(self):
        event = {k: v for k, v in COMBO.items() if k != "fx_combo_fallback"}
        blend, waited, text = self.carry_on(event)
        plain = blend.call_args.args[1]
        self.assertEqual(plain["moves"], ["sync", "crossfade"])
        self.assertEqual(plain["transition_beats"], 16)
        self.assertNotIn("fx_combo", plain)
        self.assertIn("plain 16-count blend instead", text)
        # the handoff got ready early: this blend starts on the beat the handoff was planned for
        self.assertEqual(waited.call_args.args[1]["phase_anchor"]["planned_anchor_beat_index"], 279)
        self.assertEqual(blend.call_args.kwargs["context"]["ride"], {"phase_anchor": COMBO["outgoing_phase_anchor"], "guarded": True})

    def test_a_saved_blend_shorter_than_sixteen_counts_is_lengthened(self):
        event = dict(COMBO, fx_combo_fallback={**ORIGINAL, "transition_beats": 8})
        blend, _, _ = self.carry_on(event)
        self.assertEqual(blend.call_args.args[1]["transition_beats"], 16)

    def test_only_a_long_set_asks_the_handoff_to_leave_the_outgoing_playing(self):
        for mode, expected in (("continue", True), ("stop", False), (None, False)):
            handoff = Mock(return_value=None)
            with patch("hands.fx_handoff.perform", handoff):
                runner.perform_transition(decks(), dict(COMBO), port=9995,
                                          context={"combo_failure": mode} if mode else None)
            self.assertIs(handoff.call_args.kwargs["keep_outgoing_on_refusal"], expected, msg=str(mode))


class StartUpTest(TestCase):
    EVENTS = [{"op": "start", "deck": 1}, dict(COMBO), {"op": "stop_all"}]

    @contextmanager
    def refusing_session(self, *args):
        raise ValueError("Combo1 reserved unit must start EMPTY; no effect replacement")
        yield  # pragma: no cover

    def test_a_long_set_starts_even_when_the_effect_unit_cannot_be_reserved(self):
        out = io.StringIO()
        with patch("hands.fx_handoff.session_for_events", self.refusing_session), \
                patch.object(runner, "_run_events_impl") as play, redirect_stdout(out):
            runner._run_events(FakeMixxx(), self.EVENTS, {}, port=9995, combo_failure="continue")
        self.assertEqual(play.call_count, 1)
        self.assertIn("FX handoffs are off for this run", out.getvalue())
        self.assertIn("must start EMPTY", out.getvalue())

    def test_an_audition_or_a_direct_call_is_still_refused(self):
        for mode in ("stop", None):
            with patch("hands.fx_handoff.session_for_events", self.refusing_session), \
                    patch.object(runner, "_run_events_impl") as play:
                with self.assertRaisesRegex(ValueError, "must start EMPTY"):
                    runner._run_events(FakeMixxx(), self.EVENTS, {}, port=9995, combo_failure=mode)
            play.assert_not_called()

    def test_a_bad_combo_in_the_plan_does_not_refuse_a_long_set(self):
        plan = {"events": [{"op": "transition", "from_deck": 1, "to_deck": 2, "technique": "standard_blend",
                            "transition_beats": 16, "moves": ["sync", "crossfade"],
                            "fx_combo": {"name": "not-a-combo"}}]}
        out = io.StringIO()
        with redirect_stdout(out):
            runner.run_plan(plan, port=1, dry_run=True, max_events=None, combo_failure="continue")
        self.assertIn("WARNING: FX handoffs are off for this run", out.getvalue())
        self.assertIn("dry-run: 1 events", out.getvalue())
        with redirect_stdout(io.StringIO()), self.assertRaises(ValueError):
            runner.run_plan(plan, port=1, dry_run=True, max_events=None, combo_failure="stop")
        with redirect_stdout(io.StringIO()), self.assertRaises(ValueError):
            runner.run_plan(plan, port=1, dry_run=True, max_events=None)


class SourceClockRideTest(TestCase):
    RIDE = {"op": "play_body", "deck": 2, "beats": 139, "source_clock_anchor": True, "phase_anchor": dict(ANCHOR)}

    def mixxx_at(self, seconds):
        mixxx = FakeMixxx()
        mixxx.values[("[Channel2]", "duration")] = 300.0
        mixxx.values[("[Channel2]", "playposition")] = seconds / 300.0
        return mixxx

    def test_the_clock_accepts_the_room_an_fx_handoff_gets_and_no_more(self):
        # at 176.0 s the anchor (187.17 s) is 16.8 beats away; eight beats before it is 181.83 s
        mixxx = self.mixxx_at(176.0)
        for key, value in {"file_bpm": 90.0, "bpm": 90.0, "play": 1.0}.items():
            mixxx.values[("[Channel2]", key)] = value

        def advance(_):
            mixxx.values[("[Channel2]", "playposition")] += 1.0 / 300.0
        out = io.StringIO()
        with patch.object(runner.time, "sleep", side_effect=advance), redirect_stdout(out):
            runner.wait_for_source_anchor(mixxx, dict(self.RIDE), ready_beats=runner.COMBO_READY_BEATS)
        self.assertIn("fade anchor 187.1667s; ready at 182.0000s", out.getvalue())
        with self.assertRaisesRegex(CueVerificationError, "preparation lead"):
            runner.wait_for_source_anchor(mixxx, dict(self.RIDE), ready_beats=runner.COMBO_READY_BEATS + 1)

    def ride(self, mixxx, *, carry_on, error=CueVerificationError("source clock stalled before its fade anchor")):
        out = io.StringIO()
        with patch.object(runner, "wait_for_source_anchor", side_effect=error) as clock, \
                patch.object(runner, "wait_for_beats") as count, redirect_stdout(out):
            self.on_anchor = runner.ride_to_source_anchor(mixxx, dict(self.RIDE), port=9995, ready_beats=2., carry_on=carry_on)
        return clock, count, out.getvalue()

    def test_a_kept_ride_counts_nothing(self):
        clock, count, text = self.ride(self.mixxx_at(100.0), carry_on=True, error=None)
        self.assertEqual(clock.call_args.kwargs["ready_beats"], 2.)
        count.assert_not_called()
        self.assertEqual(text, "")
        self.assertIs(self.on_anchor, True)

    def test_the_hand_over_lead_is_checked_before_anything_plays(self):
        ride = dict(self.RIDE, source_clock_ready_beats=.9)
        self.assertEqual(runner.source_clock_ready_beats(ride), .9)
        self.assertIsNone(runner.source_clock_ready_beats(dict(self.RIDE)))
        runner.source_clock_anchor(ride)   # the plan-wide check accepts it
        for bad in (.2, 4.5, True, "1", float("nan")):
            with self.assertRaises(ValueError, msg=str(bad)):
                runner.source_clock_anchor(dict(self.RIDE, source_clock_ready_beats=bad))
        stray = {"op": "play_body", "deck": 2, "beats": 10, "source_clock_ready_beats": .9}
        for check in (runner.source_clock_ready_beats, runner.source_clock_anchor):   # also at the plan-wide check
            with self.assertRaises(ValueError):
                check(stray)

    def run_rides(self, events, *, kept=True):
        """Run rides through the real event loop with fake waits; return what each blend was told about its ride."""
        seen, readies = [], []
        def clock(mixxx, event, *, ready_beats=.35):
            readies.append(ready_beats)
            if not kept:
                raise CueVerificationError("source-clock fade anchor already missed; no rewind attempted")
        def blend(mixxx, event, *, port, context=None):
            seen.append(dict(context["ride"]))
        mixxx = self.mixxx_at(188.0)
        with patch.object(runner, "wait_for_source_anchor", side_effect=clock), patch.object(runner, "wait_for_beats"), \
                patch.object(runner, "perform_transition", side_effect=blend), patch.object(runner, "apply_moves"), \
                patch.object(runner, "settle_rate"), redirect_stdout(io.StringIO()):
            runner._run_events_impl(mixxx, events, {}, port=9995, combo_failure="continue")
        return seen, readies

    def test_a_ride_that_hands_over_to_an_ordinary_blend_vouches_for_its_anchor(self):
        blend = {"op": "transition", "from_deck": 2, "to_deck": 1, "technique": "standard_blend",
                 "transition_beats": 32, "moves": ["sync", "crossfade"]}
        seen, readies = self.run_rides([dict(self.RIDE, source_clock_ready_beats=.9), blend])
        self.assertEqual(readies, [.9])
        self.assertEqual(seen, [{"phase_anchor": ANCHOR, "guarded": True}])
        # an older source-clock ride keeps its short lead and makes no such claim
        seen, readies = self.run_rides([dict(self.RIDE), blend])
        self.assertEqual((readies, seen[0]["guarded"]), ([.35], False))
        # the anchor went by: nothing to vouch for
        seen, _ = self.run_rides([dict(self.RIDE, source_clock_ready_beats=.9), blend], kept=False)
        self.assertFalse(seen[0]["guarded"])
        # before an FX handoff the ride gives it time to get ready and leaves the judging to the handoff
        combo = dict(COMBO)
        seen, readies = self.run_rides([dict(self.RIDE, source_clock_ready_beats=.9), combo])
        self.assertEqual((readies, seen[0]["guarded"]), ([runner.COMBO_READY_BEATS], False))

    def test_a_long_set_counts_the_beats_that_are_left_under_the_bar_guard(self):
        # anchor = 0.5 + 280 * (60 / 90) = 187.1667 s; at 162.3 s there are 37.3 beats left
        clock, count, text = self.ride(self.mixxx_at(162.3), carry_on=True)
        self.assertIn("source-clock ride not kept", text)
        self.assertEqual(count.call_args.args[:3], (9995, "[Channel2]", 37))
        self.assertEqual(count.call_args.kwargs["phase_anchor"], ANCHOR)

    def test_a_long_set_goes_straight_on_when_the_anchor_has_passed(self):
        _, count, text = self.ride(self.mixxx_at(188.0), carry_on=True)
        count.assert_not_called()
        self.assertIn("source-clock ride not kept", text)

    def test_an_audition_or_a_direct_call_still_sees_the_error(self):
        with self.assertRaises(CueVerificationError):
            self.ride(self.mixxx_at(162.3), carry_on=False)
