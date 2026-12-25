"""Where the hits of two songs coincide, on click tracks whose hits are placed by hand. No music, no model."""
import tempfile
import wave
from pathlib import Path
from unittest import TestCase

import numpy as np

from brain import drum_hits


def click_track(path, *, bpm, first, hits, seconds=40.0):
    """A short noise burst at each place in ``hits`` (parts of a beat) of every beat, louder ones first."""
    sound = np.zeros(int(seconds * drum_hits.RATE))
    burst = np.random.default_rng(1).standard_normal(400) * np.exp(-np.arange(400) / 80.0)
    for beat in range(int((seconds - 1.0) * bpm / 60.0)):
        for place, loud in hits:
            at = int((first + (beat + place) * 60.0 / bpm) * drum_hits.RATE)
            if 0 <= at < len(sound) - 400:
                sound[at:at + 400] += loud * burst
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(drum_hits.RATE)
        out.writeframes((np.clip(sound * 0.2, -1, 1) * 32000).astype("<i2").tobytes())
    return str(path)


class DrumHitsTest(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def pattern(self, name, *, bpm=90.0, first=0.4, late=0.0, hits=((0.0, 1.0), (0.5, 0.4)), per_beat=1, grid=None):
        path = click_track(self.folder / f"{name}.wav", bpm=bpm, first=first + late, hits=hits)
        return drum_hits.over_a_beat(path, bpm=grid or bpm, first_beat_seconds=first, start_beat=4 * per_beat,
                                     beats=32 * per_beat, per_beat=per_beat)

    def test_the_distance_is_how_much_earlier_the_incoming_song_has_to_play(self):
        steady = self.pattern("steady")
        for late in (0.0, 0.145, -0.09, 0.25):
            with self.subTest(late=late):
                other = self.pattern(f"late{late}", late=late)
                self.assertAlmostEqual(drum_hits.distance_ms(steady, other, beat_ms=60000.0 / 90.0), late * 1000.0, delta=8.0)

    def test_songs_of_a_different_tempo_or_with_a_grid_that_counts_twice_are_compared_beat_for_beat(self):
        steady = self.pattern("steady")
        faster = self.pattern("faster", bpm=96.0, late=0.1)
        self.assertAlmostEqual(drum_hits.distance_ms(steady, faster, beat_ms=60000.0 / 96.0), 100.0, delta=8.0)
        twice = self.pattern("twice", late=0.12, grid=180.0, per_beat=2)
        self.assertAlmostEqual(drum_hits.distance_ms(steady, twice, beat_ms=60000.0 / 90.0), 120.0, delta=8.0)

    def test_no_sound_or_nothing_in_common_gives_no_distance(self):
        steady = self.pattern("steady")
        self.assertIsNone(drum_hits.over_a_beat(str(self.folder / "gone.wav"), bpm=90.0, first_beat_seconds=0.4, start_beat=0, beats=32))
        late = drum_hits.over_a_beat(str(self.folder / "steady.wav"), bpm=90.0, first_beat_seconds=0.4, start_beat=400, beats=32)
        self.assertIsNone(late)                                         # past the end of the song
        self.assertIsNone(drum_hits.distance_ms(steady, None, beat_ms=600.0))
        crowd = np.sin(np.arange(drum_hits.STEPS) * 2 * np.pi * 7 / drum_hits.STEPS) * np.sqrt(2)
        self.assertIsNone(drum_hits.distance_ms(steady, crowd, beat_ms=600.0))
