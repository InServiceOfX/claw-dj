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
from unittest.mock import patch

import numpy as np

from brain import backbeat_check, downbeat_frames, drum_hits, drum_snares, snare_lattice
from brain.downbeat_frames import FPS


def frames(*, bpm, first, downbeat_at, beats_per_grid=1, seconds=240.0, quiet_until=0.0, late=0.0, late_until=1e9):
    """Activations for a song whose musical beat is ``beats_per_grid`` grid beats long.

    ``downbeat_at``: grid index of a bar's "1". ``quiet_until``: no beat before this second.
    ``late``: the song's beat comes this many seconds after the grid line, until ``late_until``.
    """
    n = int(seconds * FPS)
    beat, down = np.full(n, -8.0, dtype=np.float32), np.full(n, -8.0, dtype=np.float32)
    period = 60.0 / bpm
    index = downbeat_at % (4 * beats_per_grid) - 4 * beats_per_grid
    while True:
        t = first + index * period
        t += late if t < late_until else 0.0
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


class BeatLinesTest(TestCase):
    """How far a song's own beat sits from Mixxx's beat lines (2026-12-25)."""

    def lines(self, fr, bpm=90.0, start=64, beats=32):
        return snare_lattice.beat_lines(fr, bpm=bpm, first_beat_seconds=0.4, start_beat=start, beats=beats)

    def test_a_beat_on_its_lines_reads_zero_and_one_beside_them_reads_the_distance(self):
        for late in (0.0, 0.14, -0.12, 0.3, -0.3):
            found = self.lines(frames(bpm=90.0, first=0.4, downbeat_at=0, late=late))
            self.assertAlmostEqual(found["ms"], late * 1000.0, delta=12.0)       # the tracker works in steps of 20 ms
            self.assertAlmostEqual(found["beats"], late * 90.0 / 60.0, delta=0.02)
            self.assertGreater(found["steady"], 0.95)

    def test_only_the_stretch_that_is_asked_about_counts(self):
        # Survival Of The Fittest: the intro sits half a beat out, the rest of the song does not.
        fr = frames(bpm=90.0, first=0.4, downbeat_at=0, late=0.3, late_until=20.0)
        self.assertAlmostEqual(self.lines(fr, start=0, beats=28)["ms"], 300.0, delta=12.0)
        self.assertAlmostEqual(self.lines(fr, start=64)["ms"], 0.0, delta=12.0)

    def test_a_beat_that_is_heard_on_every_second_line_is_still_on_its_lines(self):
        fr = frames(bpm=170.0, first=0.4, downbeat_at=1, beats_per_grid=2)
        self.assertAlmostEqual(self.lines(fr, bpm=170.0, beats=64)["ms"], 0.0, delta=12.0)

    def test_no_steady_beat_no_answer(self):
        self.assertIsNone(self.lines(None))
        self.assertIsNone(self.lines(frames(bpm=90.0, first=0.4, downbeat_at=0, quiet_until=200.0)))
        # The tracker counts twice as fast as the grid: on the lines and between them, so neither is "the" beat.
        self.assertIsNone(self.lines(frames(bpm=180.0, first=0.4, downbeat_at=0)))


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

    def test_songs_added_since_the_last_build_are_measured_too(self):
        # 2026-12-24: 35 songs were added in the editor; --plan saw only the old Build.
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "selection.json").write_text(json.dumps({"track_ids": ["/m/new.mp3", "/m/kept.mp3"]}))
            self.assertEqual(downbeat_frames.plan_track_ids(str(root)), ["/m/new.mp3", "/m/kept.mp3"])
            (root / "mix_plan.json").write_text(json.dumps({"tracks": [{"track_id": "/m/kept.mp3"}, {"track_id": "/m/gone.mp3"}]}))
            wanted = ["/m/new.mp3", "/m/kept.mp3", "/m/gone.mp3"]
            self.assertEqual(downbeat_frames.plan_track_ids(str(root)), wanted)
            # A built file given by its path is that file, nothing else.
            self.assertEqual(downbeat_frames.plan_track_ids(str(root / "mix_plan.json")), ["/m/kept.mp3", "/m/gone.mp3"])

    def test_a_plan_given_by_name_uses_its_own_selection(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "sunday-set"
            root.mkdir()
            (root / "plan.json").write_text("{}")
            (root / "selection.json").write_text(json.dumps({"track_ids": ["/m/new.mp3"]}))
            with patch("brain.plan_paths.DEFAULT_PLANS_DIR", Path(folder)):
                self.assertEqual(downbeat_frames.plan_track_ids("sunday-set"), ["/m/new.mp3"])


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


def hits_of(stored, *, beside=0.0, asked=None):
    """A reader of drum hits that fall where the frames hear each song's beat, or ``beside`` seconds off for the incoming one."""
    def reader(track_id, *, per_beat=1, **at):
        if asked is not None:
            asked.append(track_id)
        heard = snare_lattice.beat_lines(stored.get(track_id), **at) or {"beats": 0.0}
        beat = (heard["beats"] + (beside * at["bpm"] / 60.0 if track_id == IN_ID else 0.0)) / per_beat
        distance = (np.arange(drum_hits.STEPS) / drum_hits.STEPS - beat + 0.5) % 1.0 - 0.5
        pattern = np.exp(-((distance / 0.03) ** 2))
        return (pattern - pattern.mean()) / pattern.std()
    return reader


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
        frames_loader=(store.get if with_frames else (lambda track: None)), drums_loader=lambda item: None,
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

    def settle(self, the_plan, *, planner=None, with_frames=True, in_downbeat=0, in_bpm=90.0, stored=None, drums=None, hits=None):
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
            frames_loader=store.get if with_frames else (lambda track: None), drums_loader=drums or (lambda item: None),
            hits_reader=hits or hits_of(store))

    def test_a_fresh_build_follows_the_second_read_even_against_the_drum_read(self):
        for planner in (None, (1, 1, 0.6), (1, 0, 0.6)):  # no call, agrees, disagrees
            with self.subTest(planner=planner):
                the_plan = plan(anchor=401)
                summary = self.settle(the_plan, planner=planner)
                self.assertEqual((summary["corrected"], summary["together"], summary["songs_not_measured"]), ([1], [], []))
                self.assertEqual(the_plan["events"][3]["moves"], ["sync", "snare_align", "crossfade"])
                self.assertEqual(the_plan["events"][2]["backbeat"]["second_read"], "corrected")
                self.assertIs(the_plan["backbeat_check"], summary)
                self.assertIn("snares together on 1 blends (1 of them after a small move)", backbeat_check.in_plain_words(summary))
                # Settling the result again changes nothing more and still says that it was moved.
                moves = list(the_plan["events"][3]["moves"])
                self.assertEqual(self.settle(the_plan, planner=planner)["corrected"], [1])
                self.assertEqual(the_plan["events"][3]["moves"], moves)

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

    # --- Mixxx's beat lines off the song's own beat (2026-12-25)

    def out_of_line(self, *, late, out_late=0.0, in_downbeat=0, late_until=1e9):
        return {OUT_ID: frames(bpm=90.0, first=0.4, downbeat_at=0, seconds=400.0, late=out_late),
                IN_ID: frames(bpm=90.0, first=0.2, downbeat_at=in_downbeat, seconds=400.0, late=late, late_until=late_until)}

    def test_a_song_beside_its_beat_lines_is_nudged_by_the_measured_distance(self):
        for late, out_late, nudge in ((0.14, 0.0, 140.0), (0.02, -0.12, 140.0), (0.26, 0.0, 260.0)):
            with self.subTest(late=late, out_late=out_late):
                the_plan = plan(anchor=400)
                summary = self.settle(the_plan, stored=self.out_of_line(late=late, out_late=out_late))
                event, ride = the_plan["events"][3], the_plan["events"][2]
                self.assertAlmostEqual(event["incoming_nudge_ms"], nudge, delta=12.0)
                self.assertEqual((summary["corrected"], summary["nudged"], event["moves"]), ([1], [1], ["sync", "crossfade"]))
                self.assertIn("Mixxx's beat lines are off here", ride["backbeat"]["checked"])
                self.assertIn("1 songs nudged by a part of a beat", backbeat_check.in_plain_words(summary))

    def test_a_few_hundredths_of_a_second_are_left_alone(self):
        # Ernest approved blends up to 43 ms apart.
        the_plan = plan(anchor=400)
        summary = self.settle(the_plan, stored=self.out_of_line(late=0.04))
        self.assertEqual((summary["together"], summary["nudged"]), ([1], []))
        self.assertNotIn("incoming_nudge_ms", the_plan["events"][3])

    def test_beats_come_together_first_and_then_the_snares(self):
        the_plan = plan(anchor=401)
        summary = self.settle(the_plan, stored=self.out_of_line(late=0.14))
        self.assertEqual((summary["corrected"], summary["nudged"], summary["apart"]), ([1], [1], []))
        self.assertEqual(the_plan["events"][3]["moves"], ["sync", "snare_align", "crossfade"])
        self.assertAlmostEqual(the_plan["events"][3]["incoming_nudge_ms"], 140.0, delta=12.0)
        self.assertIn("nudged", the_plan["events"][2]["backbeat"]["checked"])
        self.assertIn("one beat apart", the_plan["events"][2]["backbeat"]["checked"])
        # A second time there is nothing left to do.
        before = json.dumps(the_plan["events"])
        self.settle(the_plan, stored=self.out_of_line(late=0.14))
        self.assertEqual(json.dumps(the_plan["events"]), before)

    def test_a_beat_that_comes_early_is_nudged_back_unless_the_song_would_have_to_start_before_zero(self):
        # Coming in on beat 0 at 0.2 s there is no room for 0.25 s; the same beats also meet one beat later.
        for cue_beat, nudge in ((4, -250.0), (0, 1000.0 * 60.0 / 90.0 - 250.0)):
            with self.subTest(cue_beat=cue_beat):
                the_plan = plan(anchor=400, cue_beat=cue_beat)
                summary = self.settle(the_plan, stored=self.out_of_line(late=-0.25))
                self.assertAlmostEqual(the_plan["events"][3]["incoming_nudge_ms"], nudge, delta=12.0)
                self.assertEqual(summary["apart"], [])
                self.assertEqual(summary["corrected"], [1])

    def test_a_plain_ride_is_told_to_end_on_the_beat_that_was_measured(self):
        stored = self.out_of_line(late=0.0)
        the_plan = plan(anchor=400)
        self.settle(the_plan, stored=stored)
        self.assertIs(the_plan["events"][2]["land_on_planned_beat"], True)
        for extra in ({"trust_ride_beats": True}, {"skip_beats": 32}, {"source_clock_anchor": True}):
            the_plan = plan(anchor=400, body_extra=extra)
            self.settle(the_plan, stored=stored)
            self.assertNotIn("land_on_planned_beat", the_plan["events"][2])

    def test_a_nudge_counts_in_played_time(self):
        # An 80 BPM song in a 90 BPM blend plays an eighth faster, and so does the distance to its beat. Found on the
        # decks: It's A Shame -> Coolie High landed 39 ms out with the distance measured in the song's own time.
        stored = {OUT_ID: frames(bpm=90.0, first=0.4, downbeat_at=0, seconds=400.0),
                  IN_ID: frames(bpm=80.0, first=0.2, downbeat_at=0, seconds=400.0, late=0.18)}
        the_plan = plan(anchor=400, in_bpm=80.0)
        self.settle(the_plan, stored=stored, in_bpm=80.0)
        self.assertAlmostEqual(the_plan["events"][3]["incoming_nudge_ms"], 160.0, delta=6.0)
        self.assertEqual(self.settle(the_plan, stored=stored, in_bpm=80.0)["nudged"], [1])      # and it stays there
        self.assertAlmostEqual(the_plan["events"][3]["incoming_nudge_ms"], 160.0, delta=6.0)

    def test_a_song_without_a_steady_beat_is_taken_to_sit_on_its_lines(self):
        stored = self.out_of_line(late=0.0, out_late=-0.14)
        stored[IN_ID] = frames(bpm=90.0, first=0.2, downbeat_at=0, seconds=400.0, quiet_until=390.0)
        the_plan = plan(anchor=400)
        summary = self.settle(the_plan, stored=stored)
        self.assertAlmostEqual(the_plan["events"][3]["incoming_nudge_ms"], 140.0, delta=12.0)
        self.assertEqual((summary["nudged"], summary["unsure"]), ([1], [1]))      # the snares are still for an ear

    def test_what_an_ear_or_an_author_decided_is_reported_and_never_nudged(self):
        locked = plan(anchor=400, body_extra={"backbeat": {"status": "listener_locked"}})
        combo = self.combo_plan(anchor=400, hold=8, lead=24)
        for the_plan in (locked, combo):
            self.assertEqual(self.settle(the_plan, stored=self.out_of_line(late=0.2))["apart"], [1])
            self.assertNotIn("incoming_nudge_ms", the_plan["events"][3])
        stored = self.out_of_line(late=0.2)
        rows = backbeat_check.check(plan(anchor=400), beat_phase={
            OUT_ID: {"snare_parity": 1, "confidence": 0.9, "bpm": 90.0, "first_beat_seconds": 0.4},
            IN_ID: {"snare_parity": 1, "confidence": 0.9, "bpm": 90.0, "first_beat_seconds": 0.2},
        }, window_reader=lambda *a: None, frames_loader=stored.get, drums_loader=lambda item: None, hits_reader=hits_of(stored))
        self.assertEqual(rows[0]["verdict"], "out_of_line")
        self.assertFalse(backbeat_check.fixable(rows[0]))
        self.assertRegex(backbeat_check.report(rows), r"beats fall 2\d\d ms apart.*incoming_nudge_ms \+2\d\d brings them together")

    def test_an_approved_nudge_counts_as_played(self):
        # Cherry Pie -> Paradise: Ernest approved 140 ms; the measurement alone says 147.
        the_plan = plan(anchor=400)
        the_plan["events"][3]["incoming_nudge_ms"] = 140
        rows = backbeat_check.check(the_plan, beat_phase={
            OUT_ID: {"snare_parity": 1, "confidence": 0.0, "bpm": 90.0, "first_beat_seconds": 0.4},
            IN_ID: {"snare_parity": 1, "confidence": 0.0, "bpm": 90.0, "first_beat_seconds": 0.2},
        }, window_reader=lambda *a: None, frames_loader=self.out_of_line(late=0.147).get, drums_loader=lambda item: None,
            hits_reader=lambda *a, **k: self.fail("a blend that is in line needs no second measurement"))
        self.assertEqual((rows[0]["verdict"], rows[0]["lines"]["nudge_ms"]), ("likely_together", None))
        self.assertLess(abs(rows[0]["lines"]["missing_ms"]), 20.0)

    def test_a_nudge_needs_a_second_measurement_and_lands_between_the_two(self):
        stored = self.out_of_line(late=0.14)
        for beside, nudge in ((0.03, 155.0), (-0.03, 125.0)):
            the_plan = plan(anchor=400)
            self.settle(the_plan, stored=stored, hits=hits_of(stored, beside=beside))
            self.assertAlmostEqual(the_plan["events"][3]["incoming_nudge_ms"], nudge, delta=8.0)
        # The hits put the beats somewhere else, or there is no sound to measure: nothing moves and an ear decides.
        for hits, says in ((hits_of(stored, beside=-0.13), r"the hits of the two songs say \+\d+ ms"),
                           (lambda track, **at: None, "the hits of the two songs do not match well enough to tell")):
            the_plan = plan(anchor=400)
            before = json.dumps(the_plan["events"][3])
            summary = self.settle(the_plan, stored=stored, hits=hits)
            self.assertEqual((summary["unsure"], summary["nudged"], summary["corrected"]), ([1], [], []))
            self.assertEqual(json.dumps(the_plan["events"][3]), before)
            rows = self.rows(stored, hits=hits)
            self.assertNotEqual(rows[0]["verdict"], "out_of_line")
            self.assertRegex(backbeat_check.report(rows), r"the beat itself is in doubt.*\n.*Out -> In\n.*hears the beats \+1\d\d ms apart, but " + says)

    def rows(self, stored, *, anchor=400, hits=None, drums=None):
        grids = {track: {"snare_parity": 0, "confidence": 0.0, "bpm": 90.0, "first_beat_seconds": first}
                 for track, first in ((OUT_ID, 0.4), (IN_ID, 0.2))}
        return backbeat_check.check(plan(anchor=anchor), beat_phase=grids, window_reader=lambda *a: None, frames_loader=stored.get,
                                    drums_loader=drums or (lambda item: None), hits_reader=hits or hits_of(stored))

    def test_while_the_beat_is_in_doubt_by_a_quarter_beat_nobody_says_which_beat_the_snare_is_on(self):
        stored, elsewhere = self.out_of_line(late=0.25), lambda track, **at: None
        self.assertEqual(self.rows(stored, anchor=401, hits=elsewhere)[0]["verdict"], "unknown")
        # A tenth of a beat does not rename a beat: the snares are still one count apart, and that is still repaired.
        self.assertEqual(self.rows(self.out_of_line(late=0.07), anchor=401, hits=elsewhere)[0]["verdict"], "likely_apart")

    def crack_between(self, louder_by):
        """The drums of a blend whose incoming song cracks this much louder between Mixxx's lines than on them."""
        full = self.drums()

        def load(item):
            levels = full(item)
            if item["track_id"] == IN_ID and abs(item["first_beat_seconds"] - 0.2) > 0.1:
                levels = {**levels, "snap": [level + louder_by for level in levels["snap"]]}
            return levels
        return load

    def test_hits_cannot_confirm_half_a_beat_and_the_loudness_of_the_snare_can(self):
        stored = self.out_of_line(late=0.32)            # half a beat is 333 ms
        asked = []
        the_plan = plan(anchor=400)
        summary = self.settle(the_plan, stored=stored, drums=self.crack_between(8.0), hits=hits_of(stored, asked=asked))
        self.assertAlmostEqual(the_plan["events"][3]["incoming_nudge_ms"], 320.0, delta=12.0)
        self.assertEqual((summary["nudged"], summary["unsure"], asked), ([1], [], []))
        # The snare is as loud on Mixxx's own lines, or louder: the tracker heard the off-beat, and the song stays.
        for louder_by in (2.0, 0.0, -8.0):
            the_plan = plan(anchor=400)
            summary = self.settle(the_plan, stored=stored, drums=self.crack_between(louder_by))
            self.assertEqual((summary["nudged"], summary["unsure"]), ([], [1]))
        # Nobody has listened to the drums yet: both sets of lines are asked for.
        row = self.rows(stored)[0]
        self.assertEqual([item["first_beat_seconds"] for item in row["lines"]["to_measure"]], [0.2, 0.52])
        self.assertIn("the drums alone do not confirm it", backbeat_check.report([row]))
        self.assertEqual(self.settle(plan(anchor=400), stored=stored)["drums_not_measured"], [1])

    def test_of_two_nudges_that_fit_the_one_that_needs_no_whole_beat_move_is_taken(self):
        # Half a beat out, a song meets the beat 320 ms earlier or 347 ms later. Only one of them also puts snare on snare.
        # Found on Hardcore -> Welcome To The Terrordome and It's A Shame -> Coolie High.
        stored = self.out_of_line(late=0.32)
        for anchor, cue_beat, nudge, moves in (
            (400, 4, 320.0, ["sync", "crossfade"]),
            (401, 4, -347.0, ["sync", "crossfade"]),
            (401, 0, 320.0, ["sync", "snare_align", "crossfade"]),      # no room for 347 ms before this start
        ):
            with self.subTest(anchor=anchor, cue_beat=cue_beat):
                the_plan = plan(anchor=anchor, cue_beat=cue_beat)
                summary = self.settle(the_plan, stored=stored, drums=self.crack_between(8.0))
                event = the_plan["events"][3]
                self.assertAlmostEqual(event["incoming_nudge_ms"], nudge, delta=12.0)
                self.assertEqual((event["moves"], summary["nudged"], summary["apart"]), (moves, [1], []))
                # A second time there is nothing left to do.
                before = json.dumps(the_plan["events"])
                self.settle(the_plan, stored=stored, drums=self.crack_between(8.0))
                self.assertEqual(json.dumps(the_plan["events"]), before)

    # --- the drums alone, where the frames cannot call a blend

    def drums(self, *, out_snare=1, in_snare=1, out_sure=True, in_sure=True, wanted=None):
        """A loader of per-beat levels: a loud snare on one of two beats, a kick on the other."""
        def load(item):
            if wanted is not None:
                wanted.append(item)
            snare, clear = (out_snare, out_sure) if item["track_id"] == OUT_ID else (in_snare, in_sure)
            if clear is None:
                return None
            wobble = [((k * 7) % 5 - 2) * 0.4 for k in range(item["beats"])]
            on = [(item["start_beat"] + k) % 2 == snare for k in range(item["beats"])]
            gap = 14.0 if clear else 0.0
            level = lambda k, loud: round(-12.0 - (0.0 if loud else gap) + wobble[k], 2)
            return {"kick": [level(k, not hit) for k, hit in enumerate(on)], "body": [level(k, hit) for k, hit in enumerate(on)],
                    "snap": [level(k, hit) for k, hit in enumerate(on)]}
        return load

    def unheard(self):
        """Songs whose bar the frames cannot tell."""
        return {OUT_ID: frames(bpm=90.0, first=0.4, downbeat_at=0, seconds=400.0, quiet_until=390.0),
                IN_ID: frames(bpm=90.0, first=0.2, downbeat_at=0, seconds=400.0, quiet_until=390.0)}

    def test_the_drums_alone_settle_what_the_frames_cannot(self):
        the_plan = plan(anchor=401)
        summary = self.settle(the_plan, stored=self.unheard(), drums=self.drums())
        self.assertEqual((summary["corrected"], summary["unsure"], summary["drums_not_measured"]), ([1], [], []))
        self.assertIn("snare_align", the_plan["events"][3]["moves"])
        level = plan(anchor=400)
        self.assertEqual(self.settle(level, stored=self.unheard(), drums=self.drums())["together"], [1])

    def test_unclear_drums_or_a_sure_planner_against_them_leave_it_to_an_ear(self):
        for case, want in (
            (dict(drums=self.drums(in_sure=False)), "one side is not clear"),
            (dict(drums=self.drums(), planner=(0, 1, 0.7)), "the planner's sure read disagrees"),
        ):
            with self.subTest(want):
                the_plan = plan(anchor=401)
                summary = self.settle(the_plan, stored=self.unheard(), **case)
                self.assertEqual((summary["unsure"], summary["corrected"]), ([1], []))
                self.assertEqual(the_plan["events"][3]["moves"], ["sync", "crossfade"])

    def test_the_frames_come_first_and_the_drums_are_not_even_asked(self):
        asked = []
        self.settle(plan(anchor=400), drums=self.drums(wanted=asked))
        self.assertEqual(asked, [])

    def test_the_beat_model_decides_between_two_stretches_whose_drums_differ(self):
        # The World Is Yours: a faint read of the blend itself against a clear one just before it.
        def drums(item):
            here = item["start_beat"] == 368
            wobble = [((k * 7) % 5 - 2) * (4.0 if here else 0.4) for k in range(item["beats"])]
            snare, gap = (0, 4.5) if here else (1, 14.0)
            on = [(item["start_beat"] + k) % 2 == snare for k in range(item["beats"])]
            level = lambda k, loud: -12.0 - (0.0 if loud else gap) + wobble[k]
            return {"kick": [level(k, not hit) - 2 * wobble[k] for k, hit in enumerate(on)],
                    "body": [level(k, hit) for k, hit in enumerate(on)], "snap": [level(k, hit) for k, hit in enumerate(on)]}

        def use(frames_say):
            return backbeat_check._drums_of(OUT_ID, bpm=90.0, first=0.4, start=368, beats=64, beside=-1, loader=drums, frames=frames_say)

        near, beside = use(None)["near"], use(None)["beside"]
        self.assertFalse(drum_snares.sure(near))
        self.assertGreater(near["sureness"], drum_snares.WEAK)
        self.assertTrue(drum_snares.sure(beside))
        self.assertNotEqual(near["residue"], beside["residue"])
        heard = {"ok": True, "mult": 1, "residue": 1, "modulus": 2, "confidence": 0.95}
        self.assertEqual(use(heard)["use"], {**beside, "deeper": True})
        for says_nothing in (None, {"ok": False, "why": "no steady beat heard"}, {**heard, "residue": 0}, {**heard, "modulus": 4}):
            self.assertIsNone(use(says_nothing)["use"])

    def test_listening_to_the_drums_takes_the_blend_first_and_the_stretch_beside_it_when_that_is_unclear(self):
        heard, asked = {}, []
        full = self.drums(out_sure=True, in_sure=True)
        unclear = self.drums(out_sure=True, in_sure=False)

        def measure(items, progress):
            asked.append([(item["track_id"], item["start_beat"], item["beats"]) for item in items])
            for item in items:      # the incoming song's first 64 beats have no clear snare; the next 64 do
                heard[json.dumps(item, sort_keys=True)] = (unclear if item["start_beat"] == 0 else full)(item)
            return len(items)

        the_plan = plan(anchor=400)
        the_plan["tracks"] = []
        rows = backbeat_check.listen_to_drums(
            the_plan, measure=measure, progress=lambda text: None, window_reader=lambda *a: None,
            beat_phase={OUT_ID: {"snare_parity": 0, "confidence": 0.0, "bpm": 90.0, "first_beat_seconds": 0.4},
                        IN_ID: {"snare_parity": 0, "confidence": 0.0, "bpm": 90.0, "first_beat_seconds": 0.2}},
            frames_loader=self.unheard().get, drums_loader=lambda item: heard.get(json.dumps(item, sort_keys=True)))
        self.assertEqual(asked, [[(OUT_ID, 368, 64), (IN_ID, 0, 64)], [(IN_ID, 64, 64)]])
        self.assertEqual((rows[0]["verdict"], rows[0]["lattice"]["from"]), ("likely_together", "drums"))
        self.assertTrue(rows[0]["drums"]["incoming"]["use"]["deeper"])

    def test_the_settle_command_keeps_a_backup_and_says_what_it_did(self):
        import io
        from contextlib import redirect_stderr, redirect_stdout

        the_plan = plan(anchor=401)
        the_plan["tracks"] = []
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "mix_plan.json"
            path.write_text(json.dumps(the_plan, indent=2))
            said, note = io.StringIO(), io.StringIO()
            with patch("brain.build_mix_plan.load_beat_phase_lookup", return_value={
                OUT_ID: {"snare_parity": 0, "confidence": 0.0, "bpm": 90.0, "first_beat_seconds": 0.4},
                IN_ID: {"snare_parity": 0, "confidence": 0.0, "bpm": 90.0, "first_beat_seconds": 0.2},
            }), patch("brain.build_mix_plan.BlendWindowReader", return_value=lambda *a: None), \
                    patch.object(downbeat_frames, "load", {
                        OUT_ID: frames(bpm=90.0, first=0.4, downbeat_at=0, seconds=400.0),
                        IN_ID: frames(bpm=90.0, first=0.2, downbeat_at=0, seconds=400.0)}.get), \
                    redirect_stdout(said), redirect_stderr(note):
                backbeat_check.main(["--plan", str(path), "--settle"])
            self.assertIn("snares together on 1 blends (1 of them after a small move)", said.getvalue())
            self.assertIn("snare_align", json.loads(path.read_text())["events"][3]["moves"])
            backup = next(p for p in Path(folder).iterdir() if "before-backbeat-check" in p.name)
            self.assertEqual(json.loads(backup.read_text()), the_plan)
            self.assertIn(backup.name, note.getvalue())
            with self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
                backbeat_check.main(["--plan", str(path), "--settle", "--write"])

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
                                   frames_loader=store.get, drums_loader=lambda item: None)[0]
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
            from contextlib import redirect_stderr, redirect_stdout

            with patch.object(backbeat_check, "check", return_value=rows), redirect_stdout(io.StringIO()), \
                    redirect_stderr(io.StringIO()):
                backbeat_check.main(["--plan", str(path), "--write"])
            written = path.read_text()
            self.assertFalse(written.endswith("\n"))  # the file had no trailing newline: keep it so
            self.assertIn("snare_align", json.loads(written)["events"][3]["moves"])
            backups = [p for p in Path(folder).iterdir() if "before-backbeat-check" in p.name]
            self.assertEqual(len(backups), 1)
            self.assertEqual(json.loads(backups[0].read_text()), the_plan)
