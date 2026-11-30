"""A mix plan's acapella-over-instrumental pair is played as the Stems page plays it.

Ernest, 2026-11-29, about the Hip-Hop Sunday plan: mix the UGK/OutKast vocal
over the Careless Whisper instrumental "just like how it'd be done in stems ...
but you're gonna incorporate that into our overall Hip-Hop Sunday mix".

Nothing here starts Mixxx: the live run is exercised on the simulated decks of
tests.test_stem_layer.
"""
from __future__ import annotations

import unittest
from unittest import mock

import numpy as np

from brain import mix_stem_layers, stem_layer_plan as slp
from hands import stem_layer
from tests.test_stem_layer import BED_ID, VOCAL_ID, FakeMixxx, StemCrateTests, StoppingMixxx, VirtualClock, _plan

EQ1 = "[EqualizerRack1_[Channel1]_Effect1]"


def _mix_plan(extra_note: str = "") -> dict:
    prev_id = "/m/prev/01 Before.mp3"
    next_id = "/m/next/01 After.mp3"
    return {
        "tracks": [
            {"track_id": prev_id, "artist": "P", "title": "Before", "bpm": 96.0},
            {"track_id": BED_ID, "artist": "Wham!", "title": "Careless Whisper (Instrumental)", "bpm": 154.0},
            {"track_id": VOCAL_ID, "artist": "UGK with Outkast", "title": "Int'l Players Anthem (Explicit Acappella)",
             "bpm": 158.0, "dj_notes": extra_note},
            {"track_id": next_id, "artist": "N", "title": "After", "bpm": 90.0},
        ],
        "segments": [
            {"from_track_id": prev_id, "to_track_id": BED_ID, "technique": "smooth_blend", "beats": 32},
            {"from_track_id": BED_ID, "to_track_id": VOCAL_ID, "technique": "vocal_over_bed", "beats": 600,
             "pitch_adjust_semitones": -1, "pitch_adjust_target": "F"},
            {"from_track_id": BED_ID, "to_track_id": next_id, "technique": "smooth_blend", "beats": 32},
        ],
        "events": [
            {"op": "load", "deck": 1, "track_id": prev_id, "cue_seconds": 0.0},
            {"op": "load", "deck": 2, "track_id": BED_ID, "cue_seconds": 10.0},
            {"op": "start", "deck": 1},
            {"op": "play_body", "deck": 1, "beats": 64, "track_id": prev_id},
            {"op": "preload_after_transition", "deck": 1, "track_id": VOCAL_ID, "cue_seconds": 0.2},
            {"op": "transition", "from_deck": 1, "to_deck": 2, "from_track": "P — Before",
             "to_track": "Wham! — Careless Whisper (Instrumental)", "technique": "smooth_blend",
             "transition_beats": 32, "moves": ["sync", "crossfade"]},
            {"op": "play_body", "deck": 2, "beats": 167, "seconds": 65.0, "track_id": BED_ID,
             "phase_anchor": {"grid_bpm": 154.0, "first_beat_seconds": 0.1, "planned_anchor_beat_index": 200,
                              "target_beat_mod4": 0, "target_beat_parity": 0}},
            {"op": "transition", "from_deck": 2, "to_deck": 1, "from_track": "Wham! — Careless Whisper (Instrumental)",
             "to_track": "UGK with Outkast — Int'l Players Anthem (Explicit Acappella)",
             "technique": "vocal_over_bed", "transition_beats": 600, "moves": ["sync", "vocal_over_bed"],
             "keep_outgoing_live": True, "bed_track_id": BED_ID, "vocal_track_id": VOCAL_ID,
             "pitch_adjust_semitones": -1, "pitch_adjust_target": "F"},
            {"op": "load", "deck": 1, "track_id": next_id, "cue_seconds": 0.0},
            {"op": "transition", "from_deck": 2, "to_deck": 1, "from_track": "Wham! — Careless Whisper (Instrumental)",
             "to_track": "N — After", "technique": "smooth_blend", "transition_beats": 32,
             "moves": ["sync", "crossfade"]},
        ],
    }


class AttachTests(unittest.TestCase):
    def setUp(self) -> None:
        StemCrateTests.setUp(self)

    def _planner(self, seen: dict):
        def plan_layer(vocal_id, bed_id, **kwargs):
            seen.update(kwargs, vocal_id=vocal_id, bed_id=bed_id)
            wanted = {key: kwargs[key] for key in ("bed_cue_seconds", "lead_bars", "vocal_level_db", "tempo_mode",
                                                    "count_shift_beats")}
            return _plan(self.index, **wanted)
        return plan_layer

    def test_a_pair_gets_the_measured_layer_and_the_instrumental_only_a_bar_of_its_own(self) -> None:
        plan = _mix_plan("layer_level_db=-4; layer_tempo=match_instrumental; layer_alone_bars=4")
        seen: dict = {}
        summary = mix_stem_layers.attach(plan, {}, plan_layer=self._planner(seen), exists=lambda path: True)
        self.assertEqual((seen["vocal_level_db"], seen["tempo_mode"], seen["lead_bars"]), (-4.0, "match_instrumental", 4))
        # alone from: its cue, the 32-beat blend at the outgoing 96 BPM, one bar of its own
        self.assertAlmostEqual(seen["bed_cue_seconds"], 10.0 + 32 * 60 / 96.0 + 4 * 60 / 154.0, places=2)
        layer_event = plan["events"][7]
        self.assertIn("stem_layer", layer_event)
        self.assertNotIn("pitch_adjust_semitones", layer_event)
        self.assertEqual(layer_event["stem_layer"]["in_mix"]["alone_bars"], 4)
        body = plan["events"][6]
        self.assertEqual(body["beats"], mix_stem_layers.BODY_GRID_BEATS)
        self.assertNotIn("phase_anchor", body)
        self.assertTrue(summary[0]["measured"])
        self.assertAlmostEqual(summary[0]["vocal_level_db"], -4.0, delta=0.05)
        self.assertIn("stem_layer", plan["segments"][1])
        self.assertNotIn("pitch_adjust_semitones", plan["segments"][1])
        self.assertEqual(plan["stem_layers"], summary)

    def test_a_pair_that_cannot_be_measured_keeps_its_beatsync_layer(self) -> None:
        plan = _mix_plan()
        before = [dict(event) for event in plan["events"]]
        summary = mix_stem_layers.attach(plan, {}, plan_layer=self._planner({}), exists=lambda path: False)
        self.assertEqual(plan["events"], before)
        self.assertFalse(summary[0]["measured"])
        self.assertIn("not on this machine", summary[0]["reason"])

        def refuses(*args, **kwargs):
            raise slp.LayerPlanError("could not tell the instrumental's snare from its kick")

        summary = mix_stem_layers.attach(_mix_plan(), {}, plan_layer=refuses, exists=lambda path: True)
        self.assertIn("could not tell", summary[0]["reason"])

    def test_the_note_overrides_come_from_the_plans_effective_notes(self) -> None:
        plan = _mix_plan()
        seen: dict = {}
        mix_stem_layers.attach(plan, {VOCAL_ID: "layer_count_shift=2"}, plan_layer=self._planner(seen),
                               exists=lambda path: True)
        self.assertEqual((seen["count_shift_beats"], seen["lead_bars"], seen["tempo_mode"]), (2, 8, "match_vocal"))
        self.assertIsNone(seen["vocal_level_db"])

    def test_a_plan_without_an_acapella_is_left_alone(self) -> None:
        plan = {"events": [{"op": "transition", "technique": "smooth_blend"}], "stem_layers": ["old"]}
        self.assertEqual(mix_stem_layers.attach(plan, {}), [])
        self.assertNotIn("stem_layers", plan)


class InMixLayerTests(unittest.TestCase):
    """The instrumental is already sounding when the layer starts, and still is afterwards."""

    def setUp(self) -> None:
        StemCrateTests.setUp(self)

    def _run(self, plan: dict, fake: FakeMixxx, clock: VirtualClock, *, played_for: float = 3.0, **kwargs) -> dict:
        def load(mixxx, deck, path, cue_fraction=0.1, cue_seconds=None, expected_bpm=None, **_):
            mixxx.decks[f"[Channel{deck}]"].position = float(cue_seconds or 0.0)

        fake.master[("[Master]", "crossfader")] = -1.0
        for key in ("parameter1", "parameter2", "parameter3"):
            fake.master[(EQ1, key)] = 1.0
        bed = fake.decks["[Channel1]"]
        bed.values.update(pregain=1.0, keylock=1.0)
        bed.position = plan["in_mix"]["bed_mix_cue_seconds"]
        fake.set("[Channel1]", "play", 1)            # the mix has the instrumental playing
        clock.sleep(played_for)
        with mock.patch("hands.run_mix_plan.load_deck", load), \
                mock.patch("hands.run_mix_plan.time.monotonic", clock):
            return stem_layer.run_layer_in_mix(fake, plan, bed_deck=1, vocal_deck=2, clock=clock,
                                               sleep=clock.sleep, **kwargs)

    def _layer(self, **kwargs) -> dict:
        plan = _plan(self.index, bed_cue_seconds=6.0, lead_bars=8, **kwargs)
        plan["in_mix"] = {"bed_mix_cue_seconds": 2.0, "alone_from_seconds": 6.0, "alone_bars": 8}
        return plan

    def test_the_snares_hold_and_the_instrumental_plays_on_restored(self) -> None:
        clock = VirtualClock()
        fake = StoppingMixxx(clock)
        plan = self._layer(vocal_level_db=-4.0)
        report = self._run(plan, fake, clock)
        self.assertTrue(report["completed"])
        self.assertLess(report["held_snares_within"], 30.0)
        bed, vocal = fake.decks["[Channel1]"], fake.decks["[Channel2]"]
        self.assertTrue(bed.playing)                                   # never stopped
        self.assertFalse(vocal.playing)
        self.assertEqual(bed.values["rate"], 0.0)                      # back at its own tempo
        self.assertAlmostEqual(bed.values["pregain"], 1.0)             # and its own level
        self.assertEqual(fake.master[(EQ1, "parameter2")], 1.0)
        self.assertEqual(fake.master[("[Master]", "crossfader")], -1.0)
        self.assertEqual((vocal.values["pregain"], vocal.values["volume"], vocal.values["quantize"]), (1.0, 1.0, 1))
        bed_volume = [value for _, group, key, value in fake.writes if (group, key) == ("[Channel1]", "volume")]
        self.assertEqual(bed_volume, [])                               # the instrumental is never faded
        stops = [value for _, group, key, value in fake.writes if (group, key) == ("[Channel1]", "play")]
        self.assertEqual(stops, [1])                                   # only the test's own start
        vocal_gains = [value for _, group, key, value in fake.writes if (group, key) == ("[Channel2]", "pregain")]
        self.assertEqual(vocal_gains[0], plan["levels"]["vocal_pregain"])      # the level set for this pair
        self.assertAlmostEqual(report["resolved_vocal_level_db"], -4.0, delta=0.05)

    def test_a_sounding_instrumental_never_jumps_in_tempo_or_level(self) -> None:
        clock = VirtualClock()
        fake = StoppingMixxx(clock)
        plan = self._layer()
        self._run(plan, fake, clock)
        vocal_start = next(at for at, group, key, value in fake.writes if (group, key, value) == ("[Channel2]", "play", 1))
        before = [(at, speed) for at, speed in fake.bed_speeds if at < vocal_start]
        steps = [abs(b[1] - a[1]) / max(b[0] - a[0], 0.05) for a, b in zip(before, before[1:])]
        self.assertLess(max(steps), 0.05)            # tempo: no more than a few percent a second, never a step
        self.assertLess(abs(before[0][1] - 1.0), 0.003)                # and the first move is tiny
        gains = [value for _, group, key, value in fake.writes if (group, key) == ("[Channel1]", "pregain")]
        self.assertLess(max(abs(b - a) for a, b in zip([1.0, *gains], gains)), 0.02)
        self.assertAlmostEqual(min(gains), plan["levels"]["bed_pregain"], places=2)

    def test_reaching_the_layer_late_moves_the_vocal_whole_bars_and_never_a_single_beat(self) -> None:
        plan = self._layer()
        bed_map, _ = stem_layer._maps(plan)
        planned = plan["bed"]["entry_index"]
        late = bed_map.index_at(bed_map.time_at(planned) + 3.0)          # already past the planned start
        entry = stem_layer.in_mix_entry(plan, late)
        self.assertGreater(entry, planned)
        self.assertEqual((entry - planned) % 4, 0)
        self.assertEqual(stem_layer.in_mix_entry(plan, planned - 40.0), planned)

        clock = VirtualClock()
        fake = StoppingMixxx(clock)
        report = self._run(plan, fake, clock, played_for=40.0)
        self.assertLess(report["held_snares_within"], 30.0)

    def test_a_short_instrumental_fades_the_vocal_gently_and_keeps_room_for_the_next_blend(self) -> None:
        clock = VirtualClock()
        fake = StoppingMixxx(clock)
        plan = self._layer()
        last = len(plan["bed"]["beat_map"]["beats"]) - 1
        self._run(plan, fake, clock, reserve_beats=last - (plan["bed"]["entry_index"] + 60))
        fades = [(at, value) for at, group, key, value in fake.writes
                 if (group, key) == ("[Channel2]", "volume") and 0.0 < value < 1.0]
        self.assertGreater(fades[-1][0] - fades[0][0], 8.0)              # 16 counts, not a cut
        self.assertTrue(fake.decks["[Channel1]"].playing)

    def test_the_grid_origin_of_a_playing_deck_ignores_a_stale_position(self) -> None:
        clock = VirtualClock()

        class Lagging(FakeMixxx):
            """The position slider updates 15 times a second; beat_distance is exact."""

            def get(self, group, key):
                value = super().get(group, key)
                if key == "playposition" and group == "[Channel1]":
                    deck = self.decks[group]
                    stale = np.floor(deck.position * 15) / 15
                    return stale / deck.duration
                return value

        fake = Lagging(clock)
        fake.decks["[Channel1]"].position = 12.345
        fake.set("[Channel1]", "play", 1)
        clock.sleep(1.0)
        origin = stem_layer.playing_grid_origin(fake, "[Channel1]", clock.sleep)
        period = 60 / 154.0
        error = ((origin + period / 2) % period) - period / 2              # the fake's grid starts at 0
        self.assertLess(abs(error), 0.012)


class SpeedAlignmentTests(unittest.TestCase):
    def test_an_acapella_pressed_at_another_speed_is_still_timed_from_its_full_mix(self) -> None:
        # AZ "Hey AZ (Acappella)" runs 0.42% slow against the 12-inch's Dirty Version: at equal
        # speed the match smears and the halves disagree by half a second.
        sr = slp.ANALYSIS_SR
        rng = np.random.default_rng(11)
        seconds = 120
        vocal = np.zeros(sr * seconds, dtype=np.float32)
        t = 0.3
        while t < seconds - 1:
            n = int(sr * rng.uniform(0.08, 0.3))
            start = int(t * sr)
            burst = rng.normal(0, 0.3, n).astype(np.float32) * np.hanning(n).astype(np.float32)
            vocal[start:start + n] += np.convolve(burst, np.ones(4) / 4, mode="same").astype(np.float32)
            t += rng.uniform(0.15, 0.6)
        ratio, offset = 0.9958, 2.5
        squeezed = np.interp(np.arange(int(len(vocal) * ratio)) / ratio, np.arange(len(vocal)), vocal).astype(np.float32)
        full = np.zeros(int(sr * (seconds + 6)), dtype=np.float32)
        full[int(offset * sr):int(offset * sr) + len(squeezed)] += squeezed
        beat = int(sr * 60 / 94)
        for k in range(0, len(full) - 400, beat):
            full[k:k + 400] += rng.normal(0, 0.5, 400).astype(np.float32)
        aligned = slp.align_to_sibling(vocal, full, sr=sr)
        self.assertTrue(aligned["usable"], aligned)
        self.assertAlmostEqual(aligned["speed_ratio"], ratio, delta=0.0003)
        self.assertAlmostEqual(aligned["offset_seconds"], offset, delta=0.03)
        beats = slp.BeatMap(np.arange(0.5, 120.0, 60 / 94), 1).shifted(offset, 121.0, aligned["speed_ratio"])
        self.assertAlmostEqual(float(np.diff(beats.beats).mean()), 60 / 94 / ratio, delta=0.0005)

    def test_unrelated_audio_is_not_forced_to_fit_at_some_other_speed(self) -> None:
        sr = slp.ANALYSIS_SR
        rng = np.random.default_rng(3)
        vocal = rng.normal(0, 0.2, sr * 40).astype(np.float32) * (rng.random(sr * 40) > 0.7)
        other = rng.normal(0, 0.2, sr * 44).astype(np.float32) * (rng.random(sr * 44) > 0.7)
        aligned = slp.align_to_sibling(vocal, other, sr=sr)
        self.assertFalse(aligned["usable"])
        self.assertEqual(aligned["speed_ratio"], 1.0)


if __name__ == "__main__":
    unittest.main()


class RunnerHookTests(unittest.TestCase):
    """hands.run_mix_plan hands a measured layer to the Stems performer, on the mix's own decks."""

    def setUp(self) -> None:
        StemCrateTests.setUp(self)

    def test_a_transition_with_a_measured_layer_is_performed_by_the_stems_performer(self) -> None:
        from hands import run_mix_plan

        clock = VirtualClock()
        fake = FakeMixxx(clock)
        layer = _plan(self.index)
        event = {"op": "transition", "from_deck": 2, "to_deck": 1, "technique": "vocal_over_bed",
                 "moves": ["sync", "vocal_over_bed", "stem_layer"], "transition_beats": 308,
                 "keep_outgoing_live": True, "stem_layer": layer, "stem_layer_reserve_beats": 36,
                 "_bed_grid_origin": 0.25}
        with mock.patch("hands.stem_layer.run_layer_in_mix", return_value={"completed": True}) as performed:
            run_mix_plan.perform_transition(fake, event, port=1)
        performed.assert_called_once()
        kwargs = performed.call_args.kwargs
        self.assertEqual((kwargs["bed_deck"], kwargs["vocal_deck"]), (2, 1))
        self.assertEqual((kwargs["bed_origin"], kwargs["reserve_beats"]), (0.25, 36.0))
        self.assertIs(performed.call_args.args[1], layer)
        self.assertEqual(fake.master, {})                       # the old beatsync layer did not run as well

    def test_the_bed_decks_grid_origin_is_noted_when_it_is_loaded(self) -> None:
        from hands import run_mix_plan

        clock = VirtualClock()
        fake = FakeMixxx(clock)
        fake.decks["[Channel1]"].position = 10.0                # loaded and stopped at its cue
        origins: dict = {}
        run_mix_plan._note_layer_bed(fake, 1, BED_ID, {BED_ID}, origins)
        period = 60 / 154.0
        self.assertEqual(origins[1][0], BED_ID)
        self.assertAlmostEqual(origins[1][1] % period, 0.0, places=6)    # the fake's grid starts at 0
        run_mix_plan._note_layer_bed(fake, 1, "/m/other.mp3", {BED_ID}, origins)
        self.assertNotIn(1, origins)                            # another song on that deck clears it

    def test_a_built_plan_with_a_layer_passes_the_runners_own_checks(self) -> None:
        from hands import run_mix_plan

        plan = _mix_plan()
        mix_stem_layers.attach(plan, {}, plan_layer=lambda v, b, **kw: _plan(
            self.index, **{k: kw[k] for k in ("bed_cue_seconds", "lead_bars")}), exists=lambda path: True)
        events = plan["events"]
        run_mix_plan.check_gentle_blends(events)
        run_mix_plan.check_no_abrupt_exits(events)
        for event in events:
            run_mix_plan.backbeat_options(event)
        import json
        json.dumps(plan)                                        # the layer is plain JSON


class BunchOrderTests(unittest.TestCase):
    """An ordered bunch is one unit to the order optimizer; an acapella never seats it."""

    def test_a_bunch_is_scored_in_on_its_first_song_and_out_on_its_last(self) -> None:
        from brain.library import Track
        from brain.mix_optimizer import MixGraph

        def track(name: str, bpm: float, key: str) -> Track:
            return Track(track_id=name, artist="A", title=name, bpm=bpm, key=key)

        slow, fast, after = track("head", 90.0, "Am"), track("tail", 110.0, "Am"), track("next", 111.0, "Am")
        plain = MixGraph([slow, after])
        bunched = MixGraph([slow, after], exits={"head": fast})
        i, j = bunched.index["head"], bunched.index["next"]
        self.assertGreater(bunched.weight[i][j], plain.weight[i][j])     # left on the 110, not the 90
        self.assertEqual(bunched.weight[j][i], plain.weight[j][i])       # entered on the 90 either way

    def test_mix_opener_and_mix_closer_notes_pin_the_ends_without_other_meaning(self) -> None:
        from brain.mix_order_brief import apply_note_endpoints

        rows = [{"track_id": "/a.mp3", "artist": "A", "title": "One", "dj_notes": ""},
                {"track_id": "/b.mp3", "artist": "B", "title": "Two", "dj_notes": "Opens the set. mix_opener"},
                {"track_id": "/c.mp3", "artist": "C", "title": "Three", "dj_notes": "mix_closer"}]
        constraints: dict = {"opener_id": None}
        notes = apply_note_endpoints(rows, constraints)
        from brain.mix_order_brief import short_ids

        ids = {row["track_id"]: sid for sid, row in short_ids(rows).items()}
        self.assertEqual(constraints["opener_id"], ids["/b.mp3"])
        self.assertEqual(constraints["closer_id"], ids["/c.mp3"])
        self.assertIn("DJ note mix_opener: pinned as opener", notes)
