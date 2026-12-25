"""The second snare read (downbeat frames) and the built-plan checker.

Frames are synthetic: a beat activation on every musical beat and a downbeat
activation on every fourth one, exactly as Beat This! reports them, so the
tests state where the bar is and need no audio or model.
"""
import json
import os
import tempfile
from pathlib import Path
from unittest import TestCase

import numpy as np

from brain import backbeat_check, downbeat_frames, snare_lattice
from brain.downbeat_frames import FPS


def frames(*, bpm, first, downbeat_at, beats_per_grid=1, seconds=240.0, quiet_until=0.0):
    """Activations for a song whose musical beat is ``beats_per_grid`` grid beats long.

    ``downbeat_at``: grid index of a bar's "1". ``quiet_until``: no beat before this second.
    """
    n = int(seconds * FPS)
    beat, down = np.full(n, -8.0, dtype=np.float32), np.full(n, -8.0, dtype=np.float32)
    period = 60.0 / bpm
    index = downbeat_at % (4 * beats_per_grid) - 4 * beats_per_grid
    while True:
        t = first + index * period
        if t >= seconds - 1:
            break
        if t >= max(0.0, quiet_until) and (index - downbeat_at) % beats_per_grid == 0:
            i = int(round(t * FPS))
            beat[i] = 8.0
            if (index - downbeat_at) % (4 * beats_per_grid) == 0:
                down[i] = 8.0
        index += 1
    return beat, down


def lattice(fr, bpm, first, start=64, beats=64):
    return snare_lattice.read(fr, bpm=bpm, first_beat_seconds=first, start_beat=start, beats=beats)


class SnareLatticeTest(TestCase):
    def test_an_ordinary_grid_puts_the_snare_one_beat_after_the_downbeat(self):
        for downbeat, residue in ((0, 1), (1, 0), (2, 1), (3, 0)):
            read = lattice(frames(bpm=90.0, first=0.4, downbeat_at=downbeat), 90.0, 0.4)
            self.assertTrue(read["ok"])
            self.assertEqual((read["mult"], read["modulus"], read["residue"]), (1, 2, residue))
            self.assertGreater(read["confidence"], 0.9)

    def test_calling_beat_three_the_downbeat_gives_the_same_snares(self):
        one = lattice(frames(bpm=90.0, first=0.4, downbeat_at=0), 90.0, 0.4)
        three = lattice(frames(bpm=90.0, first=0.4, downbeat_at=2), 90.0, 0.4)
        self.assertEqual(one["residue"], three["residue"])

    def test_a_grid_that_counts_twice_per_beat_has_a_snare_every_fourth_grid_beat(self):
        # Firm Family: 170 BPM grid on an 85 BPM song, real beats on the odd grid beats.
        read = lattice(frames(bpm=170.0, first=0.044, downbeat_at=3, beats_per_grid=2), 170.0, 0.044)
        self.assertEqual((read["mult"], read["modulus"]), (2, 4))
        self.assertEqual(read["residue"], (3 + 2) % 4)

    def test_a_window_with_no_beat_is_refused(self):
        fr = frames(bpm=90.0, first=0.4, downbeat_at=0, quiet_until=200.0)
        read = lattice(fr, 90.0, 0.4, start=16, beats=64)
        self.assertFalse(read["ok"])
        self.assertIn("no steady beat", read["why"])

    def test_a_grid_at_half_the_heard_tempo_is_refused(self):
        fr = frames(bpm=180.0, first=0.4, downbeat_at=0)  # the model hears 180
        read = lattice(fr, 90.0, 0.4)                     # but the grid says 90
        self.assertFalse(read["ok"])
        self.assertIn("twice the grid tempo", read["why"])

    def test_no_frames_no_read(self):
        self.assertIsNone(snare_lattice.read(None, bpm=90.0, first_beat_seconds=0.4, start_beat=0, beats=64))

    def test_a_window_is_settled_only_when_the_whole_song_agrees(self):
        song = lattice(frames(bpm=90.0, first=0.4, downbeat_at=0), 90.0, 0.4, start=16, beats=300)
        same = lattice(frames(bpm=90.0, first=0.4, downbeat_at=0), 90.0, 0.4)
        other = lattice(frames(bpm=90.0, first=0.4, downbeat_at=1), 90.0, 0.4)
        self.assertTrue(snare_lattice.settled(same, song))
        self.assertFalse(snare_lattice.settled(other, song))
        self.assertFalse(snare_lattice.settled({"ok": False, "why": "x"}, song))
        self.assertFalse(snare_lattice.settled(same, None))


class SeamOffsetTest(TestCase):
    def reads(self, out_downbeat, in_downbeat):
        out = lattice(frames(bpm=90.0, first=0.4, downbeat_at=out_downbeat), 90.0, 0.4)
        inc = lattice(frames(bpm=90.0, first=0.2, downbeat_at=in_downbeat), 90.0, 0.2)
        return out, inc

    def test_downbeat_on_downbeat_is_together(self):
        out, inc = self.reads(0, 0)
        self.assertEqual(snare_lattice.seam_offset(out, inc, anchor_beat=400, cue_beat=0), 0.0)

    def test_one_beat_out_is_one_beat_apart(self):
        out, inc = self.reads(0, 0)
        self.assertEqual(snare_lattice.seam_offset(out, inc, anchor_beat=401, cue_beat=0), 1.0)

    def test_the_planned_one_beat_jump_brings_them_together(self):
        out, inc = self.reads(0, 0)
        self.assertEqual(snare_lattice.seam_offset(out, inc, anchor_beat=401, cue_beat=0 + 1), 0.0)

    def test_half_a_bar_out_still_has_the_snares_together(self):
        out, inc = self.reads(0, 0)
        self.assertEqual(snare_lattice.seam_offset(out, inc, anchor_beat=402, cue_beat=0), 0.0)

    def test_an_incoming_double_time_grid_one_grid_beat_out_is_half_a_beat(self):
        out = lattice(frames(bpm=85.0, first=0.4, downbeat_at=0), 85.0, 0.4)
        inc = lattice(frames(bpm=170.0, first=0.044, downbeat_at=1, beats_per_grid=2), 170.0, 0.044)
        self.assertEqual(snare_lattice.seam_offset(out, inc, anchor_beat=400, cue_beat=1, ratio=2.0), 0.0)
        self.assertEqual(snare_lattice.seam_offset(out, inc, anchor_beat=400, cue_beat=0, ratio=2.0), 0.5)
        self.assertEqual(snare_lattice.seam_offset(out, inc, anchor_beat=401, cue_beat=1, ratio=2.0), 1.0)

    def test_songs_heard_at_different_tempo_levels_are_not_compared(self):
        # A 120 BPM grid heard in half time against one heard at 120: a guess either way.
        out = lattice(frames(bpm=120.0, first=0.4, downbeat_at=0), 120.0, 0.4)
        inc = lattice(frames(bpm=120.0, first=0.2, downbeat_at=1, beats_per_grid=2), 120.0, 0.2)
        self.assertIsNone(snare_lattice.seam_offset(out, inc, anchor_beat=400, cue_beat=0))
        self.assertEqual(snare_lattice.grid_ratio(85.0, 170.0), 2.0)
        self.assertEqual(snare_lattice.grid_ratio(170.0, 85.0), 0.5)
        self.assertEqual(snare_lattice.grid_ratio(91.0, 94.0), 1.0)


class FrameStoreTest(TestCase):
    def test_frames_round_trip_and_go_stale_when_the_file_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Path(folder) / "frames.sqlite3"
            song = Path(folder) / "song.mp3"
            song.write_bytes(b"one")
            beat, down = frames(bpm=90.0, first=0.4, downbeat_at=0, seconds=20.0)
            self.assertIsNone(downbeat_frames.load(str(song), store))
            self.assertEqual(downbeat_frames.missing([str(song)], store), [str(song)])
            downbeat_frames.save(str(song), beat, down, store)
            loaded = downbeat_frames.load(str(song), store)
            self.assertEqual(len(loaded[0]), len(beat))
            self.assertTrue(np.allclose(loaded[1], down, atol=0.01))
            self.assertEqual(downbeat_frames.missing([str(song)], store), [])
            song.write_bytes(b"a different recording")
            os.utime(song, ns=(1, 1))
            self.assertIsNone(downbeat_frames.load(str(song), store))

    def test_frames_survive_an_unmounted_volume(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Path(folder) / "frames.sqlite3"
            song = Path(folder) / "song.mp3"
            song.write_bytes(b"one")
            beat, down = frames(bpm=90.0, first=0.4, downbeat_at=0, seconds=20.0)
            downbeat_frames.save(str(song), beat, down, store)
            song.unlink()
            self.assertIsNotNone(downbeat_frames.load(str(song), store))


OUT_ID, IN_ID = "/music/out.mp3", "/music/in.mp3"


def plan(*, anchor=400, cue_beat=0, moves=("sync", "crossfade"), body_extra=None, out_bpm=90.0, in_bpm=90.0):
    in_first = 0.2
    return {
        "segments": [{"from_track_id": OUT_ID, "to_track_id": IN_ID}],
        "events": [
            {"op": "load", "deck": 1, "track_id": OUT_ID, "cue_seconds": 0.4, "cue_beat_index": 0},
            {"op": "load", "deck": 2, "track_id": IN_ID, "cue_seconds": in_first + cue_beat * 60.0 / in_bpm,
             "cue_beat_index": cue_beat},
            {"op": "play_body", "deck": 1, "track_id": OUT_ID, "beats": 300,
             "phase_anchor": {"grid_bpm": out_bpm, "first_beat_seconds": 0.4, "planned_anchor_beat_index": anchor,
                              "target_beat_mod4": anchor % 4, "target_beat_parity": anchor % 2},
             "backbeat": {"status": "unverified"}, **(body_extra or {})},
            {"op": "transition", "from_deck": 1, "to_deck": 2, "from_track": "Out", "to_track": "In",
             "technique": "standard_blend", "transition_beats": 32, "moves": list(moves)},
        ],
    }


def run_check(the_plan, *, out_downbeat=0, in_downbeat=0, planner=None, with_frames=True, out_bpm=90.0, in_bpm=90.0):
    """planner: (outgoing parity, incoming parity, confidence) for the drum read, or None for a weak one."""
    out_parity, in_parity, confidence = planner or (0, 0, 0.0)
    beat_phase = {
        OUT_ID: {"snare_parity": out_parity, "confidence": confidence, "bpm": out_bpm, "first_beat_seconds": 0.4},
        IN_ID: {"snare_parity": in_parity, "confidence": confidence, "bpm": in_bpm, "first_beat_seconds": 0.2},
    }
    store = {
        OUT_ID: frames(bpm=out_bpm, first=0.4, downbeat_at=out_downbeat, seconds=400.0),
        IN_ID: frames(bpm=in_bpm, first=0.2, downbeat_at=in_downbeat, seconds=400.0),
    }
    return backbeat_check.check(
        the_plan, beat_phase=beat_phase, window_reader=lambda track, grid, beat: None,
        frames_loader=(store.get if with_frames else (lambda track: None)),
    )


class BackbeatCheckTest(TestCase):
    def test_both_reads_together(self):
        # anchor 400 (even), cue 0: snares on odd beats of both songs
        rows = run_check(plan(), planner=(1, 1, 0.6))
        self.assertEqual(rows[0]["verdict"], "together")
        self.assertFalse(backbeat_check.fixable(rows[0]))

    def test_both_reads_one_beat_apart_is_the_only_thing_written(self):
        the_plan = plan(anchor=401)
        rows = run_check(the_plan, planner=(1, 1, 0.6))
        self.assertEqual(rows[0]["verdict"], "apart")
        self.assertTrue(backbeat_check.fixable(rows[0]))
        changed = backbeat_check.apply_fixes(the_plan, rows, stamp="2026-12-23")
        self.assertEqual(changed, [1])
        transition = the_plan["events"][3]
        self.assertEqual(transition["moves"], ["sync", "snare_align", "crossfade"])
        backbeat = the_plan["events"][2]["backbeat"]
        self.assertEqual((backbeat["snares"], backbeat["one_beat_jump"]), ("one_beat_apart", True))
        self.assertIn("not yet heard", backbeat["checked"])
        # and with the jump in place both reads now call it together
        self.assertEqual(run_check(the_plan, planner=(1, 1, 0.6))[0]["verdict"], "together")

    def test_a_jump_that_makes_it_worse_is_taken_out(self):
        the_plan = plan(anchor=400, moves=("sync", "snare_align", "crossfade"))
        rows = run_check(the_plan, planner=(1, 1, 0.6))
        self.assertEqual(rows[0]["verdict"], "apart")
        backbeat_check.apply_fixes(the_plan, rows, stamp="2026-12-23")
        self.assertEqual(the_plan["events"][3]["moves"], ["sync", "crossfade"])
        self.assertFalse(the_plan["events"][2]["backbeat"]["one_beat_jump"])

    def test_one_read_alone_never_writes(self):
        the_plan = plan(anchor=401)
        lattice_only = run_check(the_plan, planner=None)
        self.assertEqual(lattice_only[0]["verdict"], "likely_apart")
        planner_only = run_check(the_plan, planner=(1, 1, 0.6), with_frames=False)
        self.assertEqual(planner_only[0]["verdict"], "likely_apart")
        self.assertIn("no downbeat frames", planner_only[0]["lattice_note"])
        for rows in (lattice_only, planner_only):
            self.assertFalse(backbeat_check.fixable(rows[0]))
            self.assertEqual(backbeat_check.apply_fixes(the_plan, rows, stamp="x"), [])

    def test_a_sure_planner_read_against_the_lattice_is_disputed_not_written(self):
        # SWV You're The One -> I'm So Into You: the drum read said apart with 0.95, the ear said right.
        rows = run_check(plan(anchor=400), planner=(1, 0, 0.6))
        self.assertEqual(rows[0]["verdict"], "disputed")
        self.assertFalse(backbeat_check.fixable(rows[0]))

    def test_a_weak_planner_read_does_not_outvote_the_lattice(self):
        rows = run_check(plan(anchor=400), planner=(1, 0, 0.18))
        self.assertEqual(rows[0]["verdict"], "likely_together")

    def test_a_blend_locked_by_ear_is_never_written(self):
        the_plan = plan(anchor=401, body_extra={"backbeat": {"status": "listener_locked"}})
        rows = run_check(the_plan, planner=(1, 1, 0.6))
        self.assertEqual(rows[0]["verdict"], "apart")
        self.assertTrue(rows[0]["locked"])
        self.assertEqual(backbeat_check.apply_fixes(the_plan, rows, stamp="x"), [])
        self.assertEqual(the_plan["events"][3]["moves"], ["sync", "crossfade"])

    def test_measured_starts_effects_and_unsynced_blends_are_skipped(self):
        for change, why in (
            ({"backbeat_start": {"version": 1}}, "measured start"),
            ({"technique": "album_segue"}, "effect or layer"),
            ({"moves": ["rate_nudge_in", "crossfade"]}, "no beat sync"),
            ({"incoming_bpm_target": 152.0}, "no beat sync"),
        ):
            the_plan = plan()
            the_plan["events"][3].update(change)
            row = run_check(the_plan, planner=(1, 1, 0.6))[0]
            self.assertEqual(row["verdict"], "skipped")
            self.assertIn(why, row["why"])

    def combo_plan(self, *, anchor, hold=0, lead=16, lock=True):
        the_plan = plan(anchor=anchor)
        the_plan["events"][3].update(
            technique="echo_filter_exit", transition_beats=16, moves=["eq_restore"],
            fx_combo={"name": "echo_high_pass", "entry_after_fade": True, "incoming_lead_beats": lead,
                      "outgoing_hold_beats": hold, "phase_lock": lock})
        return the_plan

    def test_a_beat_locked_fx_handoff_is_checked_at_the_beat_its_incoming_enters(self):
        # incoming enters on the handoff's own start beat (lead = exit + hold): anchor 400, cue 0
        row = run_check(self.combo_plan(anchor=400, hold=8, lead=24), planner=(1, 1, 0.6))[0]
        self.assertEqual((row["verdict"], row["anchor_beat"], row["combo"]), ("together", 400, True))
        # one beat early on purpose (where a blend used the one-beat jump): judged there, with no jump
        row = run_check(self.combo_plan(anchor=399, hold=9, lead=25), planner=(1, 1, 0.6))[0]
        self.assertEqual((row["verdict"], row["anchor_beat"], row["jump"]), ("apart", 399, False))
        # incoming enters later than the start: 16 + 4 - 16 = 4 beats in
        row = run_check(self.combo_plan(anchor=396, hold=4, lead=16), planner=(1, 1, 0.6))[0]
        self.assertEqual((row["verdict"], row["anchor_beat"]), ("together", 400))

    def test_an_fx_handoff_is_never_rewritten_and_a_separated_one_is_not_a_blend(self):
        apart = self.combo_plan(anchor=401, hold=8, lead=24)
        rows = run_check(apart, planner=(1, 1, 0.6))
        self.assertEqual(rows[0]["verdict"], "apart")           # reported for a listen ...
        self.assertFalse(backbeat_check.fixable(rows[0]))        # ... but its entry beat is authored
        self.assertEqual(backbeat_check.apply_fixes(apart, rows, stamp="x"), [])
        self.assertEqual(apart["events"][3]["moves"], ["eq_restore"])
        for kw in (dict(lead=0), dict(lock=False), dict(lead=16.5)):
            row = run_check(self.combo_plan(anchor=400, **kw), planner=(1, 1, 0.6))[0]
            self.assertEqual(row["verdict"], "skipped", msg=str(kw))

    def settle(self, the_plan, *, planner=None, with_frames=True, in_downbeat=0, in_bpm=90.0, stored=None):
        """What a fresh Build does. The readers are those of run_check."""
        out_parity, in_parity, confidence = planner or (0, 0, 0.0)
        beat_phase = {
            OUT_ID: {"snare_parity": out_parity, "confidence": confidence, "bpm": 90.0, "first_beat_seconds": 0.4},
            IN_ID: {"snare_parity": in_parity, "confidence": confidence, "bpm": in_bpm, "first_beat_seconds": 0.2},
        }
        store = stored if stored is not None else {
            OUT_ID: frames(bpm=90.0, first=0.4, downbeat_at=0, seconds=400.0),
            IN_ID: frames(bpm=in_bpm, first=0.2, downbeat_at=in_downbeat, seconds=400.0),
        }
        the_plan["tracks"] = [{"track_id": track, "cue_seconds": 0.2, "bpm": in_bpm} for track in (OUT_ID, IN_ID)]
        return backbeat_check.settle_new_build(
            the_plan, stamp="2026-12-24", beat_phase=beat_phase, window_reader=lambda track, grid, beat: None,
            frames_loader=store.get if with_frames else (lambda track: None))

    def test_a_fresh_build_follows_the_second_read_even_against_the_drum_read(self):
        for planner in (None, (1, 1, 0.6), (1, 0, 0.6)):  # no call, agrees, disagrees
            with self.subTest(planner=planner):
                the_plan = plan(anchor=401)
                summary = self.settle(the_plan, planner=planner)
                self.assertEqual((summary["corrected"], summary["together"], summary["songs_not_measured"]), ([1], [], []))
                self.assertEqual(the_plan["events"][3]["moves"], ["sync", "snare_align", "crossfade"])
                self.assertEqual(the_plan["events"][2]["backbeat"]["second_read"], "corrected")
                self.assertIs(the_plan["backbeat_check"], summary)
                self.assertIn("snares together on 1 blends (1 of them after a small move just now)", backbeat_check.in_plain_words(summary))
                # Building on the result changes nothing more.
                self.assertEqual(self.settle(the_plan, planner=planner)["together"], [1])

    def test_a_fresh_build_never_moves_a_song_on_the_drum_read_alone(self):
        the_plan = plan(anchor=401)
        summary = self.settle(the_plan, planner=(1, 1, 0.9), with_frames=False)
        self.assertEqual((summary["corrected"], summary["unsure"], len(summary["songs_not_measured"])), ([], [1], 2))
        self.assertEqual(the_plan["events"][3]["moves"], ["sync", "crossfade"])

    def test_a_fresh_build_keeps_what_an_ear_or_an_author_decided(self):
        locked = plan(anchor=401, body_extra={"backbeat": {"status": "listener_locked"}})
        self.assertEqual(self.settle(locked)["apart"], [1])
        combo = self.combo_plan(anchor=401, hold=8, lead=24)
        self.assertEqual(self.settle(combo)["apart"], [1])
        self.assertEqual((locked["events"][3]["moves"], combo["events"][3]["moves"]), (["sync", "crossfade"], ["eq_restore"]))

    def test_a_start_from_a_dj_note_stays_and_the_outgoing_song_leaves_a_beat_earlier(self):
        for source in ("dj_notes", "guided_human_downbeat", "mandatory_start"):
            with self.subTest(source):
                the_plan = plan(anchor=401)
                the_plan["events"][1]["cue_source"] = source
                ride = the_plan["events"][2]
                before = ride["beats"]
                self.assertEqual(self.settle(the_plan)["corrected"], [1])
                self.assertEqual(the_plan["events"][3]["moves"], ["sync", "crossfade"])
                self.assertEqual((the_plan["events"][1]["cue_seconds"], the_plan["events"][1]["cue_beat_index"]), (0.2, 0))
                self.assertEqual((ride["beats"], ride["phase_anchor"]["planned_anchor_beat_index"]), (before - 1, 400))
                self.assertEqual((ride["phase_anchor"]["target_beat_mod4"], ride["phase_anchor"]["target_beat_parity"]), (0, 0))
                self.assertIn("the outgoing song leaves 1 grid beat(s) earlier", ride["backbeat"]["checked"])

    def test_write_on_a_built_mix_never_slides_a_start_from_a_dj_note(self):
        the_plan = plan(anchor=401)
        the_plan["events"][1]["cue_source"] = "dj_notes"
        rows = run_check(the_plan, planner=(1, 1, 0.6))
        self.assertEqual(rows[0]["verdict"], "apart")
        self.assertEqual(backbeat_check.apply_fixes(the_plan, rows, stamp="x"), [])

    def double_time_plan(self, *, cue_source="phrase_intro", following=None):
        """An 85 BPM song gridded at 180 comes in on an off-beat; it later rides 200 grid beats."""
        the_plan = plan(anchor=400, in_bpm=180.0)
        the_plan["events"][1]["cue_source"] = cue_source
        ride = {"op": "play_body", "deck": 2, "track_id": IN_ID, "beats": 200,
                "phase_anchor": {"grid_bpm": 180.0, "first_beat_seconds": 0.2, "planned_anchor_beat_index": 264}, **(following or {})}
        the_plan["events"] += [ride, {"op": "transition", "from_deck": 2, "to_deck": 1, "technique": "standard_blend",
                                      "transition_beats": 32, "moves": ["fade"]}]
        return the_plan

    def settle_double_time(self, the_plan, downbeat_at):
        stored = {OUT_ID: frames(bpm=90.0, first=0.4, downbeat_at=0, seconds=400.0),
                  IN_ID: frames(bpm=180.0, first=0.2, downbeat_at=downbeat_at, beats_per_grid=2, seconds=400.0)}
        return self.settle(the_plan, in_bpm=180.0, stored=stored)

    def test_a_start_on_the_off_beat_of_a_double_time_grid_is_moved(self):
        the_plan = self.double_time_plan()
        summary = self.settle_double_time(the_plan, 3)
        self.assertEqual((summary["corrected"], summary["apart"]), ([1], []))
        self.assertEqual(the_plan["events"][3]["moves"], ["sync", "crossfade"])
        load, ride = the_plan["events"][1], the_plan["events"][4]
        self.assertEqual((load["cue_beat_index"], load["cue_source"]), (3, "phrase_intro+second_read"))
        self.assertAlmostEqual(load["cue_seconds"], 0.2 + 3 * 60.0 / 180.0, places=3)
        self.assertEqual(ride["beats"], 197)  # so the next blend still starts where it was planned
        self.assertEqual(ride["phase_anchor"]["planned_anchor_beat_index"], 264)

    def test_a_blend_out_of_a_double_time_grid_starts_a_little_earlier_or_later(self):
        the_plan = plan(anchor=400, out_bpm=180.0)
        stored = {OUT_ID: frames(bpm=180.0, first=0.4, downbeat_at=1, beats_per_grid=2, seconds=400.0),
                  IN_ID: frames(bpm=90.0, first=0.2, downbeat_at=0, seconds=400.0)}
        summary = self.settle(the_plan, stored=stored)
        self.assertEqual((summary["corrected"], summary["apart"]), ([1], []))
        ride = the_plan["events"][2]
        moved = ride["phase_anchor"]["planned_anchor_beat_index"] - 400
        self.assertIn(moved, (1, -1))
        self.assertEqual(ride["beats"], 300 + moved)
        self.assertEqual(ride["phase_anchor"]["target_beat_mod4"], (400 + moved) % 4)

    def test_a_start_somebody_chose_is_reported_instead_of_moved(self):
        for change in ({"cue_source": "dj_notes"}, {"following": {"trust_ride_beats": True}}, {"following": {"skip_beats": 32}}):
            with self.subTest(change):
                the_plan = self.double_time_plan(**change)
                self.assertEqual(self.settle_double_time(the_plan, 3)["apart"], [1])
                self.assertEqual((the_plan["events"][1]["cue_beat_index"], the_plan["events"][4]["beats"]), (0, 200))

    def test_neither_read_is_unknown(self):
        rows = run_check(plan(), planner=None, with_frames=False)
        self.assertEqual(rows[0]["verdict"], "unknown")

    def test_a_double_time_grid_is_left_to_the_lattice(self):
        the_plan = plan(anchor=400, cue_beat=1, out_bpm=85.0, in_bpm=170.0)
        beat_phase = {
            OUT_ID: {"snare_parity": 1, "confidence": 0.9, "bpm": 85.0, "first_beat_seconds": 0.4},
            IN_ID: {"snare_parity": 0, "confidence": 0.9, "bpm": 170.0, "first_beat_seconds": 0.2},
        }
        store = {
            OUT_ID: frames(bpm=85.0, first=0.4, downbeat_at=0, seconds=400.0),
            IN_ID: frames(bpm=170.0, first=0.2, downbeat_at=1, beats_per_grid=2, seconds=400.0),
        }
        row = backbeat_check.check(the_plan, beat_phase=beat_phase, window_reader=lambda *a: None,
                                   frames_loader=store.get)[0]
        self.assertIsNone(row["planner"])  # odd/even does not apply to that grid
        self.assertEqual(row["ratio"], 2.0)
        self.assertEqual(row["verdict"], "likely_together")

    def test_report_names_the_blends_worth_a_listen(self):
        rows = run_check(plan(anchor=401), planner=(1, 1, 0.6))
        text = backbeat_check.report(rows)
        self.assertIn("1 blends: 1 apart", text)
        self.assertIn("Out -> In", text)

    def test_the_command_writes_a_backup_and_keeps_the_builders_format(self):
        the_plan = plan(anchor=401)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "mix_plan.json"
            path.write_text(json.dumps(the_plan, indent=2))
            rows = run_check(json.loads(path.read_text()), planner=(1, 1, 0.6))
            import io
            from contextlib import redirect_stdout
            from unittest.mock import patch

            with patch.object(backbeat_check, "check", return_value=rows), redirect_stdout(io.StringIO()):
                backbeat_check.main(["--plan", str(path), "--write"])
            written = path.read_text()
            self.assertFalse(written.endswith("\n"))  # the file had no trailing newline: keep it so
            self.assertIn("snare_align", json.loads(written)["events"][3]["moves"])
            backups = [p for p in Path(folder).iterdir() if "before-backbeat-check" in p.name]
            self.assertEqual(len(backups), 1)
            self.assertEqual(json.loads(backups[0].read_text()), the_plan)
