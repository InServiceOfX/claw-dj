"""Live transition audition: placement math, shared runner path, refusals.

Never talks to a real Mixxx: every control connection is a fake.
"""
from __future__ import annotations

import copy
import io
import itertools
import json
import shutil
import subprocess
import threading
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from hands import audition_transition as audition
from hands.audition_transition import (
    AuditionError,
    AuditionRefused,
    AuditionSession,
    find_transition,
    list_transitions,
    plan_audition,
    run_audition,
    running_mix_processes,
)

ANCHOR_1 = {
    "grid_bpm": 120.0,
    "first_beat_seconds": 2.0,
    "planned_anchor_beat_index": 80,
    "target_beat_mod4": 0,
    "target_beat_parity": 0,
}
ANCHOR_2 = {
    "grid_bpm": 100.0,
    "first_beat_seconds": 0.5,
    "planned_anchor_beat_index": 133,
    "target_beat_mod4": 1,
    "target_beat_parity": 1,
}


def make_plan() -> dict:
    """A -> B -> C -> D on decks 1/2/1/2, shaped like a real built artifact."""
    def load(op, deck, name, cue, beat):
        return {"op": op, "deck": deck, "track_id": f"/music/{name}.mp3", "artist": "Artist",
                "title": name, "cue_seconds": cue, "cue_beat_index": beat}

    return {
        "version": 1,
        "tracks": [
            {"track_id": "/music/A.mp3", "bpm": 120.0},
            {"track_id": "/music/B.mp3", "bpm": 100.0},
            {"track_id": "/music/C.mp3", "bpm": 95.0},
            {"track_id": "/music/D.mp3", "bpm": 90.0},
        ],
        "runtime": {"mixxx_control_port": 9995},
        "events": [
            {"op": "reset_instrument"},
            load("load", 1, "A", 10.0, 16),
            load("load", 2, "B", 1.0, 0),
            {"op": "start", "deck": 1},
            {"op": "play_body", "deck": 1, "beats": 63, "track": "Artist — A",
             "track_id": "/music/A.mp3", "phase_anchor": dict(ANCHOR_1)},
            load("preload_after_transition", 1, "C", 5.0, 8),
            {"op": "transition", "from_deck": 1, "to_deck": 2, "from_track": "Artist — A",
             "to_track": "Artist — B", "technique": "smooth_blend", "transition_beats": 32,
             "moves": ["sync", "snare_align", "eq_dip_out_mid", "crossfade", "eq_restore"],
             "incoming_bpm_target": 101.0},
            {"op": "play_body", "deck": 2, "beats": 100, "track": "Artist — B",
             "track_id": "/music/B.mp3", "phase_anchor": dict(ANCHOR_2)},
            load("preload_after_transition", 2, "D", 0.2, 0),
            {"op": "transition", "from_deck": 2, "to_deck": 1, "from_track": "Artist — B",
             "to_track": "Artist — C", "technique": "smooth_blend", "transition_beats": 32,
             "moves": ["sync", "crossfade"]},
            {"op": "play_body", "deck": 1, "beats": 64, "track": "Artist — C",
             "track_id": "/music/C.mp3",
             "phase_anchor": {"grid_bpm": 95.0, "first_beat_seconds": 0.1,
                              "planned_anchor_beat_index": 105, "target_beat_mod4": 1,
                              "target_beat_parity": 1}},
            {"op": "transition", "from_deck": 1, "to_deck": 2, "from_track": "Artist — C",
             "to_track": "Artist — D", "technique": "smooth_blend", "transition_beats": 32,
             "moves": ["sync", "crossfade"]},
            {"op": "finale", "deck": 2, "beats": 64},
            {"op": "stop_all"},
        ],
    }


class FakeMixxx:
    def __init__(self, values=None) -> None:
        self.values = dict(values or {})
        self.writes: list[tuple[str, str, float]] = []

    def __enter__(self):
        return self

    def __exit__(self, *exc) -> None:
        return None

    def get(self, group: str, key: str) -> float:
        return float(self.values.get((group, key), 0.0))

    def set(self, group: str, key: str, value: float) -> None:
        self.values[(group, key)] = value
        self.writes.append((group, key, value))


class FakeControlFactory:
    def __init__(self, values=None) -> None:
        self.values = values or {}
        self.connections: list[FakeMixxx] = []

    def __call__(self, *, port: int, timeout_s: float = 5.0) -> FakeMixxx:
        connection = FakeMixxx(self.values)
        self.connections.append(connection)
        return connection


def refusing_factory(*args, **kwargs):
    raise AssertionError("must not connect to Mixxx")


def identity_prepare(plan, **kwargs):
    return plan


class PlanAuditionTests(TestCase):
    def test_reject_negative_lead_and_tail_instead_of_silent_clamp(self):
        for kw in [dict(lead_bars=-1), dict(lead_bars=0), dict(tail_bars=-1), dict(lead_bars=True)]:
            with self.assertRaises(AuditionError):
                plan_audition(make_plan(), 1, **kw)

    def test_fx_preview_controls_copy_selected_event_only_and_preserve_cue(self):
        from hands.audition_transition import preview_fx_overrides, describe
        import copy
        plan = make_plan()
        event = plan["events"][9]
        event.update(technique="echo_filter_exit", transition_beats=16, moves=["eq_restore"],
                     from_track_id="/synthetic/A.wav", to_track_id="/synthetic/B.wav",
                     incoming_cue_seconds=19.445578, outgoing_anchor_seconds=182.567476,
                     outgoing_phase_anchor=dict(grid_bpm=100,first_beat_seconds=.167476,planned_anchor_beat_index=304),
                     fx_combo=dict(name="echo_high_pass",entry_after_fade=True,effects_xml="/synthetic/effects.xml",effect_start_beat=8,filter_rise_beats=4))
        before = copy.deepcopy(plan)
        new = preview_fx_overrides(plan,2,wet=.75,incoming_lead_beats=4,incoming_fade_beats=24,crossfade_start_beats=4,crossfade_beats=24)
        self.assertEqual(plan,before)
        self.assertEqual(new["events"][:9],plan["events"][:9])
        self.assertEqual(new["events"][10:],plan["events"][10:])
        self.assertEqual(new["events"][9]["incoming_cue_seconds"],19.445578)
        self.assertEqual(new["events"][9]["outgoing_anchor_seconds"],182.567476)
        self.assertEqual(new["events"][9]["fx_combo"]["wet"],.75)
        self.assertEqual(new["events"][9]["fx_combo"]["crossfade_beats"],24)
        for lead in (10, 12, 16):
            earlier = preview_fx_overrides(plan,2,wet=.75,incoming_lead_beats=lead,incoming_fade_beats=32)
            self.assertEqual(earlier["events"][9]["fx_combo"]["incoming_lead_beats"],lead)
            self.assertEqual(earlier["events"][9]["incoming_cue_seconds"],19.445578)
            self.assertEqual(plan,before)
        spec = plan_audition(new,2)
        self.assertEqual(spec["events"][2],new["events"][9])
        self.assertIn("INTENTIONAL foreground overlap"," ".join(describe(spec)))
        for kw in [dict(wet=.750001),dict(wet=.8),dict(wet=float("nan")),dict(crossfade_beats=8),dict(crossfade_start_beats=4),dict(crossfade_beats=24,crossfade_start_beats=17),dict(incoming_lead_beats=-1),
                   dict(incoming_lead_beats=16.00001),dict(incoming_fade_beats=8),
                   dict(incoming_fade_beats=True),dict(incoming_fade_beats=float("inf"))]:
            with self.assertRaises(AuditionError):
                preview_fx_overrides(plan,2,**kw)
        with self.assertRaises(AuditionError):
            preview_fx_overrides(plan,1,wet=.55)

    def combo_plan(self):
        """Transition 2 as a combo-1 exit whose ride ends on the same phase anchor."""
        plan = make_plan()
        grid = dict(grid_bpm=100.0, first_beat_seconds=0.5, planned_anchor_beat_index=132,
                    target_beat_mod4=0, target_beat_parity=0)
        plan["events"][7]["phase_anchor"] = dict(grid)
        plan["events"][9].update(
            technique="echo_filter_exit", transition_beats=16, moves=["eq_restore"],
            from_track_id="/synthetic/A.wav", to_track_id="/synthetic/B.wav",
            incoming_cue_seconds=19.445578, outgoing_anchor_seconds=0.5 + 132 * 0.6,
            outgoing_phase_anchor=dict(grid),
            fx_combo=dict(name="echo_high_pass", entry_after_fade=True, effects_xml="/synthetic/effects.xml",
                          effect_start_beat=8, filter_rise_beats=4))
        return plan

    def test_a_lead_longer_than_the_exit_enters_before_the_fade_and_holds_the_outgoing(self):
        from hands.audition_transition import preview_fx_overrides, describe
        import copy
        plan = self.combo_plan()
        before = copy.deepcopy(plan)
        for lead, hold in ((20, 4), (24, 8), (32, 16), (48, 32)):
            new = preview_fx_overrides(plan, 2, incoming_lead_beats=lead)
            self.assertEqual(plan, before)  # the saved plan is never touched
            event, ride = new["events"][9], new["events"][7]
            self.assertEqual(event["fx_combo"]["outgoing_hold_beats"], hold)
            self.assertEqual(event["fx_combo"]["incoming_lead_beats"], lead)
            # The handoff starts `hold` beats sooner on the same grid and bar position ...
            self.assertEqual(event["outgoing_phase_anchor"]["planned_anchor_beat_index"], 132 - hold)
            self.assertAlmostEqual(event["outgoing_anchor_seconds"], 0.5 + (132 - hold) * 0.6)
            self.assertEqual(event["outgoing_phase_anchor"]["target_beat_mod4"], 0)
            self.assertEqual(event["outgoing_phase_anchor"]["target_beat_parity"], 0)
            self.assertEqual(ride["phase_anchor"]["planned_anchor_beat_index"], 132 - hold)
            # ... the incoming cue and every other event stay as planned.
            self.assertEqual(event["incoming_cue_seconds"], 19.445578)
            self.assertEqual(new["events"][:7], plan["events"][:7])
            self.assertEqual(new["events"][10:], plan["events"][10:])
        new = preview_fx_overrides(plan, 2, incoming_lead_beats=24)
        spec = plan_audition(new, 2)
        self.assertEqual(spec["outgoing"]["anchor_beat_index"], 124)
        text = " ".join(describe(spec))
        self.assertIn("16beat EXIT after 8beats held at full", text)
        self.assertIn("handoff start at beat 124, where the incoming enters", text)
        self.assertIn("the outgoing fade starts 8 beats later at beat 132", text)
        self.assertIn("lowest +0.0 dB", text)
        # Up to the exit length nothing moves: the incoming starts inside the fade.
        same = preview_fx_overrides(plan, 2, incoming_lead_beats=16)
        self.assertEqual(same["events"][9]["outgoing_phase_anchor"]["planned_anchor_beat_index"], 132)
        self.assertNotIn("outgoing_hold_beats", same["events"][9]["fx_combo"])
        self.assertIn("lowest -3.0 dB at beat 8", " ".join(describe(plan_audition(same, 2))))
        self.assertIn("a silent gap between the two songs", " ".join(describe(plan_audition(plan, 2))))
        # Not whole bars past the exit: the incoming's first beat would miss the outgoing's bar.
        for lead in (17, 18, 21, 16.5, 49, float("inf"), float("nan"), True):
            with self.assertRaises(AuditionError, msg=str(lead)):
                preview_fx_overrides(plan, 2, incoming_lead_beats=lead)
        # The refusal names the leads that do work, also where the saved recipe already holds the outgoing.
        for lead, works in ((26, "use 24 or 28 here"), (17, "use 16 or 20 here"), (49, "can be 48 at most"), (62, "can be 48 at most")):
            with self.assertRaisesRegex(AuditionError, works):
                preview_fx_overrides(plan, 2, incoming_lead_beats=lead)
        held = self.combo_plan()
        held["events"][9]["fx_combo"].update(outgoing_hold_beats=1, incoming_lead_beats=17, phase_lock=True)
        with self.assertRaisesRegex(AuditionError, "use 29 or 33 here"):
            preview_fx_overrides(held, 2, incoming_lead_beats=32)
        with self.assertRaisesRegex(AuditionError, "use 45 here"):
            preview_fx_overrides(held, 2, incoming_lead_beats=48)
        self.assertEqual(preview_fx_overrides(held, 2, incoming_lead_beats=33)["events"][9]["fx_combo"]["outgoing_hold_beats"], 17)
        # The ride must end on the same anchor, or the lead-in could not follow the move.
        loose = self.combo_plan()
        loose["events"][7]["phase_anchor"]["planned_anchor_beat_index"] = 133
        with self.assertRaises(AuditionError):
            preview_fx_overrides(loose, 2, incoming_lead_beats=24)
        del loose["events"][7]["phase_anchor"]
        with self.assertRaises(AuditionError):
            preview_fx_overrides(loose, 2, incoming_lead_beats=24)

    def test_an_overlapped_preview_gets_one_beat_lock_unless_declined(self):
        from hands.audition_transition import preview_fx_overrides, describe
        plan = self.combo_plan()
        locked = preview_fx_overrides(plan, 2, incoming_lead_beats=16)
        self.assertIs(locked["events"][9]["fx_combo"]["phase_lock"], True)
        self.assertIn("one-time beat lock to the outgoing grid", " ".join(describe(plan_audition(locked, 2))))
        declined = preview_fx_overrides(plan, 2, incoming_lead_beats=16, beat_lock=False)
        self.assertFalse(declined["events"][9]["fx_combo"].get("phase_lock"))
        self.assertNotIn("beat lock", " ".join(describe(plan_audition(declined, 2))))
        # No overlap asked for: nothing to lock, and the saved recipe is left as it is.
        for kw in (dict(wet=.6), dict(incoming_lead_beats=0), dict(incoming_fade_beats=24)):
            self.assertFalse(preview_fx_overrides(plan, 2, **kw)["events"][9]["fx_combo"].get("phase_lock"), msg=str(kw))
        with self.assertRaises(AuditionError):
            preview_fx_overrides(plan, 2, beat_lock=True)
        self.assertIs(preview_fx_overrides(plan, 2, incoming_lead_beats=24, beat_lock=True)["events"][9]["fx_combo"]["phase_lock"], True)

    def test_fx_lead_starts_the_echo_while_the_outgoing_is_still_held_at_full(self):
        from hands.audition_transition import preview_fx_overrides, describe
        import copy
        plan = self.combo_plan()
        before = copy.deepcopy(plan)
        # (incoming lead, fx lead) -> beats the outgoing is held at full, effect start against the fade start
        for lead, fx_lead, hold, start in ((24, 24, 8, -8), (32, 32, 16, -16), (32, 24, 16, -8), (32, 16, 16, 0),
                                           (16, 24, 8, -8), (24, 26, 12, -10), (None, 32, 16, -16), (48, 48, 32, -32)):
            kw = dict(fx_lead_beats=fx_lead)
            if lead is not None:
                kw["incoming_lead_beats"] = lead
            new = preview_fx_overrides(plan, 2, **kw)
            self.assertEqual(plan, before, msg=str(kw))  # the saved plan is never touched
            event, ride = new["events"][9], new["events"][7]
            self.assertEqual(event["fx_combo"].get("outgoing_hold_beats", 0), hold, msg=str(kw))
            self.assertEqual(event["fx_combo"]["effect_start_beat"], start, msg=str(kw))
            # The handoff starts `hold` beats sooner, in whole bars; the fade itself stays on beat 132.
            self.assertEqual(event["outgoing_phase_anchor"]["planned_anchor_beat_index"], 132 - hold, msg=str(kw))
            self.assertEqual(ride["phase_anchor"]["planned_anchor_beat_index"], 132 - hold, msg=str(kw))
            self.assertAlmostEqual(event["outgoing_anchor_seconds"], 0.5 + (132 - hold) * 0.6)
            self.assertEqual(event["incoming_cue_seconds"], 19.445578)
            self.assertEqual(new["events"][:7], plan["events"][:7])
            self.assertEqual(new["events"][10:], plan["events"][10:])
        new = preview_fx_overrides(plan, 2, incoming_lead_beats=24, fx_lead_beats=24, wet=.75, feedback=.5)
        self.assertEqual(new["events"][9]["fx_combo"]["feedback"], .5)
        text = " ".join(describe(plan_audition(new, 2)))
        self.assertIn("Echo and high-pass switch on 8 beats before the outgoing fade starts, "
                      "with the outgoing fader at 100% and the incoming at 0%", text)
        self.assertIn("wet 0.75, feedback 0.5", text)
        self.assertIn("handoff start at beat 124, where the incoming enters and the Echo switches on;", text)
        self.assertIn("the outgoing fade starts 8 beats later at beat 132", text)
        # The saved recipe is told the same way: its Echo sits half-way down the fade.
        self.assertIn("Echo and high-pass switch on 8 beats into the outgoing fade, "
                      "with the outgoing fader at 50% and the incoming at 0%", " ".join(describe(plan_audition(plan, 2))))
        # Echo first, the incoming two bars later: the handoff start is the Echo's alone.
        echo_first = preview_fx_overrides(plan, 2, incoming_lead_beats=16, fx_lead_beats=24)
        self.assertIn("handoff start at beat 124, where the Echo switches on;", " ".join(describe(plan_audition(echo_first, 2))))
        # A slower high-pass has to fit between the Echo's start and the end of the fade.
        slow = preview_fx_overrides(plan, 2, incoming_lead_beats=32, fx_lead_beats=32, filter_rise_beats=16)
        self.assertEqual(slow["events"][9]["fx_combo"]["filter_rise_beats"], 16)
        self.assertIn("high-pass up over 16 beats", " ".join(describe(plan_audition(slow, 2))))
        with self.assertRaisesRegex(AuditionError, "at least 16 here"):
            preview_fx_overrides(plan, 2, incoming_lead_beats=16, fx_lead_beats=12, filter_rise_beats=16)
        # Inside the fade nothing moves: only the effect start changes.
        inside = preview_fx_overrides(plan, 2, fx_lead_beats=12)
        self.assertEqual(inside["events"][9]["fx_combo"]["effect_start_beat"], 4)
        self.assertNotIn("outgoing_hold_beats", inside["events"][9]["fx_combo"])
        self.assertEqual(inside["events"][9]["outgoing_phase_anchor"]["planned_anchor_beat_index"], 132)
        self.assertFalse(inside["events"][9]["fx_combo"].get("phase_lock"))
        for kw in (dict(fx_lead_beats=3), dict(fx_lead_beats=48.5), dict(fx_lead_beats=-1), dict(fx_lead_beats=True),
                   dict(fx_lead_beats=float("nan")), dict(fx_lead_beats=float("inf")),
                   dict(feedback=.66), dict(feedback=-.1), dict(feedback=float("nan")), dict(feedback=True),
                   dict(filter_rise_beats=9), dict(filter_rise_beats=.5), dict(filter_rise_beats=float("nan")),
                   dict(incoming_lead_beats=26, fx_lead_beats=32)):
            with self.assertRaises(AuditionError, msg=str(kw)):
                preview_fx_overrides(plan, 2, **kw)
        self.assertEqual(plan, before)

    @staticmethod
    def plain_plan():
        """make_plan with every song at its own tempo, as most rides of a real mix are."""
        plan = make_plan()
        plan["events"][6].pop("incoming_bpm_target")
        return plan

    def test_an_ordinary_blend_can_be_previewed_as_combo_1_with_his_setting(self):
        from hands.audition_transition import COMBO1_PICK, describe, preview_as_combo1, preview_fx_overrides
        from hands.fx_handoff import config
        plan = self.plain_plan()
        before = json.dumps(plan)
        new = preview_as_combo1(plan, 2)
        self.assertEqual(json.dumps(plan), before)
        event, ride = new["events"][9], new["events"][7]
        planned = ANCHOR_2["planned_anchor_beat_index"]
        # The new song keeps its cue and comes in on the planned beat; snares keep the match the plan was checked for.
        self.assertEqual(event["incoming_cue_seconds"], 5.0)
        self.assertEqual(event["outgoing_phase_anchor"]["planned_anchor_beat_index"], planned)
        self.assertEqual(ride["phase_anchor"], event["outgoing_phase_anchor"])
        self.assertTrue(ride["source_clock_anchor"])
        self.assertEqual((event["from_track_id"], event["to_track_id"]), ("/music/B.mp3", "/music/C.mp3"))
        config(event)
        # The setting is the very one the help text prints.
        fx = event["fx_combo"]
        words = COMBO1_PICK.split()
        pick = {words[i]: float(words[i + 1]) for i in range(0, len(words), 2)}
        self.assertEqual(
            (fx["incoming_lead_beats"], fx["incoming_fade_beats"], 16 - fx["effect_start_beat"], fx["wet"], fx["feedback"]),
            tuple(pick[k] for k in ("--incoming-lead-beats", "--incoming-fade-beats", "--fx-lead-beats", "--fx-wet", "--fx-feedback")))
        self.assertEqual(new["events"][:7], plan["events"][:7])
        self.assertIn("EXPERIMENT echo_high_pass", "\n".join(describe(plan_audition(new, 2))))
        # A chosen start moves in whole bars; any other beat would break the backbeat.
        moved = preview_as_combo1(plan, 2, start_beat=planned - 8)["events"][9]
        self.assertEqual(moved["outgoing_phase_anchor"]["planned_anchor_beat_index"], planned - 8)
        with self.assertRaisesRegex(AuditionError, f"use {planned - 8} or {planned - 4} here"):
            preview_as_combo1(plan, 2, start_beat=planned - 7)
        # Where the blend makes the one-beat jump, combo 1 comes in one beat earlier: it has no jump.
        jumping = self.plain_plan()
        jumping["events"][9]["moves"].append("snare_align")
        self.assertEqual(preview_as_combo1(jumping, 2)["events"][9]["outgoing_phase_anchor"]["planned_anchor_beat_index"], planned - 1)
        # An existing echo blend is left alone, and the other flags still apply on top of a converted one.
        self.assertIs(preview_as_combo1(self.combo_plan(), 2)["events"][9]["fx_combo"]["entry_after_fade"], True)
        self.assertEqual(preview_fx_overrides(new, 2, wet=.5)["events"][9]["fx_combo"]["wet"], .5)

    def test_a_blend_that_does_what_combo_1_cannot_is_refused_by_name(self):
        from hands.audition_transition import preview_as_combo1
        for change, why in (
            (dict(moves=["crossfade"]), "not beat-synced"), (dict(incoming_nudge_ms=140), "nudge in milliseconds"),
            (dict(incoming_pitch_semitones=1), "shifts the new song's key"), (dict(technique="vocal_over_bed"), "voice over an instrumental"),
        ):
            plan = self.plain_plan()
            plan["events"][9].update(change)
            with self.subTest(why), self.assertRaisesRegex(AuditionError, why):
                preview_as_combo1(plan, 2)
        plan = self.plain_plan()
        plan["events"][7]["skip_beats"] = 32
        with self.assertRaisesRegex(AuditionError, "jumps or changes tempo"):
            preview_as_combo1(plan, 2)
        with self.assertRaisesRegex(AuditionError, "not at its own tempo"):
            preview_as_combo1(make_plan(), 2)     # B is held at 101 BPM by the transition before
        with self.assertRaisesRegex(AuditionError, "no transition 9"):
            preview_as_combo1(make_plan(), 9)

    def test_the_old_voice_can_outlast_its_band_over_the_new_song(self):
        from hands.audition_transition import describe, preview_as_combo1, preview_fx_overrides
        copy_of = {"file": "/stems/B.stem.mp4", "voice_db": -5.0}
        plan = self.plain_plan()
        planned = ANCHOR_2["planned_anchor_beat_index"]
        base = preview_as_combo1(plan, 2, lead_beats=48)
        event = preview_fx_overrides(base, 2, voice_lead_beats=32, copy_of_outgoing=copy_of)["events"][9]
        fx = event["fx_combo"]
        # In at the planned beat, up after 16; the band leaves over the 8 beats before the voice is alone for 32.
        self.assertEqual(event["outgoing_phase_anchor"]["planned_anchor_beat_index"], planned)
        self.assertEqual((fx["incoming_lead_beats"], fx["incoming_fade_beats"], fx["outgoing_hold_beats"]), (48, 16, 32))
        self.assertEqual((fx["band_out_start_beat"], fx["band_out_beats"]), (-24, 8))
        self.assertEqual((event["from_stem_file"], event["from_voice_level_db"]), ("/stems/B.stem.mp4", -5.0))
        spec = plan_audition({**base, "events": [*base["events"][:9], event, *base["events"][10:]]}, 2)
        self.assertEqual(spec["setup"][1]["stem_file"], "/stems/B.stem.mp4")
        self.assertEqual(spec["setup"][1]["track_id"], "/music/B.mp3")
        self.assertNotIn("stem_file", spec["setup"][2])
        self.assertIn("its voice is alone over the new song for the last 32 beats", "\n".join(describe(spec)))
        # On an echo blend that is in the plan, the new song comes in earlier and the old one still ends where it did.
        combo = preview_fx_overrides(self.combo_plan(), 2, voice_lead_beats=16, copy_of_outgoing=copy_of)["events"][9]
        self.assertEqual(combo["outgoing_phase_anchor"]["planned_anchor_beat_index"], 132 - 16)
        self.assertEqual(combo["fx_combo"]["outgoing_hold_beats"], 16)
        for kw, why in ((dict(voice_lead_beats=32), "separated copy"), (dict(band_fade_beats=8), "goes with --voice-lead-beats"),
                        (dict(voice_lead_beats=32, incoming_lead_beats=32, copy_of_outgoing=copy_of), "must be in before the old drums leave")):
            with self.subTest(why), self.assertRaisesRegex(AuditionError, why):
                preview_fx_overrides(base, 2, **kw)

    def test_a_missing_separated_copy_is_made_once_or_named_in_a_dry_run(self):
        from hands.audition_transition import separated_copy
        record = {"stem_file": "/stems/B.stem.mp4", "loudness_db": {"mix": -14.0, "vocals": -18.5}}
        said = []
        with patch("brain.stem_separation.load_record", return_value=None), \
                patch("brain.stem_separation.separate", return_value=record) as make:
            with self.assertRaisesRegex(AuditionError, "brain.stem_separation make '/music/B.mp3'"):
                separated_copy(make_plan(), 2, make=False)
            make.assert_not_called()
            self.assertEqual(separated_copy(make_plan(), 2, make=True, say=said.append), {"file": "/stems/B.stem.mp4", "voice_db": -4.5})
        self.assertIn("about a minute", said[0])
        with patch("brain.stem_separation.load_record", return_value=record), patch("brain.stem_separation.separate") as make:
            self.assertEqual(separated_copy(make_plan(), 2, make=True)["file"], "/stems/B.stem.mp4")
            make.assert_not_called()

    def test_help_ends_with_ernests_combo1_settings_and_they_work_as_printed(self):
        from hands.audition_transition import COMBO1_PICK, describe, main, preview_fx_overrides
        out = io.StringIO()
        with redirect_stdout(out), self.assertRaises(SystemExit) as stop:
            main(["--help"])
        self.assertEqual(stop.exception.code, 0)
        self.assertIn(f"\n  {COMBO1_PICK}\n", out.getvalue())  # one line, ready to copy
        words = COMBO1_PICK.split()
        for flag in words[::2]:
            self.assertIn(f"  {flag} ", out.getvalue())  # each one is a real flag of this command
        names = {"--fx-wet": "wet", "--fx-feedback": "feedback"}
        settings = {names.get(flag, flag[2:].replace("-", "_")): float(value) for flag, value in zip(words[::2], words[1::2])}
        new = preview_fx_overrides(self.combo_plan(), 2, **settings)
        self.assertEqual(new["events"][9]["fx_combo"]["outgoing_hold_beats"], 16)
        self.assertIn("Echo and high-pass switch on 8 beats before the outgoing fade starts, with the outgoing fader at 100% "
                      "and the incoming at 25%; wet 0.75, feedback 0.6", " ".join(describe(plan_audition(new, 2))))

    def test_bad_overlap_flags_fail_before_discovery(self):
        from hands.audition_transition import main
        with patch("hands.mixxx_control.discover_mixxx_control_port") as discover:
            for flags in [["--transition", "2", "--incoming-lead-beats", "18"],
                          ["--transition", "2", "--incoming-lead-beats", "49"],
                          ["--transition", "2", "--beat-lock"],
                          ["--transition", "2", "--fx-lead-beats", "2"],
                          ["--transition", "2", "--fx-lead-beats", "49"],
                          ["--transition", "2", "--fx-feedback", ".7"],
                          ["--transition", "2", "--fx-filter-rise-beats", "9"],
                          ["--fx-lead-beats", "24"], ["--fx-feedback", ".5"], ["--fx-filter-rise-beats", "8"],
                          ["--beat-lock"]]:
                with patch("hands.audition_transition.resolve_plan_argument", return_value=Path("/synthetic/mix_plan.json")), \
                        patch("hands.audition_transition.load_executable_plan", return_value=self.combo_plan()), \
                        redirect_stdout(io.StringIO()), patch("sys.stderr", new_callable=io.StringIO):
                    with self.assertRaises(SystemExit) as error:
                        main(flags)
                    self.assertEqual(error.exception.code, 2, msg=str(flags))
            discover.assert_not_called()

    def test_bad_cli_preview_parameters_fail_before_discovery(self):
        from hands.audition_transition import main
        with patch("hands.mixxx_control.discover_mixxx_control_port") as discover:
            for flags in [["--lead-bars","-1"],["--incoming-lead-beats","4"],
                          ["--transition","2","--incoming-lead-beats","17"]]:
                with patch("hands.audition_transition.resolve_plan_argument",return_value=Path("/synthetic/mix_plan.json")), patch("hands.audition_transition.load_executable_plan",return_value=make_plan()), redirect_stdout(io.StringIO()), patch("sys.stderr",new_callable=io.StringIO):
                    with self.assertRaises(SystemExit) as error:main(flags)
                    self.assertEqual(error.exception.code,2)
            discover.assert_not_called()

    def test_lead_in_seek_comes_from_the_phase_anchor_grid(self) -> None:
        spec = plan_audition(make_plan(), 1, lead_bars=8, tail_bars=16)
        out = spec["outgoing"]
        self.assertEqual((out["deck"], out["anchor_beat_index"], out["lead_in_beat_index"]), (1, 80, 48))
        # first_beat + (48 - half-beat pre-roll) * 60/120
        self.assertAlmostEqual(out["lead_in_seconds"], 2.0 + 47.5 * 0.5)
        self.assertAlmostEqual(out["anchor_seconds"], 2.0 + 80 * 0.5)
        self.assertEqual(spec["setup"][1]["cue_seconds"], round(2.0 + 47.5 * 0.5, 4))
        body = spec["events"][1]
        self.assertEqual((body["op"], body["deck"], body["beats"]), ("play_body", 1, 32))

    def test_incoming_cue_is_taken_from_the_plan(self) -> None:
        first = plan_audition(make_plan(), 1)
        self.assertEqual(first["setup"][2]["cue_seconds"], 1.0)
        self.assertEqual(first["incoming"]["source_op"], "load")
        second = plan_audition(make_plan(), 2)
        # C was preloaded onto deck 1 and lands there after transition 1.
        self.assertEqual(second["setup"][2]["track_id"], "/music/C.mp3")
        self.assertEqual(second["setup"][2]["deck"], 1)
        self.assertEqual(second["setup"][2]["cue_seconds"], 5.0)
        self.assertEqual(second["incoming"]["cue_beat_index"], 8)

    def test_beat_ready_entry_uses_same_exact_strict_cue_as_full_event(self) -> None:
        plan = make_plan()
        cue = 19.445578
        plan["events"][5].update(cue_seconds=cue, cue_beat_index=32, cue_tolerance_ms=30)
        transition = plan["events"][9]
        transition.update(technique="echo_filter_exit", transition_beats=16,
                          moves=["eq_restore"], incoming_cue_seconds=cue,
                          fx_combo={"name": "echo_high_pass", "entry_after_fade": True, "wet": .5})
        spec = plan_audition(plan, 2, lead_bars=2, tail_bars=2)
        self.assertEqual(spec["setup"][2]["cue_seconds"], cue)
        self.assertEqual(spec["setup"][2]["cue_tolerance_ms"], 30)
        self.assertEqual(spec["incoming"]["cue_beat_index"], 32)
        self.assertEqual(spec["transition"]["incoming_cue_seconds"], cue)
        self.assertEqual(spec["events"][2], transition)

    def test_snare_align_and_phase_anchor_pass_through_unchanged(self) -> None:
        plan = make_plan()
        spec = plan_audition(plan, 1)
        self.assertTrue(spec["snare_align"])
        self.assertEqual(spec["events"][2], plan["events"][6])
        self.assertEqual(spec["events"][1]["phase_anchor"], ANCHOR_1)

    def test_outgoing_keeps_the_previous_play_bpm_hold(self) -> None:
        spec = plan_audition(make_plan(), 2)
        self.assertEqual(spec["outgoing"]["bpm_target"], 101.0)
        self.assertEqual(spec["events"][0], {"op": "start", "deck": 2, "detail": "audition lead-in", "bpm_target": 101.0})
        self.assertAlmostEqual(spec["outgoing"]["lead_in_seconds"], 0.5 + (133 - 32 - 0.5) * 0.6, places=3)
        # A settled entry plays at native tempo: no bpm_target at all.
        self.assertNotIn("bpm_target", plan_audition(make_plan(), 3)["events"][0])

    def test_lead_in_ends_on_the_planned_beat_when_the_full_mix_does(self) -> None:
        plan = make_plan()
        self.assertNotIn("land_on_planned_beat", self._lead_body(plan, 1))
        for event in plan["events"]:
            if event["op"] == "play_body":
                event["land_on_planned_beat"] = True
        self.assertIs(self._lead_body(plan, 1)["land_on_planned_beat"], True)
        # a lead-in on an estimated beat has nothing to land on
        next(e for e in plan["events"] if e["op"] == "play_body")["handoff"] = {"to_deck": 2, "after_beats": 8, "skip_to_seconds": 20.0}
        self.assertNotIn("land_on_planned_beat", self._lead_body(plan, 1))

    @staticmethod
    def _lead_body(plan, number):
        return next(e for e in plan_audition(plan, number)["events"] if e["op"] == "play_body")

    def test_lead_in_never_starts_before_the_outgoing_entry(self) -> None:
        spec = plan_audition(make_plan(), 1, lead_bars=40)
        out = spec["outgoing"]
        self.assertEqual(out["lead_in_beat_index"], 16)
        self.assertEqual(out["preroll_beats"], 0.0)
        self.assertAlmostEqual(out["lead_in_seconds"], 10.0)
        self.assertEqual(spec["events"][1]["beats"], 80 - 16 - 1)
        self.assertTrue(any("shortened" in note for note in spec["notes"]))

    def test_lead_in_does_not_cross_a_planned_skip(self) -> None:
        plan = make_plan()
        plan["events"][4].update(skip_after_beats=40, skip_beats=16)
        spec = plan_audition(plan, 1, lead_bars=8)
        # The count excludes jumped beats; the source position does not.
        self.assertEqual(spec["outgoing"]["anchor_beat_index"], 96)
        self.assertEqual(spec["outgoing"]["lead_in_beat_index"], 96 - (63 - 40) - 1)
        self.assertEqual(spec["events"][1]["phase_anchor"]["target_beat_mod4"], 0)

    def test_transition_after_a_vocal_layer_counts_the_layer(self) -> None:
        plan = make_plan()
        vocal = {"op": "transition", "from_deck": 2, "to_deck": 1, "technique": "vocal_over_bed",
                 "transition_beats": 64, "moves": ["sync", "vocal_over_bed"], "keep_outgoing_live": True}
        events = plan["events"]
        # B's ride -> vocal layer on deck 1 -> straight into B -> C, no ride between.
        events[9:9] = [vocal, {"op": "load", "deck": 1, "track_id": "/music/C.mp3", "cue_seconds": 5.0, "cue_beat_index": 8}]
        spec = plan_audition(plan, 3)
        self.assertEqual(spec["outgoing"]["anchor_beat_index"], 133 + 64 + 1)
        self.assertTrue(spec["events"][1]["phase_anchor"]["synthesized_for_audition"])
        self.assertTrue(any("vocal-over-bed" in note for note in spec["notes"]))

    def test_bounds_and_lookup_by_track_pair(self) -> None:
        plan = make_plan()
        transitions = list_transitions(plan)
        self.assertEqual([item["number"] for item in transitions], [1, 2, 3])
        self.assertEqual(find_transition(transitions, "/music/B.mp3", "/music/C.mp3"), 2)
        with self.assertRaises(AuditionError):
            find_transition(transitions, "/music/A.mp3", "/music/D.mp3")
        for number in (0, 4):
            with self.assertRaises(AuditionError) as ctx:
                plan_audition(plan, number)
            self.assertIn("this mix has 3", str(ctx.exception))

    def test_tail_bars_zero_stops_at_the_landing(self) -> None:
        ops = [event["op"] for event in plan_audition(make_plan(), 1, tail_bars=0)["events"]]
        self.assertEqual(ops, ["start", "play_body", "transition", "stop_all"])
        tail = plan_audition(make_plan(), 1, tail_bars=4)["events"][3]
        self.assertEqual((tail["op"], tail["deck"], tail["beats"]), ("finale", 2, 16))

    def test_performance_plans_are_refused(self) -> None:
        plan = make_plan()
        plan["execution_mode"] = "live_source_tracks"
        with self.assertRaises(AuditionError):
            plan_audition(plan, 1)


@patch("hands.source_cutoffs.prepare_plan", side_effect=identity_prepare)
class RunAuditionTests(TestCase):
    def test_dry_run_prints_the_plan_and_never_connects(self, _prepare) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            spec = run_audition(make_plan(), 1, port=9995, dry_run=True, control_factory=refusing_factory)
        text = output.getvalue()
        self.assertEqual(spec["number"], 1)
        self.assertIn("transition 1 of 3", text)
        self.assertIn("snare_align", text)
        self.assertIn("32-beat lead-in from grid beat 48", text)
        self.assertIn("cued 1.000s (beat 0)", text)
        self.assertIn("dry-run: no Mixxx connection", text)

    def test_refuses_while_a_mix_run_is_playing(self, _prepare) -> None:
        ps = "  999 1 /repo/.venv/bin/python -m hands.run_mix_plan --plan nastribute\n"
        with self.assertRaises(AuditionRefused) as ctx, redirect_stdout(io.StringIO()):
            run_audition(make_plan(), 1, port=9995, control_factory=refusing_factory, ps_output=ps)
        self.assertEqual(ctx.exception.code, "mix_running")

    def test_refuses_to_take_over_playing_decks(self, _prepare) -> None:
        factory = FakeControlFactory({("[Channel1]", "play"): 1.0})
        with self.assertRaises(AuditionRefused) as ctx, redirect_stdout(io.StringIO()):
            run_audition(make_plan(), 1, port=9995, control_factory=factory, ps_output="")
        self.assertEqual(ctx.exception.code, "decks_playing")
        self.assertEqual([c.writes for c in factory.connections], [[]])

    @patch("hands.run_mix_plan.wait_for_next_beat")
    @patch("hands.run_mix_plan.wait_for_beats")
    @patch("hands.run_mix_plan.time.sleep")
    @patch("hands.run_mix_plan.time.monotonic", side_effect=itertools.count(0.0, 0.5))
    @patch("hands.audition_transition.load_deck")
    @patch("hands.audition_transition.reset_instrument")
    def test_runs_the_full_runner_transition_path(
        self, reset, load, _monotonic, _sleep, wait_beats, _next_beat, _prepare
    ) -> None:
        values = {("[Channel1]", "bpm"): 120.0, ("[Channel2]", "bpm"): 100.0}
        factory = FakeControlFactory(values)
        with redirect_stdout(io.StringIO()):
            spec = run_audition(make_plan(), 1, port=9995, tail_bars=4, control_factory=factory, ps_output="")
        reset.assert_called_once()
        self.assertEqual(
            [call.args[1:5] for call in load.call_args_list],
            [(1, "/music/A.mp3", 0.1, spec["outgoing"]["lead_in_seconds"]), (2, "/music/B.mp3", 0.1, 1.0)],
        )
        # Lead-in body carries the plan's phase_anchor into the runtime guard.
        wait_beats.assert_any_call(9995, "[Channel1]", 32, timeout_s=90.0,
                                   phase_anchor=ANCHOR_1, trust_ride_beats=False)
        wait_beats.assert_any_call(9995, "[Channel2]", 16, timeout_s=90.0)
        writes = factory.connections[0].writes
        # The play_bpm hold on this transition means phase-only sync, then
        # the snare_align jump -- exactly the full runner's order.
        self.assertIn(("[Channel2]", "rateRange", 0.08), writes)
        sync_at = writes.index(("[Channel2]", "beatsync_phase", 1))
        jump_at = writes.index(("[Channel2]", "beatjump_1_forward", 1))
        self.assertGreater(jump_at, sync_at)
        self.assertIn(("[Master]", "crossfader", -1.0), writes)
        self.assertIn(("[Channel1]", "play", 1), writes)
        # stop_all, then a fresh connection silences both decks.
        self.assertIn(("[Channel2]", "play", 0), writes)
        self.assertIn(("[Channel1]", "play", 0), factory.connections[-1].writes)

    def test_the_handoff_is_timed_on_mixxx_grid_of_the_separated_copy(self, _prepare) -> None:
        from hands.audition_transition import _time_on_the_copy
        grid = {"grid_bpm": 100.0, "first_beat_seconds": 0.5, "planned_anchor_beat_index": 132,
                "target_beat_mod4": 0, "target_beat_parity": 0}

        def spec():
            return {"transition": {"from_deck": 2, "outgoing_phase_anchor": dict(grid)},
                    "events": [{"op": "play_body", "audition_lead_in": True, "phase_anchor": dict(grid)}]}

        def deck(origin, bpm=100.0, parts=4.0):
            # Stopped 20.3 beats past the copy's own origin, as Mixxx would read it.
            position = origin + 20.3 * 60.0 / bpm
            return FakeMixxx({("[Channel2]", "stem_count"): parts, ("[Channel2]", "file_bpm"): bpm, ("[Channel2]", "duration"): 200.0,
                              ("[Channel2]", "playposition"): position / 200.0, ("[Channel2]", "beat_distance"): 0.3})

        found = spec()
        with redirect_stdout(io.StringIO()) as output:
            _time_on_the_copy(deck(0.526), found, sleep=lambda _s: None)
        anchor = found["transition"]["outgoing_phase_anchor"]
        self.assertAlmostEqual(anchor["first_beat_seconds"], 0.526, places=6)
        self.assertEqual((anchor["planned_anchor_beat_index"], anchor["target_beat_mod4"]), (132, 0))
        self.assertAlmostEqual(found["transition"]["outgoing_anchor_seconds"], 0.526 + 132 * 0.6, places=6)
        self.assertEqual(found["events"][0]["phase_anchor"], anchor)
        self.assertIn("+26 ms from the original's", output.getvalue())
        for bad, why in ((deck(0.8), "not the same beat"), (deck(0.5, bpm=50.0), "cannot be timed"), (deck(0.5, parts=0.0), "did not get the separated copy ready")):
            with self.subTest(why), redirect_stdout(io.StringIO()), self.assertRaisesRegex(AuditionError, why):
                _time_on_the_copy(bad, spec(), sleep=lambda _s: None)

    @patch("hands.audition_transition.load_deck")
    @patch("hands.audition_transition.reset_instrument")
    def test_the_separated_copy_is_what_gets_loaded(self, _reset, load, _prepare) -> None:
        spec = {"setup": [{"op": "reset_instrument"},
                          {"deck": 2, "track_id": "/music/B.mp3", "stem_file": "/stems/B.stem.mp4", "cue_seconds": 9.0},
                          {"deck": 1, "track_id": "/music/C.mp3", "cue_seconds": 5.0}],
                "transition": {"from_stem_file": "/stems/B.stem.mp4"}, "outgoing": {"pitch_semitones": 0}}
        with patch("hands.audition_transition._time_on_the_copy") as timed:
            audition._setup(FakeMixxx(), spec, {"/music/B.mp3": 100.0, "/music/C.mp3": 95.0})
        # Mixxx knows the copy as a file of its own, so the original's tempo is not its identity check.
        self.assertEqual([call.args[1:6] for call in load.call_args_list],
                         [(2, "/stems/B.stem.mp4", 0.1, 9.0, None), (1, "/music/C.mp3", 0.1, 5.0, 95.0)])
        timed.assert_called_once()

    @patch("hands.audition_transition._run_events", side_effect=KeyboardInterrupt)
    @patch("hands.audition_transition.load_deck")
    @patch("hands.audition_transition.reset_instrument")
    def test_stop_silences_both_decks(self, _reset, _load, _run, _prepare) -> None:
        factory = FakeControlFactory()
        with redirect_stdout(io.StringIO()):
            spec = run_audition(make_plan(), 1, port=9995, control_factory=factory, ps_output="")
        self.assertTrue(spec["stopped"])
        last = factory.connections[-1].writes
        self.assertIn(("[Channel1]", "play", 0), last)
        self.assertIn(("[Channel2]", "play", 0), last)

    def test_cli_dry_run_with_a_plan_file(self, _prepare) -> None:
        with TemporaryDirectory() as directory:
            path = Path(directory) / "mix_plan.json"
            path.write_text(json.dumps(make_plan()))
            output = io.StringIO()
            with redirect_stdout(output):
                code = audition.main(["--plan", str(path), "--transition", "2", "--dry-run"])
                listed = audition.main(["--plan", str(path), "--list"])
            with redirect_stdout(io.StringIO()):
                bad = audition.main(["--plan", str(path), "--transition", "9", "--dry-run"])
        self.assertEqual((code, listed, bad), (0, 0, audition.EXIT_REFUSED))
        self.assertIn("transition 2 of 3", output.getvalue())
        self.assertIn("held at 101.00 BPM", output.getvalue())

    def test_cli_nudge_override_reaches_the_run_but_not_the_plan_file(self, _prepare) -> None:
        with TemporaryDirectory() as directory:
            path = Path(directory) / "mix_plan.json"
            path.write_text(json.dumps(make_plan()))
            before = path.read_text()
            output = io.StringIO()
            with redirect_stdout(output), patch("hands.audition_transition.run_audition", return_value={}) as run:
                code = audition.main(["--plan", str(path), "--transition", "2", "--nudge-ms", "-120", "--dry-run"])
            ran_plan = run.call_args.args[0]
            transitions = [e for e in ran_plan["events"] if e["op"] == "transition"]
            self.assertEqual(code, 0)
            self.assertEqual(transitions[1]["incoming_nudge_ms"], -120.0)
            self.assertEqual(path.read_text(), before)
            self.assertIn("nudge for this run: -120 ms", output.getvalue())

    def test_cli_reports_scheduler_failure_without_traceback_or_done(self, _prepare):
        with TemporaryDirectory() as directory:
            path=Path(directory)/"mix_plan.json"
            path.write_text(json.dumps(make_plan()))
            output=io.StringIO()
            with redirect_stdout(output),patch.object(audition,"run_audition",side_effect=RuntimeError("Combo1 source-anchored scheduler exited 1; no legacy fallback")):
                code=audition.main(["--plan",str(path),"--transition","1","--dry-run"])
        self.assertEqual(code,1)
        self.assertIn("[audition] error: Combo1",output.getvalue())
        self.assertNotIn("[audition] done",output.getvalue())
        self.assertIn("verify decks stopped",output.getvalue())

    def test_cli_reports_phase_failure_without_a_traceback(self, _prepare) -> None:
        with TemporaryDirectory() as directory:
            path = Path(directory) / "mix_plan.json"
            path.write_text(json.dumps(make_plan()))
            output = io.StringIO()
            with redirect_stdout(output), patch.object(
                audition, "run_audition", side_effect=audition.CueVerificationError("measured backbeat miss +32.3 ms")
            ):
                code = audition.main(["--plan", str(path), "--transition", "1", "--dry-run"])
        self.assertEqual(code, audition.EXIT_REFUSED)
        self.assertIn("[audition] error: measured backbeat miss +32.3 ms", output.getvalue())


class RunningProcessTests(TestCase):
    def test_finds_live_runners_but_not_dry_runs_or_own_launcher(self) -> None:
        ps = "\n".join([
            "  40 1 uv run python -m hands.audition_transition --plan x --transition 3",
            "  50 40 /venv/bin/python -m hands.audition_transition --plan x --transition 3",
            "  60 1 /venv/bin/python -m hands.run_mix_plan --plan x --dry-run",
            "  70 1 nvim hands/run_mix_plan.py",
            "  80 1 /venv/bin/python ./hands/run_mix_plan.py --plan x",
        ])
        found = running_mix_processes(ps_output=ps, own_pid=50)
        self.assertEqual(len(found), 1)
        self.assertIn("pid 80", found[0])

    def test_a_runner_named_inside_another_programs_text_is_not_a_live_mix(self) -> None:
        # Ernest, 2026-11-29: a layer was refused as "mix_running" because a PDD job's --text
        # argument quoted `python -m hands.stem_layer --save-plan FILE`.
        ps = "\n".join([
            "  93024 1 /tools/pdd-cli/bin/python /Users/e/.local/bin/pdd intent apply --no-sync --text Facts: "
            "`python -m hands.stem_layer --save-plan FILE` already writes the plan; hands/run_mix_plan.py too",
            "  93030 1 /bin/zsh -c grep -rn hands.audition_transition . # python -m hands.run_mix_plan",
            "  93040 1 /venv/bin/python -m pytest tests/test_x.py -k hands.stem_layer",
            "  93050 1 /opt/Python.app/Contents/MacOS/Python -u -m hands.stem_layer --vocal a.mp3 --bed b.mp3",
            "  93060 1 uv run python -m hands.run_mix_plan --plan x",
            "  93070 1 /opt/Python.app/Contents/MacOS/Python -u -m hands.stem_layer --vocal a.mp3 --bed b.mp3 --dry-run",
        ])
        found = running_mix_processes(ps_output=ps, own_pid=1)
        self.assertEqual([line.split(":")[0] for line in found], ["pid 93050", "pid 93060"])


class FakeProcess:
    def __init__(self, lines, *, returncode=0, hang=False) -> None:
        self.stdout = iter(lines)
        self.returncode = None
        self._final = returncode
        self._hang = hang
        self.signals: list[int] = []
        self.killed = False
        self._done = threading.Event()
        if not hang:
            self._done.set()

    def poll(self):
        return self.returncode if self._done.is_set() and self.returncode is not None else None

    def wait(self, timeout=None):
        if not self._done.wait(timeout if timeout is not None else 5.0):
            raise subprocess.TimeoutExpired("audition", timeout)
        self.returncode = self._final
        return self.returncode

    def send_signal(self, signum) -> None:
        self.signals.append(signum)

    def kill(self) -> None:
        self.killed = True
        self._final = -9
        self._done.set()


class AuditionSessionTests(TestCase):
    def follow(self, session: AuditionSession, proc: FakeProcess) -> None:
        session._follow(proc)

    def test_status_tracks_runner_phases_and_finish(self) -> None:
        proc = FakeProcess(["[audition] phase: loading\n", "\n", "[1/5] start\n", "[2/5] play_body\n",
                            "[3/5] transition\n", "\n", "[4/5] finale\n"])
        launched = []
        session = AuditionSession(popen=lambda cmd, **kw: launched.append(cmd) or proc, python="py")
        with patch.object(threading.Thread, "start", lambda self: None):
            status = session.start(plan_path="/p/mix_plan.json", number=7, port=9995,
                                   info={"count": 12, "from_label": "A", "to_label": "B"})
        self.assertTrue(status["playing"])
        self.assertEqual(launched[0][:4], ["py", "-u", "-m", "hands.audition_transition"])
        self.assertIn("7", launched[0])
        self.follow(session, proc)
        status = session.status()
        self.assertEqual((status["playing"], status["phase"], status["count"]), (False, "finished", 12))

    def test_refusal_is_reported_with_its_code(self) -> None:
        proc = FakeProcess(["[audition] refused (decks_playing): Mixxx deck 1 is playing\n"],
                           returncode=audition.EXIT_REFUSED)
        session = AuditionSession(popen=lambda cmd, **kw: proc, python="py")
        with patch.object(threading.Thread, "start", lambda self: None):
            session.start(plan_path="p", number=1, port=9995)
        self.follow(session, proc)
        status = session.status()
        self.assertEqual((status["phase"], status["refused"]), ("refused", "decks_playing"))
        self.assertIn("deck 1", status["error"])

    def test_stepping_stops_the_previous_audition_first(self) -> None:
        first = FakeProcess([], hang=True)
        second = FakeProcess([])
        procs = iter([first, second])
        commands = []
        session = AuditionSession(popen=lambda cmd, **kw: commands.append(cmd) or next(procs), python="py")
        with patch.object(threading.Thread, "start", lambda self: None):
            session.start(plan_path="p", number=3, port=9995)
            first.send_signal = lambda signum: (first.signals.append(signum), first._done.set())
            session.start(plan_path="p", number=4, port=9995)
        self.assertEqual(len(first.signals), 1)
        self.assertEqual(session.status()["transition"], 4)

    def test_stop_kills_a_stuck_child_and_silences_the_decks(self) -> None:
        proc = FakeProcess([], hang=True)
        silenced = []
        session = AuditionSession(popen=lambda cmd, **kw: proc, python="py", silence=silenced.append)
        with patch.object(threading.Thread, "start", lambda self: None):
            session.start(plan_path="p", number=1, port=9123)
        status = session.stop(timeout_s=0.01)
        self.assertTrue(proc.killed)
        self.assertEqual(silenced, [9123])
        self.assertEqual((status["playing"], status["phase"]), (False, "stopped by user"))


class EditorAuditionTests(TestCase):
    def setUp(self) -> None:
        from brain import plan_paths

        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        patcher = patch.object(plan_paths, "DEFAULT_PLANS_DIR", Path(self.directory.name) / "plans")
        patcher.start()
        self.addCleanup(patcher.stop)
        self.plan_path = Path(self.directory.name) / "mix_plan.json"
        self.plan_path.write_text(json.dumps(make_plan()))

    def app(self):
        from brain.playlist_editor import PlaylistApp

        app = PlaylistApp(control_port=9555)
        app._mix_plan_path = lambda slug=None: self.plan_path

        class FakeSession:
            calls: list[dict] = []
            playing = False

            def start(self, **kwargs):
                self.calls.append(kwargs)
                return {"playing": True, **kwargs}

            def is_playing(self):
                return self.playing

        app.audition = FakeSession()
        return app

    def test_resolves_an_arrange_pair_to_the_built_transition(self) -> None:
        app = self.app()
        app.start_audition(slug="demo", from_track_id="/music/B.mp3", to_track_id="/music/C.mp3")
        call = app.audition.calls[-1]
        self.assertEqual((call["number"], call["port"], call["plan_path"]), (2, 9555, self.plan_path))
        self.assertEqual(call["info"]["count"], 3)
        with self.assertRaises(ValueError):
            app.start_audition(slug="demo", transition=4)

    def test_refuses_while_a_full_mix_is_running(self) -> None:
        app = self.app()
        release = threading.Event()
        self.addCleanup(release.set)
        app.mix_run_thread = threading.Thread(target=release.wait, args=(5,), daemon=True)
        app.mix_run_thread.start()
        with self.assertRaises(ValueError) as ctx:
            app.start_audition(slug="demo", transition=1)
        self.assertIn("full mix is playing", str(ctx.exception))
        self.assertEqual(app.audition.calls, [])

    def test_full_mix_refuses_while_an_audition_plays(self) -> None:
        app = self.app()
        app.audition.playing = True
        with self.assertRaises(ValueError) as ctx:
            app.start_mix(confirm=True)
        self.assertIn("audition", str(ctx.exception))


class EditorAuditionRoutesTest(TestCase):
    def test_routes_map_button_presses_to_the_app(self) -> None:
        import urllib.request
        from http.server import ThreadingHTTPServer
        from types import SimpleNamespace

        from brain.playlist_editor import make_handler

        calls = []
        app = SimpleNamespace(
            mix_state={"running": 0},
            audition_status=lambda: {"playing": False, "phase": "idle", "transition": None},
            start_audition=lambda **kwargs: calls.append(kwargs) or {"playing": True, **kwargs},
            stop_audition=lambda: calls.append("stop") or {"playing": False},
        )
        try:
            server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(app))
        except PermissionError:
            self.skipTest("execution sandbox does not permit a loopback listener")
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        base = "http://%s:%s" % server.server_address

        def post(path, body):
            request = urllib.request.Request(base + path, data=json.dumps(body).encode(),
                                             headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(request, timeout=2) as response:
                return response.status, json.loads(response.read())

        with urllib.request.urlopen(base + "/api/audition", timeout=2) as response:
            self.assertEqual(json.loads(response.read())["phase"], "idle")
        status, _ = post("/api/audition/start", {"plan": "demo", "transition": "3", "take_over": True})
        self.assertEqual(status, 202)
        self.assertEqual(calls[0], {"slug": "demo", "transition": 3, "from_track_id": None, "to_track_id": None,
                                    "lead_bars": None, "tail_bars": None, "take_over": True})
        post("/api/audition/start", {"plan": "demo", "from_track_id": "a", "to_track_id": "b", "lead_bars": 4})
        self.assertEqual((calls[1]["from_track_id"], calls[1]["lead_bars"], calls[1]["transition"]), ("a", 4, None))
        self.assertEqual(post("/api/audition/stop", {})[0], 200)
        self.assertEqual(calls[-1], "stop")


ARRANGE_JS = Path(__file__).parents[1] / "brain" / "web" / "arrange.js"


class ArrangeAuditionControlsTest(TestCase):
    @skipUnless(shutil.which("node"), "node is not installed")
    def test_audition_starts_only_on_press_and_steps_by_number(self) -> None:
        script = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const elements = new Map();
function element(id) {
  if (!elements.has(id)) elements.set(id, {
    innerHTML: '', textContent: '', listeners: {}, disabled: false, dataset: {},
    addEventListener(event, callback) { this.listeners[event] = callback; },
    querySelectorAll() { return []; },
  });
  return elements.get(id);
}
const auditionButton = element('audition-button');
auditionButton.dataset = {auditionIndex: '1'};
const nextButton = element('next-button');
nextButton.dataset = {auditionStep: 'next'};
element('arrange-root').querySelectorAll = selector =>
  selector === '[data-audition-index]' ? [auditionButton] : [];
element('audition-bar').querySelectorAll = selector =>
  selector === '[data-audition-step]' ? [nextButton] : [];
const snapshot = {
  tracks: ['a', 'b', 'c'].map(track_id => ({track_id, title: `Song ${track_id}`})),
  slug: 'saved-plan', bunches: [], notes: [], segments: [], rev: 'r1', revs: {}, stale: true, artifact: {version: 1},
};
const started = [];
const playing = number => ({playing: true, phase: 'loading', transition: number, count: 3,
  from_label: 'Song b', to_label: 'Song c', from_track_id: 'b', to_track_id: 'c'});
const context = vm.createContext({
  document: {getElementById: element, addEventListener() {}},
  window: {addEventListener() {}},
  setTimeout() { return 1; }, clearTimeout() {},
  client: {
    async refreshPlan() { return snapshot; },
    async auditionStatus() { return {playing: false, phase: 'idle', transition: null}; },
    async startAudition(choice) { started.push(choice); return playing(choice.transition ?? 2); },
  },
  mountPlanPicker: () => ({refresh: async () => ({slug: 'saved-plan'}), setSnapshotState() {}}),
  createTransitionEditor: () => ({close() {}}),
});
const source = fs.readFileSync(process.argv[1], 'utf8').replace(/^import .*;\n/gm, '');
vm.runInContext(source, context);
const tick = () => new Promise(resolve => setImmediate(resolve));
(async () => {
  await tick(); await tick(); await tick();
  const root = element('arrange-root');
  assert.equal((root.innerHTML.match(/data-audition-index=/g) || []).length, 2);
  assert.match(root.innerHTML, /Audition in Mixxx/);
  assert.match(element('audition-bar').innerHTML, /Nothing plays until you press it/);
  assert.match(element('audition-bar').innerHTML, /unbuilt edits/);
  assert.equal(started.length, 0, 'nothing may play before a button press');
  auditionButton.listeners.click();
  await tick(); await tick();
  assert.deepEqual(JSON.parse(JSON.stringify(started)), [{plan: 'saved-plan', from_track_id: 'b', to_track_id: 'c'}]);
  const bar = element('audition-bar').innerHTML;
  assert.match(bar, /Playing transition 2 of 3/);
  assert.match(bar, /data-audition-step="prev" >Previous/);
  assert.match(bar, /data-audition-step="stop" class="danger" >Stop/);
  nextButton.listeners.click();
  await tick(); await tick();
  assert.deepEqual(JSON.parse(JSON.stringify(started[1])), {plan: 'saved-plan', transition: 3});
  assert.match(element('audition-bar').innerHTML, /data-audition-step="next" disabled>Next/);
})().catch(error => { console.error(error); process.exit(1); });
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(ARRANGE_JS)],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    import unittest

    unittest.main()
