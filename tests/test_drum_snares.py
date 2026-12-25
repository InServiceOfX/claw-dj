"""The drums-only snare read: where the snares are, what is kept, and how the separation is started.

No audio and no model: levels are written down as the worker prints them, and
the worker itself is replaced by a small stand-in process.
"""
import io
import json
import os
import tempfile
from pathlib import Path
from unittest import TestCase

from brain import drum_snares


def levels(beats, start, snare, *, every=2, gap=14.0, base=-12.0, kick=None):
    """dB per beat: a snare on grid beats equal to ``snare`` modulo ``every``, a kick half a cycle later."""
    kick = (snare + every // 2) % every if kick is None else kick
    wobble = [((k * 7) % 5 - 2) * 0.4 for k in range(beats)]
    def row(slot):
        return [round(base - (0.0 if (start + k) % every == slot else gap) + wobble[k], 2) for k in range(beats)]
    return {"kick": row(kick), "body": row(snare), "snap": row(snare)}


class ReadTest(TestCase):
    def test_the_snare_is_the_loud_beat_without_the_kick(self):
        for snare in (0, 1):
            for start in (0, 368, 401):
                found = drum_snares.read(levels(64, start, snare), bpm=90.0, start_beat=start)
                self.assertEqual((found["ok"], found["mult"], found["residue"], found["modulus"]), (True, 1, snare, 2))
                self.assertTrue(drum_snares.sure(found))

    def test_a_grid_that_counts_twice_has_a_snare_on_every_fourth_beat(self):
        for snare in range(4):
            found = drum_snares.read(levels(128, 640, snare, every=4), bpm=169.8, start_beat=640)
            self.assertEqual((found["mult"], found["residue"], found["modulus"]), (2, snare, 4))
            self.assertTrue(drum_snares.sure(found))
        # The same pattern on an ordinary grid is not read that way.
        self.assertEqual(drum_snares.read(levels(128, 640, 1, every=4), bpm=90.0, start_beat=640)["mult"], 1)

    def test_a_flat_loop_a_drumless_intro_and_a_short_window_say_so(self):
        flat = drum_snares.read(levels(64, 0, 1, gap=0.0), bpm=90.0, start_beat=0)
        self.assertFalse(drum_snares.sure(flat))
        self.assertEqual(drum_snares.read(levels(64, 0, 1, base=-60.0), bpm=90.0, start_beat=0), {"ok": False, "why": "no drums here"})
        self.assertEqual(drum_snares.read(levels(12, 0, 1), bpm=90.0, start_beat=0), {"ok": False, "why": "window too short"})
        self.assertIsNone(drum_snares.read(None, bpm=90.0, start_beat=0))

    def test_beats_outside_the_recording_do_not_count(self):
        heard = levels(64, 0, 1)
        for name in heard:
            heard[name][40:] = [None] * 24
        self.assertTrue(drum_snares.sure(drum_snares.read(heard, bpm=90.0, start_beat=0)))
        for name in heard:
            heard[name][10:] = [None] * 54
        self.assertEqual(drum_snares.read(heard, bpm=90.0, start_beat=0)["why"], "window too short")


class CrackTest(TestCase):
    def test_it_is_the_louder_of_the_odd_and_the_even_beats(self):
        for snare in (0, 1):
            self.assertAlmostEqual(drum_snares.crack(levels(64, 0, snare)), -12.0, delta=0.5)
        self.assertAlmostEqual(drum_snares.crack(levels(64, 0, 1, base=-20.0)), -20.0, delta=0.5)

    def test_nothing_measured_no_answer(self):
        self.assertIsNone(drum_snares.crack(None))
        heard = levels(64, 0, 1)
        heard["snap"][3:] = [None] * 61
        self.assertIsNone(drum_snares.crack(heard))
        # One side missing is no comparison either.
        heard = levels(64, 0, 1)
        heard["snap"][0::2] = [None] * 32
        self.assertIsNone(drum_snares.crack(heard))


class OneSongTest(TestCase):
    sure = {"ok": True, "mult": 1, "residue": 1, "modulus": 2, "sureness": 9.0}

    def test_the_blend_itself_comes_first(self):
        self.assertEqual(drum_snares.one_song(self.sure, {**self.sure, "residue": 0}), self.sure)

    def test_a_drumless_or_faint_intro_lets_the_next_stretch_speak(self):
        for near in ({"ok": False, "why": "no drums here"}, {**self.sure, "sureness": 0.6}, {**self.sure, "residue": 0, "sureness": 1.0},
                     {**self.sure, "sureness": 3.0}):
            with self.subTest(near):
                self.assertEqual(drum_snares.one_song(near, self.sure), {**self.sure, "deeper": True})

    def test_two_stretches_that_disagree_or_say_nothing_settle_nothing(self):
        self.assertIsNone(drum_snares.one_song({**self.sure, "residue": 0, "sureness": 2.5}, self.sure))
        self.assertIsNone(drum_snares.one_song({**self.sure, "sureness": 3.0}, {**self.sure, "sureness": 3.9}))
        self.assertIsNone(drum_snares.one_song(None, None))


class StoreCase(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = Path(folder.name) / "drum_beats.sqlite3"
        self.song = Path(folder.name) / "song.mp3"
        self.song.write_bytes(b"one")

    def window(self, start=0, beats=64, first=0.4):
        return drum_snares.window(str(self.song), bpm=90.0, first_beat_seconds=first, start_beat=start, beats=beats)


class StoreTest(StoreCase):
    def test_levels_are_kept_by_beat_so_a_blend_moved_by_a_beat_is_still_known(self):
        self.assertIsNone(drum_snares.load(self.window(), self.store))
        drum_snares.save(self.window(start=100), levels(64, 100, 1), self.store)
        self.assertEqual(drum_snares.load(self.window(start=100), self.store), levels(64, 100, 1))
        moved = drum_snares.load(self.window(start=99), self.store)
        self.assertEqual((moved["kick"][0], moved["kick"][1]), (None, levels(64, 100, 1)["kick"][0]))
        self.assertTrue(drum_snares.sure(drum_snares.read(moved, bpm=90.0, start_beat=99)))
        self.assertIsNone(drum_snares.load(self.window(start=140), self.store))      # most of it was never measured

    def test_another_grid_or_another_recording_starts_again(self):
        drum_snares.save(self.window(), levels(64, 0, 1), self.store)
        self.assertIsNone(drum_snares.load(self.window(first=0.68), self.store))
        self.song.write_bytes(b"a different recording")
        os.utime(self.song, ns=(1, 1))
        self.assertIsNone(drum_snares.load(self.window(), self.store))
        self.song.unlink()
        self.assertIsNone(drum_snares.load(self.window(), self.store))


class FakeWorker:
    """Stands in for the separator process: reads its windows, prints one JSON line for each."""

    started: list = []

    def __init__(self, command, *, broken=(), **_):
        self.command, self.broken, self.written = command, broken, []
        self.stdin = self
        self.stopped = False
        FakeWorker.started.append(self)

    def write(self, text):
        self.jobs = json.loads(text)

    def close(self):
        self.stdout = io.StringIO("".join(json.dumps(
            {"key": job["key"], "error": "less than four seconds of sound here"} if job["start_beat"] in self.broken
            else {"key": job["key"], "drums_db": -20.0, "residual_db": -31.0, **levels(job["beats"], job["start_beat"], 1)}
        ) + "\n" for job in self.jobs))

    def poll(self):
        return 0

    def terminate(self):
        self.stopped = True

    def wait(self):
        return 0


class MeasureTest(StoreCase):
    def test_only_what_is_missing_is_separated_and_only_levels_are_kept(self):
        FakeWorker.started = []
        wanted = [self.window(start=start) for start in (0, 100, 200)]
        drum_snares.save(wanted[1], levels(64, 100, 0), self.store)
        said = []
        made = drum_snares.measure(wanted, self.store, progress=said.append, popen=FakeWorker)
        self.assertEqual(made, 2)
        self.assertEqual(sorted(job["start_beat"] for child in FakeWorker.started for job in child.jobs), [0, 200])
        self.assertEqual(FakeWorker.started[0].command[:4], ["uv", "run", "--quiet", "--script"])
        self.assertEqual(drum_snares.load(wanted[2], self.store), levels(64, 200, 1))
        self.assertEqual(drum_snares.load(wanted[1], self.store), levels(64, 100, 0))      # untouched
        self.assertEqual(drum_snares.measure(wanted, self.store, popen=FakeWorker), 0)      # nothing left to do
        self.assertEqual({p.suffix for p in self.store.parent.iterdir()}, {".sqlite3", ".mp3"})

    def test_a_window_that_cannot_be_read_is_reported_and_the_rest_goes_on(self):
        said = []
        made = drum_snares.measure([self.window(start=start) for start in (0, 100, 200)], self.store, progress=said.append,
                                   popen=lambda command, **kw: FakeWorker(command, broken=(100,), **kw))
        self.assertEqual(made, 2)
        self.assertTrue(any("less than four seconds" in line for line in said))
        self.assertIsNone(drum_snares.load(self.window(start=100), self.store))

    def test_a_worker_that_does_not_run_is_said_out_loud(self):
        class Silent(FakeWorker):
            def close(self):
                self.stdout = io.StringIO("")

        said = []
        self.assertEqual(drum_snares.measure([self.window()], self.store, progress=said.append, popen=Silent), 0)
        self.assertIn("1 windows were not measured (is uv installed?)", said[-1])

    def test_a_song_that_is_not_there_is_left_out(self):
        self.song.unlink()
        self.assertEqual(drum_snares.measure([self.window()], self.store, popen=FakeWorker), 0)
