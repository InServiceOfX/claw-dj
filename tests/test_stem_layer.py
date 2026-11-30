"""Vocal-over-instrumental layers: the stem crate, the layer plan, and the live run.

Ernest, 2026-10-31: list every vocals-only and instrumental-only track, preview
them, and have Mixxx play one vocal over one instrumental live at similar
levels, with exact backbeat alignment and no off-by-one count. Nothing here
starts Mixxx; the live run is exercised against a simulated deck pair.
"""
from __future__ import annotations

import math
import tempfile
import time
import unittest
from contextlib import closing
from pathlib import Path
from unittest import mock

import numpy as np

from brain import library_index, plan_notes, stem_crate, stem_layer_plan as slp
from hands import stem_layer


def _index_with(rows: list[dict]) -> Path:
    path = Path(tempfile.mkdtemp()) / "library.sqlite3"
    now = time.time()
    with closing(library_index.connect(path)) as db, db:
        for row in rows:
            db.execute(
                "INSERT INTO tracks (track_id, root, size_bytes, mtime_ns, title, artist, album, genre, "
                "duration_seconds, bpm, key, dj_notes, first_seen_at, last_seen_at, available) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,1)",
                (row["track_id"], "/x", 1, 1, row["title"], row.get("artist", "A"), row.get("album"), None,
                 row.get("duration_seconds"), row.get("bpm"), row.get("key"), row.get("dj_notes", ""), now, now),
            )
    return path


NO_MIXXX = Path("/nonexistent/mixxxdb.sqlite")


def setUpModule() -> None:
    """Tests never read or write the real stems folder."""
    import os

    global _stems_env
    _stems_env = mock.patch.dict(os.environ, {"CLAWDJ_STEMS_DIR": tempfile.mkdtemp()})
    _stems_env.start()


def tearDownModule() -> None:
    _stems_env.stop()





class StemCrateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.index = _index_with([
            {"track_id": "/m/ugk/04 Int'l Players Anthem (Explicit Acappella).mp3",
             "title": "Int'l Players Anthem (I Choose You) (Explicit Acappella)", "artist": "UGK with Outkast",
             "duration_seconds": 236.2, "bpm": 79.0, "key": "Bbm"},
            {"track_id": "/m/wham/03 Careless Whisper (Instrumental).mp3",
             "title": "Careless Whisper (Instrumental)", "artist": "Wham!", "duration_seconds": 303.0,
             "bpm": 77.0, "key": "Dm"},
            {"track_id": "/m/ugk/02 Int'l Players Anthem (Instrumental).mp3",
             "title": "Int'l Players Anthem (I Choose You) (Instrumental)", "artist": "UGK with Outkast",
             "bpm": 79.0, "key": "Bbm"},
            {"track_id": "/m/wham/08 Careless Whisper.mp3", "title": "Careless Whisper", "artist": "Wham!"},
            {"track_id": "/m/kelis/02. Accapella (Edit).mp3", "title": "Accapella (Edit)", "artist": "Kelis"},
        ])

    def test_lists_vocals_and_instrumentals_separately_with_bpm_key_length(self) -> None:
        result = stem_crate.list_stems(index_path=self.index, mixxx_db=NO_MIXXX)
        self.assertEqual(result["counts"], {"vocals_only": 1, "instrumental_only": 2})
        vocal = result["vocals_only"][0]
        self.assertEqual((vocal["bpm"], vocal["key"], vocal["duration_seconds"]), (79.0, "Bbm", 236.2))
        self.assertEqual(vocal["bpm_source"], "tags")
        titles = [row["title"] for row in result["instrumental_only"]]
        self.assertIn("Careless Whisper (Instrumental)", titles)
        self.assertNotIn("Accapella (Edit)", [row["title"] for row in result["vocals_only"]])

    def test_search_ignores_apostrophes_and_kind_filter(self) -> None:
        result = stem_crate.list_stems("instrumentals", search="intl players", index_path=self.index, mixxx_db=NO_MIXXX)
        self.assertEqual(result["counts"]["vocals_only"], 0)
        self.assertEqual(len(result["instrumental_only"]), 1)

    def test_hand_override_round_trip_keeps_other_note_text(self) -> None:
        track = "/m/wham/08 Careless Whisper.mp3"
        with closing(library_index.connect(self.index)) as db, db:
            db.execute("UPDATE tracks SET dj_notes = 'cue_seconds=4' WHERE track_id = ?", (track,))
        marked = stem_crate.set_track_kind(track, "instrumental_only", self.index)
        self.assertEqual(marked["kind"], "instrumental_only")
        self.assertEqual(marked["source"], "override")
        self.assertEqual(marked["dj_notes"], "cue_seconds=4; track_kind=instrumental_only")
        listed = stem_crate.list_stems(index_path=self.index, mixxx_db=NO_MIXXX)
        self.assertIn(track, [row["track_id"] for row in listed["instrumental_only"]])
        cleared = stem_crate.set_track_kind(track, "auto", self.index)
        self.assertEqual((cleared["kind"], cleared["dj_notes"]), ("full_mix", "cue_seconds=4"))

    def test_beds_rank_tempo_then_key_and_prefer_a_different_song(self) -> None:
        rows = stem_crate.scan(self.index, with_mixxx=False)
        vocal = next(row for row in rows if row["kind"] == "vocals_only")
        ranked = stem_crate.suggest_beds(vocal, rows)
        self.assertEqual(len(ranked), 2)
        same = next(row for row in ranked if row["same_song"])
        self.assertIn("same song", same["reason"])

    def test_plan_note_overlay_keeps_the_hand_set_track_type(self) -> None:
        carried = plan_notes.carry_library_skips("track_kind=instrumental_only", "ride_beats=64")
        self.assertIn("track_kind=instrumental_only", carried)
        own = plan_notes.carry_library_skips("track_kind=instrumental_only", "track_kind=full_mix")
        self.assertEqual(own, "track_kind=full_mix")


class AlignmentTests(unittest.TestCase):
    def test_full_mix_offset_is_found_and_both_halves_agree(self) -> None:
        sr = slp.ANALYSIS_SR
        rng = np.random.default_rng(7)
        seconds = 60
        vocal = np.zeros(sr * seconds, dtype=np.float32)
        t = 0.3
        while t < seconds - 1:  # irregular syllables, band-limited noise bursts
            n = int(sr * rng.uniform(0.08, 0.3))
            start = int(t * sr)
            burst = rng.normal(0, 0.3, n).astype(np.float32) * np.hanning(n).astype(np.float32)
            vocal[start:start + n] += np.convolve(burst, np.ones(4) / 4, mode="same").astype(np.float32)
            t += rng.uniform(0.15, 0.6)
        offset = 1.237
        full = np.zeros(int(sr * (seconds + 3)), dtype=np.float32)
        full[int(offset * sr):int(offset * sr) + len(vocal)] += vocal
        beat = int(sr * 60 / 90)
        for k in range(0, len(full) - 400, beat):  # drums under the voice
            full[k:k + 400] += rng.normal(0, 0.5, 400).astype(np.float32)
        aligned = slp.align_to_sibling(vocal, full, sr=sr)
        self.assertTrue(aligned["usable"], aligned)
        self.assertAlmostEqual(aligned["offset_seconds"], offset, delta=0.012)

    def test_vocal_span_finds_the_chosen_section(self) -> None:
        db = [-80.0] * 100 + [-10.0] * 40 + [-80.0] * 60 + [-12.0] * 80 + [-80.0] * 20
        self.assertEqual(slp.vocal_span(db), {"first_seconds": 5.0, "last_seconds": 14.0})
        verse = slp.vocal_span(db, start_seconds=8.0)
        self.assertEqual(verse["first_seconds"], 10.0)

    def test_count_shift_must_be_a_whole_snare_cycle(self) -> None:
        period = 60 / 90
        vocal_map = slp.BeatMap(np.arange(0.2, 60, period), snare_parity=1)
        with self.assertRaises(slp.LayerPlanError):
            slp.choose_vocal_anchor(vocal_map, 10.0, count_shift_beats=1)
        anchor = slp.choose_vocal_anchor(vocal_map, 10.0)
        self.assertNotEqual(anchor % 2, vocal_map.snare_parity)        # a kick beat, not a snare
        self.assertLessEqual(abs(vocal_map.time_at(anchor) - 10.0), 1.5 * period)
        self.assertEqual(slp.choose_vocal_anchor(vocal_map, 10.0, count_shift_beats=2), anchor + 2)

    def test_bed_entry_is_whole_bars_after_the_first_kick(self) -> None:
        bed_map = slp.BeatMap(np.arange(0.5, 120, 60 / 90), snare_parity=0)
        entry = slp.choose_bed_entry(bed_map, 0.0, lead_bars=8)
        self.assertEqual(entry % 2, 1)
        self.assertEqual(entry - bed_map.kick_index_at_or_after(0.0), 32)

    def test_tempo_folds_double_time_grids(self) -> None:
        self.assertAlmostEqual(slp.fold_tempo(158.0, 80.0), 79.0)

    def test_beat_map_follows_a_drifting_drummer(self) -> None:
        frame = slp.HOP / slp.ANALYSIS_SR
        seconds, bpm = 200.0, 76.3
        k = np.arange(int(seconds * bpm / 60))
        drift = 0.2 * np.sin(2 * np.pi * k * (60 / bpm) / 150.0)       # +/-200 ms like Careless Whisper
        true_beats = k * 60 / bpm + 0.4 + drift
        envelope = np.zeros(int(seconds / frame) + 10)
        for i, t in enumerate(true_beats):
            envelope[int(round(t / frame))] += 1.0 if i % 2 else 0.7
        beat_map, info = slp.build_beat_map(envelope, frame_seconds=frame, bpm=76.0, duration=seconds)
        self.assertGreater(info["drift_ms"], 150)
        inner = [t for t in true_beats if 20 < t < seconds - 20]
        worst = max(abs(beat_map.time_at(round(beat_map.index_at(t))) - t) for t in inner)
        self.assertLess(worst, 0.03)

    def test_snare_parity_reads_snare_against_kick(self) -> None:
        sr = slp.ANALYSIS_SR
        rng = np.random.default_rng(3)
        beats = np.arange(0.5, 30, 0.75)
        y = np.zeros(int(sr * 31), dtype=np.float32)
        tt = np.arange(int(0.08 * sr)) / sr
        for i, t in enumerate(beats):
            n = int(t * sr)
            if i % 2:   # snare: noise burst
                y[n:n + len(tt)] += (rng.normal(0, 0.6, len(tt)) * np.exp(-tt * 40)).astype(np.float32)
            else:       # kick: low thump
                y[n:n + len(tt)] += (np.sin(2 * np.pi * 60 * tt) * np.exp(-tt * 30)).astype(np.float32)
        parity, confidence = slp.snare_parity(y, beats, sr=sr)
        self.assertEqual(parity, 1)
        self.assertGreater(confidence, 0.2)


VOCAL_ID = "/m/ugk/04 Int'l Players Anthem (Explicit Acappella).mp3"
BED_ID = "/m/wham/03 Careless Whisper (Instrumental).mp3"


def _bed_beats(drift: float = 0.0, tempo: float = 77.0) -> list[float]:
    k = np.arange(int(380 * tempo / 77.0))
    period = 60 / tempo
    return list(k * period + 0.3 + drift * np.sin(2 * np.pi * k * period / 150.0))


def _plan(index: Path, *, drift: float = 0.0, bed_tempo: float = 77.0, **kwargs) -> dict:
    vp = 60 / 79.0
    rms = [-80.0] * 400 + [-12.0] * 3000 + [-80.0] * 200   # vocal from 20 s to 170 s

    def measure(kind, path, **kw):
        if kind == "vocal":
            return {"first_seconds": 20.0, "last_seconds": 170.0, "rms_db_50ms": rms, "loudness_db": -20.0,
                    "duration_seconds": 180.0, "real_bpm": 79.0, "drift_ms": 10.0,
                    "beats": list(np.arange(0.1, 180.0, vp)), "snare_parity": 1,
                    "backbeat": "measured_via_full_mix",
                    "sibling": {"track_id": "/m/ugk/full.mp3", "title": "full", "offset_seconds": 0.004,
                                "confidence": 2.5, "half_disagreement_ms": 9.6, "usable": True}}
        return {"beats": _bed_beats(drift, bed_tempo), "snare_parity": 0, "bpm": bed_tempo, "drift_ms": drift * 2000,
                "snare_confidence": 0.6, "loudness_db": -18.0, "duration_seconds": 300.0}

    return slp.plan_layer(VOCAL_ID, BED_ID, index_path=index, mixxx_db=NO_MIXXX, measure=measure, **kwargs)


class LayerPlanTests(unittest.TestCase):
    def setUp(self) -> None:
        StemCrateTests.setUp(self)  # the same library rows

    def test_plan_keeps_the_vocal_speed_and_lands_kick_on_kick(self) -> None:
        plan = _plan(self.index)
        self.assertEqual(plan["alignment"]["backbeat"], "measured")
        self.assertEqual(plan["alignment"]["count1"], "guessed")
        self.assertEqual(plan["alignment"]["alternatives"], [-2, 2])
        self.assertAlmostEqual(plan["tempo"]["bed_rate"], 79.0 / 77.0, places=4)
        self.assertEqual(plan["levels"]["method"], "measured_gated_loudness")
        self.assertLess(plan["levels"]["bed_pregain"], 1.0)
        v, b = plan["vocal"], plan["bed"]
        self.assertNotEqual(v["anchor_index"] % 2, v["beat_map"]["snare_parity"])
        self.assertNotEqual(b["entry_index"] % 2, b["beat_map"]["snare_parity"])
        self.assertLessEqual(v["cue_seconds"], v["first_word_seconds"])
        self.assertGreater(plan["layer_seconds"], 140)

    def test_chosen_verse_start_is_respected(self) -> None:
        plan = _plan(self.index, vocal_from_seconds=60.0)
        self.assertGreaterEqual(plan["vocal"]["cue_seconds"], 60.0)
        self.assertGreaterEqual(plan["vocal"]["first_word_seconds"], 60.0)

    def test_a_one_beat_shift_is_refused_and_a_drifting_bed_is_announced(self) -> None:
        with self.assertRaises(slp.LayerPlanError):
            _plan(self.index, count_shift_beats=1)
        plan = _plan(self.index, drift=0.2)
        self.assertTrue(any("rides the pitch" in w for w in plan["warnings"]))

    def test_a_bed_must_have_a_beat_and_full_mix_beds_dip_their_mids(self) -> None:
        with self.assertRaises(slp.LayerPlanError):
            slp.plan_layer(VOCAL_ID, VOCAL_ID, index_path=self.index, mixxx_db=NO_MIXXX, measure=lambda *a, **k: {})
        levels = slp._levels({"loudness_db": -20}, {"loudness_db": -18}, "full_mix", None, None)
        self.assertLess(levels["bed_eq"]["mid"], 0.5)


    def test_vocal_level_is_calculated_unless_one_is_set(self) -> None:
        plan = _plan(self.index)
        self.assertEqual(plan["vocal_level_source"], "calculated")
        self.assertAlmostEqual(plan["resolved_vocal_level_db"], 1.94, delta=0.05)   # bed about 2 dB under the voice
        self.assertEqual(plan["ending"], "fade_after_vocal")
        under = _plan(self.index, vocal_level_db=-4.0)       # Ernest's level for the full-length remix
        self.assertEqual(under["vocal_level_source"], "explicit")
        self.assertAlmostEqual(under["resolved_vocal_level_db"], -4.0, delta=0.05)
        self.assertLess(under["levels"]["vocal_pregain"], under["levels"]["bed_pregain"])
        self.assertLessEqual(max(under["levels"]["vocal_pregain"], under["levels"]["bed_pregain"]), 1.0)
        over = _plan(self.index, vocal_level_db=6.0)          # never a boost: the instrumental comes down
        self.assertEqual(over["levels"]["vocal_pregain"], 1.0)
        self.assertAlmostEqual(over["resolved_vocal_level_db"], 6.0, delta=0.05)
        self.assertAlmostEqual(_plan(self.index, vocal_level_db=0.0)["resolved_vocal_level_db"], 0.0, delta=0.05)
        text = "\n".join(slp.describe(under))
        self.assertIn("-4.0 dB against the instrumental (the level you set)", text)
        self.assertIn("calculated", "\n".join(slp.describe(plan)))
        for bad in (float("nan"), float("inf"), True, 40.0):
            with self.assertRaises(slp.LayerPlanError):
                _plan(self.index, vocal_level_db=bad)

    def test_ending_is_a_fade_unless_play_out_is_chosen(self) -> None:
        plan = _plan(self.index, ending="play_out")
        self.assertEqual(plan["ending"], "play_out")
        self.assertEqual((plan["first_word"], plan["last_word"]), (20.0, 170.0))
        self.assertEqual(plan["bed"]["duration_seconds"], 300.0)       # what the performer needs to stop at the end
        self.assertIn("plays on to the end of its recording", "\n".join(slp.describe(plan)))
        self.assertIn("16-beat fade", "\n".join(slp.describe(_plan(self.index))))
        for bad in ("stop", "", None):
            with self.assertRaises(slp.LayerPlanError):
                _plan(self.index, ending=bad)
        timing = stem_layer.schedule(plan)
        self.assertEqual(timing["ending"], "play_out")
        self.assertAlmostEqual(timing["total_seconds"], (300.0 - 0.3) / timing["bed_rate"], delta=0.5)
        self.assertAlmostEqual(timing["vocal_measurement_seconds"], 150.0, delta=0.01)
        older = {k: v for k, v in plan.items() if k not in ("ending", "resolved_vocal_level_db", "vocal_level_source")}
        self.assertEqual(stem_layer.schedule(older)["ending"], "fade_after_vocal")    # plans saved before this

    def test_tempo_mode_chooses_whose_tempo_the_layer_runs_at(self) -> None:
        plan = _plan(self.index)
        self.assertEqual((plan["tempo_mode"], plan["tempo"]["vocal_rate"]), ("match_vocal", 1.0))
        bed = _plan(self.index, tempo_mode="match_instrumental")
        self.assertAlmostEqual(bed["tempo"]["vocal_rate"], 77.0 / 79.0, places=3)
        self.assertAlmostEqual(bed["tempo"]["bed_rate"], 1.0, places=3)
        self.assertAlmostEqual(bed["tempo"]["layer_bpm"], 77.0, delta=0.1)
        middle = _plan(self.index, tempo_mode="compromise")
        self.assertAlmostEqual(middle["tempo"]["layer_bpm"], (79.0 + 77.0) / 2, delta=0.005)   # the plain average
        self.assertGreater(middle["tempo"]["bed_rate"], 1.0)
        self.assertLess(middle["tempo"]["vocal_rate"], 1.0)
        for bad in ("fastest", "vocal", "", None):
            with self.assertRaises(slp.LayerPlanError):
                _plan(self.index, tempo_mode=bad)
        # What the page shows before playback: both tempos and how far each track is moved, signed.
        self.assertEqual((middle["tempo_mode"], middle["vocal_source_bpm"], middle["bed_source_bpm"]), ("compromise", 79.0, 77.0))
        self.assertEqual(middle["vocal_playback_bpm"], middle["bed_playback_bpm"])
        self.assertAlmostEqual(middle["vocal_tempo_movement_percent"], -1.27, delta=0.01)
        self.assertAlmostEqual(middle["bed_tempo_movement_percent"], 1.30, delta=0.01)
        self.assertEqual(plan["vocal_tempo_movement_percent"], 0.0)
        timing = stem_layer.schedule(middle)
        self.assertEqual((timing["tempo_mode"], timing["vocal_tempo_movement_percent"]), ("compromise", middle["vocal_tempo_movement_percent"]))

    def test_tempos_far_apart_are_warned_about_and_no_longer_refused(self) -> None:
        # Back To Life at 100.9 over Outta Control at 93.0 was refused at +8.6% (2026-11-29).
        far = _plan(self.index, bed_tempo=70.0)
        self.assertTrue(any("the instrumental is moved +12.9%" in w and "stretched" in w for w in far["warnings"]))
        self.assertFalse(any("the vocal is moved" in w for w in far["warnings"]))
        slowed = _plan(self.index, bed_tempo=70.0, tempo_mode="match_instrumental")
        self.assertTrue(any("the vocal is moved -11.4%" in w for w in slowed["warnings"]))
        middle = _plan(self.index, bed_tempo=70.0, tempo_mode="compromise")
        self.assertFalse(any("is moved" in w for w in middle["warnings"]))   # about 6% each
        self.assertIn("a compromise between the two tempos", "\n".join(slp.describe(middle)))
        extreme = _plan(self.index, bed_tempo=50.0)                          # +58%: still a plan, with the warning
        self.assertTrue(any("the instrumental is moved +58.0%" in w for w in extreme["warnings"]))
        self.assertGreater(stem_layer._range_for(extreme["tempo"]["bed_rate"], stem_layer.MAX_CORRECTION), 0.6)


class FakeDeck:
    def __init__(self, duration: float, file_bpm: float) -> None:
        self.duration, self.file_bpm = duration, file_bpm
        self.position = 0.0
        self.last = 0.0
        self.playing = False
        self.values: dict[str, float] = {"rateRange": 0.08, "rate": 0.0}

    @property
    def speed(self) -> float:
        # this fake's slider is inverted, as on some Mixxx skins
        return 1.0 - self.values["rate"] * self.values["rateRange"]


class FakeMixxx:
    """Two decks on a virtual clock; play can start `latency` seconds late."""

    def __init__(self, clock, *, vocal_latency: float = 0.0) -> None:
        self.clock = clock
        self.decks = {"[Channel1]": FakeDeck(300.0, 154.0), "[Channel2]": FakeDeck(180.0, 79.3)}
        self.latency = {"[Channel1]": 0.0, "[Channel2]": vocal_latency}
        self.started: dict[str, float] = {}
        self.master: dict[tuple, float] = {}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def _advance(self) -> None:
        now = self.clock.now
        for group, deck in self.decks.items():
            if deck.playing:
                begin = max(self.started[group], deck.last)
                if now > begin:
                    deck.position += (now - begin) * deck.speed
                deck.last = max(now, begin)

    def get(self, group, key):
        self._advance()
        deck = self.decks.get(group)
        if deck is None:
            return self.master.get((group, key), 0.0)
        if key == "playposition":
            return deck.position / deck.duration
        if key == "duration":
            return deck.duration
        if key == "beat_distance":
            return (deck.position / (60 / deck.file_bpm)) % 1
        if key == "file_bpm":
            return deck.file_bpm
        if key == "bpm":
            return deck.file_bpm * deck.speed
        if key == "play":
            return 1.0 if deck.playing else 0.0
        if key == "volume":
            return deck.values.get("volume", 1.0)
        return deck.values.get(key, 0.0)

    def set(self, group, key, value):
        self._advance()
        deck = self.decks.get(group)
        if deck is None:
            self.master[(group, key)] = value
            return
        if key == "play":
            if value and not deck.playing:
                deck.playing = True
                self.started[group] = self.clock.now + self.latency[group]
                deck.last = self.started[group]
            elif not value:
                deck.playing = False
        elif key == "playposition":
            deck.position = value * deck.duration
        else:
            deck.values[key] = value


class StoppingMixxx(FakeMixxx):
    """Like Mixxx: a deck that reaches the end of its track stops there."""

    def __init__(self, clock, **kwargs) -> None:
        super().__init__(clock, **kwargs)
        self.writes: list[tuple[float, str, str, float]] = []
        self.bed_speeds: list[tuple[float, float]] = []

    def _advance(self) -> None:
        super()._advance()
        for deck in self.decks.values():
            if deck.playing and deck.position >= deck.duration:
                deck.position, deck.playing = deck.duration, False

    def set(self, group, key, value):
        super().set(group, key, value)
        at = self.clock.now - 1000.0
        self.writes.append((at, group, key, value))
        if (group, key) == ("[Channel1]", "rate"):
            self.bed_speeds.append((at, self.decks[group].speed))


class VirtualClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += max(0.001, seconds)


class LiveLayerTests(unittest.TestCase):
    def setUp(self) -> None:
        StemCrateTests.setUp(self)

    def _run(self, plan: dict, fake: FakeMixxx, clock: VirtualClock) -> dict:
        def load(mixxx, deck, path, cue_fraction=0.1, cue_seconds=None, expected_bpm=None, **_):
            mixxx.decks[f"[Channel{deck}]"].position = float(cue_seconds or 0.0)

        with mock.patch("hands.run_mix_plan.load_deck", load), \
                mock.patch("hands.run_mix_plan.reset_instrument", lambda m: None), \
                mock.patch("hands.run_mix_plan.time.monotonic", clock), \
                mock.patch("hands.audition_transition.running_mix_processes", lambda **k: []), \
                mock.patch("hands.audition_transition.playing_decks", lambda m: []):
            return stem_layer.run_layer(plan, port=1, control_factory=lambda **k: fake,
                                        clock=clock, sleep=clock.sleep)

    def test_snares_hold_on_a_steady_instrumental(self) -> None:
        clock = VirtualClock()
        fake = FakeMixxx(clock)
        report = self._run(_plan(self.index), fake, clock)
        self.assertLess(report["held_within_ms"], 30.0)
        self.assertEqual(fake.master[("[Master]", "crossfader")], 0.0)
        self.assertEqual(fake.decks["[Channel2]"].values["rate"], 0.0)   # the voice is not stretched
        self.assertFalse(fake.decks["[Channel1]"].playing)                 # stopped after the fade

    def test_snares_hold_while_the_instrumental_drifts_200_ms(self) -> None:
        clock = VirtualClock()
        fake = FakeMixxx(clock, vocal_latency=0.02)
        report = self._run(_plan(self.index, drift=0.2), fake, clock)
        self.assertLess(report["held_within_ms"], 30.0, report["held_within_ms"])

    def test_schedule_and_dry_run_never_touch_mixxx(self) -> None:
        plan = _plan(self.index)
        timing = stem_layer.schedule(plan)
        self.assertGreater(timing["vocal_start_after_s"], 0)
        self.assertGreater(timing["total_seconds"], timing["layer_end_after_s"])
        factory = mock.Mock(side_effect=AssertionError("dry run must not connect"))
        status = stem_layer.run_layer(_plan(self.index, vocal_level_db=-7.0, ending="play_out"), dry_run=True,
                                      control_factory=factory)
        self.assertEqual((status["ending"], status["vocal_level_source"]), ("play_out", "explicit"))
        self.assertAlmostEqual(status["resolved_vocal_level_db"], -7.0, delta=0.05)
        self.assertIsNone(status["held_snares_within"])

    def test_instrumental_holds_its_tempo_once_the_vocal_track_has_ended(self) -> None:
        # The vocal file ends before the fade does. Following the stopped vocal deck pulled the
        # instrumental 3% slow (measured in a recorded take, 2026-11-29: 77.9 down to 74.4 BPM).
        clock = VirtualClock()
        fake = StoppingMixxx(clock)
        report = self._run(_plan(self.index, drift=0.2), fake, clock)
        timing = report["schedule"]
        ended = timing["vocal_end_after_s"]
        before = [speed for at, speed in fake.bed_speeds if ended - 8.0 <= at < ended - 0.1]
        after = [speed for at, speed in fake.bed_speeds if ended + 0.5 < at < timing["total_seconds"] - 0.5]
        held = [speed for at, speed in fake.bed_speeds if ended - 0.1 <= at <= ended + 0.5][-1]
        self.assertEqual(after, [])                                   # nothing steers it after the last word
        self.assertAlmostEqual(held, sum(before) / len(before), delta=0.006)
        self.assertLess(report["held_snares_within"], 30.0)
        self.assertEqual(report["held_within_ms"], report["held_snares_within"])
        self.assertAlmostEqual(len(report["errors_ms"]) * stem_layer.FOLLOW_INTERVAL_S,
                               timing["vocal_measurement_seconds"], delta=8.0)    # only while the vocal sounded

    def test_play_out_leaves_the_instrumental_alone_to_the_end_of_its_recording(self) -> None:
        clock = VirtualClock()
        fake = StoppingMixxx(clock)
        report = self._run(_plan(self.index, ending="play_out", vocal_level_db=-4.0), fake, clock)
        bed = [(at, key, value) for at, group, key, value in fake.writes if group == "[Channel1]"]
        self.assertTrue(all(value == 1.0 for _, key, value in bed if key == "volume"))     # never faded
        stop_at = [at for at, key, value in bed if key == "play" and not value][0]
        self.assertAlmostEqual(stop_at, report["schedule"]["total_seconds"], delta=3.0)
        self.assertGreater(fake.decks["[Channel1]"].position, 299.0)                     # of 300 s
        ended = report["schedule"]["vocal_end_after_s"]
        self.assertEqual([s for at, s in fake.bed_speeds if ended + 0.5 < at < stop_at - 0.1], [])
        vocal_volume = [value for _, group, key, value in fake.writes if (group, key) == ("[Channel2]", "volume")]
        self.assertLess(min(vocal_volume), 0.05)                                           # the vocal deck is faded out
        self.assertEqual(report["ending"], "play_out")
        self.assertAlmostEqual(report["resolved_vocal_level_db"], -4.0, delta=0.05)
        self.assertLess(report["held_snares_within"], 30.0)

    def test_matching_the_instrumentals_tempo_slows_the_vocal_and_the_snares_still_hold(self) -> None:
        clock = VirtualClock()
        fake = StoppingMixxx(clock)
        plan = _plan(self.index, bed_tempo=70.0, tempo_mode="match_instrumental")
        report = self._run(plan, fake, clock)
        vocal_rates = [value for _, group, key, value in fake.writes if (group, key) == ("[Channel2]", "rate")]
        ranges = [value for _, group, key, value in fake.writes if (group, key) == ("[Channel2]", "rateRange")]
        self.assertGreater(ranges[-1], 0.11)                               # widened past Mixxx's usual 8%
        self.assertEqual(report["tempo_mode"], "match_instrumental")
        keylock = [value for _, group, key, value in fake.writes if (group, key) == ("[Channel2]", "keylock")]
        self.assertEqual((keylock[0], keylock[-1]), (1, 0.0))                # on for the layer, then as it was
        slowest = 1.0 - max(vocal_rates, key=abs) * ranges[-1]              # this fake's slider is inverted
        self.assertAlmostEqual(slowest, plan["tempo"]["vocal_rate"], places=3)
        self.assertLess(report["held_snares_within"], 30.0)

    def test_a_far_instrumental_is_sped_up_to_the_vocal_and_the_snares_hold(self) -> None:
        clock = VirtualClock()
        fake = StoppingMixxx(clock)
        report = self._run(_plan(self.index, bed_tempo=70.0), fake, clock)
        self.assertGreater(fake.decks["[Channel1]"].values["rateRange"], 0.15)
        self.assertLess(report["held_snares_within"], 30.0)
        self.assertEqual([value for _, group, key, value in fake.writes if (group, key) == ("[Channel2]", "rate")
                          and value], [])                                  # the voice is still not stretched

    def test_lock_error_sign(self) -> None:
        plan = _plan(self.index)
        b, v = plan["bed"]["entry_index"], plan["vocal"]["anchor_index"]
        self.assertAlmostEqual(stem_layer.lock_error_beats(plan, b + 0.1, v), 0.1)


class MixSheetStemTests(unittest.TestCase):
    def test_vocal_gets_type_and_ranked_beds(self) -> None:
        from brain.mix_llm_refine import _mark_stems

        ids = {
            "t000": {"track_id": "/a", "title": "Get Up (Acapella)", "artist": "50 Cent", "bpm": 93.0, "key": "F#m"},
            "t001": {"track_id": "/b", "title": "Outta Control - Instrumental", "artist": "50 Cent", "bpm": 92.0, "key": "Ebm"},
            "t002": {"track_id": "/c", "title": "In Da Club", "artist": "50 Cent", "bpm": 90.0, "key": "F#m"},
        }
        songs = [{"id": sid} for sid in ids]
        _mark_stems(songs, ids)
        self.assertEqual(songs[0]["type"], "vocals_only")
        self.assertEqual(songs[0]["layer_beds"][0][0], "t001")
        self.assertEqual(songs[1]["type"], "instrumental")
        self.assertNotIn("type", songs[2])


class StemApiTests(unittest.TestCase):
    def test_routes_register_and_refuse_a_one_beat_count_shift(self) -> None:
        from brain import api_router
        from brain.api import api_stems
        from brain.playlist_editor import PlaylistApp

        api_router.clear()
        for pattern, methods, handler in api_stems.ROUTES:
            api_router.register(pattern, methods, handler)
        handler, _ = api_router.route("POST", "/api/stems/layer")
        self.assertIs(handler, api_stems.layer)
        app = object.__new__(PlaylistApp)
        app.mix_run_thread, app.mix_state = None, {"running": 0, "mixxx_control_port": 9995}
        app.control_port_override = None
        app.audition = mock.Mock(is_playing=lambda: False)
        app.stem_layer = mock.Mock()
        app.by_id = {}
        app.registry_path, app.legacy_index = "/nonexistent/registry.json", Path("/tmp/x.sqlite3")
        with self.assertRaises(api_stems.ApiError) as raised:
            api_stems.layer(app, {}, "POST", {"vocal_id": "/a", "bed_id": "/b", "count_shift_beats": 1}, {})
        self.assertEqual(raised.exception.status, 409)
        api_stems.layer(app, {}, "POST", {"vocal_id": "/a", "bed_id": "/b", "count_shift_beats": 2, "dry_run": True}, {})
        kwargs = app.stem_layer.start.call_args.kwargs
        self.assertEqual(kwargs["options"]["count_shift_beats"], 2)
        self.assertTrue(kwargs["options"]["dry_run"])
        # No level sent, or null: the planner calculates it. It is never turned into 0 dB.
        self.assertNotIn("vocal_level_db", kwargs["options"])
        self.assertEqual((kwargs["options"]["ending"], kwargs["options"]["tempo_mode"]), ("fade_after_vocal", "match_vocal"))
        self.assertEqual(kwargs["info"]["vocal_level_source"], "calculated")
        pair = {"vocal_id": "/a", "bed_id": "/b", "dry_run": True}
        api_stems.layer(app, {}, "POST", {**pair, "vocal_level_db": None}, {})
        self.assertNotIn("vocal_level_db", app.stem_layer.start.call_args.kwargs["options"])
        api_stems.layer(app, {}, "POST", {**pair, "vocal_level_db": -4, "ending": "play_out",
                                          "tempo_mode": "compromise"}, {})
        kwargs = app.stem_layer.start.call_args.kwargs
        self.assertEqual((kwargs["options"]["vocal_level_db"], kwargs["options"]["ending"],
                          kwargs["options"]["tempo_mode"]), (-4.0, "play_out", "compromise"))
        self.assertEqual((kwargs["info"]["vocal_level_source"], kwargs["info"]["ending"]), ("explicit", "play_out"))
        starts = app.stem_layer.start.call_count
        for bad in ({"vocal_level_db": "loud"}, {"vocal_level_db": True}, {"vocal_level_db": float("nan")},
                    {"ending": None}, {"ending": ""}, {"ending": "stop"}, {"ending": 3}, {"tempo_mode": "fastest"}, {"tempo_mode": None}, {"tempo_mode": "vocal"}):
            with self.assertRaises(api_stems.ApiError) as raised:
                api_stems.layer(app, {}, "POST", {**pair, **bad}, {})
            self.assertEqual(raised.exception.status, 400, bad)
        self.assertEqual(app.stem_layer.start.call_count, starts)       # refused before anything starts
        api_router.clear()

    def test_session_command_carries_the_choices(self) -> None:
        session = stem_layer.StemLayerSession(python="py")
        cmd = session.command(vocal_id="/v", bed_id="/b", port=9995,
                              options={"vocal_from_seconds": 20.5, "count_shift_beats": -2, "dry_run": True,
                                       "index_path": "/i.sqlite3"})
        self.assertEqual(cmd[:4], ["py", "-u", "-m", "hands.stem_layer"])
        for flag in ("--vocal-from", "20.5", "--count-shift", "-2", "--dry-run", "--index"):
            self.assertIn(flag, cmd)
        self.assertFalse([part for part in cmd if part.startswith(("--vocal-level-db", "--ending", "--tempo-mode"))])
        cmd = session.command(vocal_id="/v", bed_id="/b", port=9995,
                              options={"vocal_level_db": -4.0, "ending": "play_out", "tempo_mode": "compromise"})
        for flag in ("--vocal-level-db=-4.0", "--ending=play_out", "--tempo-mode=compromise"):
            self.assertIn(flag, cmd)
        session._proc = proc = mock.Mock(stdout=[
            "tempo:        96.9 BPM, a compromise between the two tempos: the vocal plays -4.0%, the instrumental +4.2% (pitch held on both)\n",
            "vocal level:  -4.0 dB against the instrumental (the level you set)\n",
            "warning: the instrumental is moved +12.9% to reach 79.0 BPM: more than 8%\n"], wait=lambda: 0)
        session._follow(proc)
        status = session.status()
        self.assertEqual((status["playback_bpm"], status["vocal_tempo_movement_percent"], status["bed_tempo_movement_percent"]),
                         (96.9, -4.0, 4.2))                                   # signed, as the planner printed them
        self.assertEqual((status["resolved_vocal_level_db"], status["vocal_level_source"]), (-4.0, "explicit"))
        self.assertEqual(len(status["warnings"]), 1)
        args = cmd[cmd.index("hands.stem_layer") + 1:]
        with mock.patch.object(slp, "plan_layer", return_value=None) as planned, \
                mock.patch.object(stem_layer, "run_layer", return_value={}):
            self.assertEqual(stem_layer.main(args), 0)
        self.assertEqual((planned.call_args.kwargs["vocal_level_db"], planned.call_args.kwargs["ending"],
                          planned.call_args.kwargs["tempo_mode"]), (-4.0, "play_out", "compromise"))


class StemAnalysisTests(unittest.TestCase):
    """Ernest, 2026-11-29: Back To Life (A Cappella Intro Version) over Outta Control failed with
    "the vocal's tempo is unknown"; nothing on the Stems page could analyze the pair."""

    def setUp(self) -> None:
        StemCrateTests.setUp(self)
        self.vocal, self.bed = VOCAL_ID, BED_ID
        with closing(library_index.connect(self.index)) as db, db:
            db.execute("UPDATE tracks SET bpm = NULL, key = NULL")
            db.execute("INSERT INTO tracks (track_id, root, size_bytes, mtime_ns, title, artist, first_seen_at, "
                       "last_seen_at, available) VALUES (?,?,?,?,?,?,?,?,1)",
                       ("/m/ugk/01 Int'l Players Anthem.mp3", "/x", 1, 1, "Int'l Players Anthem (I Choose You)",
                        "UGK with Outkast", 0, 0))

    def _app(self):
        from brain.playlist_editor import PlaylistApp

        app = object.__new__(PlaylistApp)
        app.mix_run_thread, app.enrich_thread, app.stem_analysis_thread = None, None, None
        app.mix_state = {"running": 0, "mixxx_control_port": 9995}
        app.control_port_override = None
        app.stem_layer = mock.Mock(status=lambda: {"playing": False})
        app.registry_path, app.legacy_index = "/nonexistent/registry.json", self.index
        app._stem_rows = ["stale"]
        return app

    def test_the_pair_is_analyzed_with_the_full_mixes_of_the_vocals_song(self) -> None:
        tracks, lyric_ids = self._app().stem_analysis_targets(self.vocal, self.bed)
        titles = [t["title"] for t in tracks]
        self.assertEqual(titles[0], "Int'l Players Anthem (I Choose You) (Explicit Acappella)")
        self.assertIn("Int'l Players Anthem (I Choose You)", titles)        # the full mix gives the vocal its tempo
        self.assertEqual(titles[-1], "Careless Whisper (Instrumental)")
        self.assertNotIn(self.bed, lyric_ids)                               # an instrumental has no lyrics
        self.assertIn(self.vocal, lyric_ids)

    def test_analysis_fills_the_library_and_never_rewrites_the_current_sets_files(self) -> None:
        from brain import enrich_set

        tracks, lyric_ids = self._app().stem_analysis_targets(self.vocal, self.bed)
        lines: list[str] = []

        def fake_bpm(missing, port, *, progress=None):
            with closing(library_index.connect(self.index)) as db, db:
                for track in missing:
                    db.execute("UPDATE tracks SET bpm = 79.0, key = 'Dm' WHERE track_id = ?", (track["track_id"],))

        forbidden = mock.Mock(side_effect=AssertionError("a Stems pair must not overwrite the current set's file"))
        lyrics = mock.Mock(return_value=(1, 0))
        timelines = mock.Mock(return_value={})
        with mock.patch.object(enrich_set, "connect", lambda: library_index.connect(self.index)), \
                mock.patch.object(enrich_set, "fill_bpm", fake_bpm), \
                mock.patch.object(enrich_set, "fill_lyrics", lyrics), \
                mock.patch.object(enrich_set, "fill_chroma", mock.Mock(return_value=3)), \
                mock.patch.object(enrich_set, "fill_phrases", mock.Mock(return_value=3)), \
                mock.patch.object(enrich_set, "fill_beat_phase", mock.Mock(return_value=3)), \
                mock.patch.object(enrich_set, "export_phrases", forbidden), \
                mock.patch.object(enrich_set, "rewrite_similarity", forbidden), \
                mock.patch("brain.analyze_via_mixxx.pending_grid_ids", lambda ids: []), \
                mock.patch("brain.lyric_timeline.build_for_tracks", timelines):
            report = enrich_set.run_track_analysis(tracks, port=1, lyric_ids=lyric_ids, progress=lines.append)
        self.assertEqual((report["track_count"], report["complete"], report["bpm_analyzed"]), (3, 3, 3))
        self.assertTrue(all(t["bpm"] == 79.0 for t in report["tracks"]))
        looked_up = {t["track_id"] for t in lyrics.call_args.args[1]}
        self.assertEqual(looked_up, lyric_ids)                               # never the instrumental
        self.assertEqual({t["track_id"] for t in timelines.call_args.args[1]}, lyric_ids)
        self.assertTrue(any("3 of 3 tracks have a BPM" in line for line in lines))
        forbidden.assert_not_called()

    def test_route_starts_only_from_a_request_and_refuses_while_decks_are_busy(self) -> None:
        from brain.api import api_stems

        app = self._app()
        self.assertEqual(api_stems.analyze(app, {}, "GET", {}, {})[0]["phase"], "idle")
        for incomplete in ({}, {"vocal_id": self.vocal}, {"bed_id": self.bed}, {"vocal_id": 3, "bed_id": self.bed}):
            with self.assertRaises(api_stems.ApiError) as raised:       # the pair, never one of the two
                api_stems.analyze(app, {}, "POST", incomplete, {})
            self.assertEqual(raised.exception.status, 400)
        with self.assertRaises(api_stems.ApiError) as raised:
            api_stems.analyze(app, {}, "POST", {"vocal_id": "/not/in/the/library.mp3", "bed_id": self.bed}, {})
        self.assertEqual(raised.exception.status, 404)
        app.by_id, app.tracks = {}, []
        app.stem_layer = mock.Mock(status=lambda: {"playing": True, "dry_run": False})
        with self.assertRaises(api_stems.ApiError) as raised:
            api_stems.analyze(app, {}, "POST", {"vocal_id": self.vocal, "bed_id": self.bed}, {})
        self.assertEqual(raised.exception.status, 409)
        app.stem_layer = mock.Mock(status=lambda: {"playing": False})
        done = {"track_count": 3, "complete": 3, "tracks": []}
        with mock.patch("hands.mixxx_control.MixxxControl") as control, \
                mock.patch("brain.enrich_set.run_track_analysis", return_value=done) as run:
            control.return_value.__enter__.return_value.ping.return_value = True
            started, _ = api_stems.analyze(app, {}, "POST", {"vocal_id": self.vocal, "bed_id": self.bed}, {})
            app.stem_analysis_thread.join(timeout=5)
        self.assertEqual(started["track_count"], 3)
        status, _ = api_stems.analyze(app, {}, "GET", {}, {})
        self.assertEqual((status["running"], status["phase"], status["report"]), (False, "finished", done))
        self.assertEqual((status["completed"], status["error"]), (True, None))
        self.assertEqual(status["progress_lines"], status["log"])
        self.assertEqual(api_stems.analyze(app, {}, "GET", {}, {})[0]["progress_lines"], status["progress_lines"])
        with mock.patch("hands.mixxx_control.MixxxControl", side_effect=OSError("refused")):
            api_stems.analyze(app, {}, "POST", {"vocal_id": self.vocal, "bed_id": self.bed}, {})
            app.stem_analysis_thread.join(timeout=5)
        failed, _ = api_stems.analyze(app, {}, "GET", {}, {})
        self.assertEqual((failed["completed"], failed["running"]), (False, False))
        self.assertIn("start Mixxx and press Analyze again", failed["error"])
        self.assertEqual(run.call_args.kwargs["port"], 9995)
        self.assertIsNone(app._stem_rows)                                   # the lists re-read BPM and key

    def test_a_missing_tempo_points_at_analysis_not_only_a_flag(self) -> None:
        def measure(kind, path, **kw):
            if kind == "vocal":
                return {"first_seconds": 1.0, "last_seconds": 30.0, "rms_db_50ms": [-12.0] * 800,
                        "loudness_db": -20.0, "duration_seconds": 40.0}
            return {"beats": _bed_beats(), "snare_parity": 0, "bpm": 77.0, "loudness_db": -18.0,
                    "duration_seconds": 300.0}

        from brain.api import api_stems

        with self.assertRaises(slp.LayerPlanError) as raised:
            slp.plan_layer(self.vocal, self.bed, index_path=self.index, mixxx_db=NO_MIXXX, measure=measure)
        self.assertNotIn("--vocal-bpm", str(raised.exception))
        app = self._app()
        app.stem_layer = mock.Mock(status=lambda: {"playing": False, "phase": "failed", "error": str(raised.exception)})
        status, _ = api_stems.layer(app, {}, "GET", {}, {})
        self.assertEqual(status["analyze_action"], "/api/stems/analyze")
        self.assertIn("Press Analyze this pair", status["error"])
        self.assertNotIn("--", status["error"])
        app.stem_layer = mock.Mock(status=lambda: {"playing": False, "phase": "refused", "error": "deck 1 is playing"})
        self.assertNotIn("analyze_action", api_stems.layer(app, {}, "GET", {}, {})[0])


FULL_ID = "/m/wham/08 Careless Whisper.mp3"


def _mp4(*moov_children: bytes, moov_last: bool = True) -> bytes:
    import struct

    def box(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I4s", 8 + len(body), kind) + body

    moov = box(b"moov", box(b"mvhd", b"\0" * 20) + b"".join(moov_children))
    head, mdat = box(b"ftyp", b"isom" + b"\0" * 8), box(b"mdat", b"audio" * 9)
    return head + mdat + moov if moov_last else head + moov + mdat


class StemFileTests(unittest.TestCase):
    """Ernest, 2026-11-29: "I'd like to be able to do live stem separation, or at least have a
    mix plan that can do so." Mixxx plays stem files but only knows one by its manifest."""

    def test_the_manifest_goes_under_moov_udta_and_sizes_stay_right(self) -> None:
        import json
        import struct

        from brain import stem_separate_worker as worker

        plain = _mp4()
        with_udta = _mp4(struct.pack(">I4s", 20, b"udta") + struct.pack(">I4s", 12, b"meta") + b"\0" * 4)
        for data in (plain, with_udta):
            out = worker.with_stem_manifest(data)
            top = list(worker._boxes(out, 0, len(out)))
            self.assertEqual([kind for kind, *_ in top], [b"ftyp", b"mdat", b"moov"])
            self.assertEqual(sum(size for *_, size in top), len(out))            # every size still adds up
            _, moov_at, _, moov_size = top[-1]
            udta = [b for b in worker._boxes(out, moov_at + 8, moov_at + moov_size) if b[0] == b"udta"]
            self.assertEqual(len(udta), 1)
            _, at, _, size = udta[0]
            stem = [b for b in worker._boxes(out, at + 8, at + size) if b[0] == b"stem"]
            self.assertEqual(len(stem), 1)
            manifest = json.loads(out[stem[0][1] + 8:stem[0][1] + stem[0][3]])
            self.assertEqual([part["name"] for part in manifest["stems"]], ["Drums", "Bass", "Other", "Vocals"])
            self.assertEqual(manifest["version"], 1)
            self.assertEqual(out[:top[-1][1]], data[:top[-1][1]])                  # the audio is not moved
            self.assertEqual(worker.with_stem_manifest(out), out)                 # adding twice changes nothing
        with self.assertRaises(ValueError):                                       # audio after moov would shift
            worker.with_stem_manifest(_mp4(moov_last=False))

    def test_the_worker_is_cpu_only_and_runs_outside_the_base_install(self) -> None:
        from brain import stem_separation as ss

        source = (ss.WORKER).read_text()
        self.assertIn('device="cpu"', source)                 # the Apple GPU path returned wrong audio
        self.assertNotIn('"mps"', source)
        self.assertIn('"alac"', source)                       # lossless: no encoder delay, sample-aligned
        self.assertIn("# /// script", source)
        self.assertIn("os.nice(", source)                     # a live mix comes first
        command = ss.worker_command("/m/a.mp3", Path("/stems/a.stem.mp4"), title="T", artist="A")
        self.assertEqual(command[:4], ["uv", "run", "--quiet", "--script"])
        self.assertEqual(command[4:7], [str(ss.WORKER), "/m/a.mp3", "/stems/a.stem.mp4"])
        pyproject = (Path(__file__).resolve().parent.parent / "pyproject.toml").read_text()
        self.assertNotIn("demucs", pyproject)
        self.assertNotIn("torch", pyproject)
        self.assertEqual(ss.STEM_ORDER, ("drums", "bass", "other", "vocals"))
        self.assertEqual(ss.part_command("/s.stem.mp4", "vocals", sr=11025)[5:7], ["-map", "0:a:4"])
        self.assertEqual(ss.part_command("/s.stem.mp4", "drums", sr=11025)[5:7], ["-map", "0:a:1"])
        self.assertIn("amix=inputs=3:normalize=0", " ".join(ss.part_command("/s.stem.mp4", "instrumental", sr=11025)))
        with self.assertRaises(ValueError):
            ss.part_command("/s.stem.mp4", "guitar", sr=11025)

    def test_a_separated_part_has_an_id_of_its_own(self) -> None:
        from brain import stem_separation as ss

        key = "0123456789abcdef"
        vocal, bed = ss.synthetic_id(FULL_ID, "vocal", key), ss.synthetic_id(FULL_ID, "instrumental", key)
        self.assertNotEqual(vocal, bed)
        self.assertNotIn(FULL_ID, (vocal, bed))                                 # never mistaken for the song itself
        self.assertEqual(ss.synthetic_id(FULL_ID, "vocal", key), vocal)        # the same every time
        self.assertEqual(ss.parse_synthetic_id(vocal), {"role": "vocal", "key": key, "source_track_id": FULL_ID})
        self.assertTrue(ss.is_synthetic(bed))
        for other in (FULL_ID, "separated:drums:0123456789abcdef:/a.mp3", "separated:vocal:short:/a.mp3", "separated:vocal"):
            self.assertIsNone(ss.parse_synthetic_id(other))
        self.assertEqual(ss.stem_mask("vocal"), {"drums": False, "bass": False, "other": False, "vocals": True})
        self.assertEqual(ss.stem_mask("instrumental"), {"drums": True, "bass": True, "other": True, "vocals": False})
        self.assertEqual(ss.cache_root({"CLAWDJ_STEMS_DIR": "/elsewhere"}), Path("/elsewhere"))
        self.assertEqual(ss.cache_root({}), Path.home() / "Music" / "claw-dj" / "stems")


class _FakeWorker:
    """Stands in for the separation child process: writes the target and reports like it."""

    def __init__(self, *, fail: str | None = None, gate=None) -> None:
        self.fail, self.commands, self.gate = fail, [], gate

    def __call__(self, command, **kwargs):
        import io
        import json

        self.commands.append(command)
        if self.gate is not None:
            self.gate.wait(5)
        lines = [json.dumps({"phase": "decoding"}), json.dumps({"phase": "separating", "song_seconds": 300.0})]
        if self.fail:
            Path(command[6] + ".partial").write_bytes(b"half")                # a stopped run's leftovers
            lines.append(json.dumps({"done": False, "error": self.fail}))
        else:
            Path(command[6]).write_bytes(b"stems")
            lines += [json.dumps({"phase": "writing"}),
                      json.dumps({"done": True, "target": command[6], "song_seconds": 300.0, "residual_db": -29.0,
                                  "took_seconds": 61.0, "model": "htdemucs", "size_bytes": 5})]
        proc = mock.Mock()
        proc.stdout, proc.stderr = io.StringIO("\n".join(lines) + "\n"), io.StringIO("")
        proc.wait.return_value = 1 if self.fail else 0
        return proc


_LOUDNESS = {"mix": -14.0, "drums": -20.0, "bass": -21.0, "other": -20.5, "vocals": -18.0, "instrumental": -16.0}


def _finish(path: str) -> dict:
    return {"loudness_db": dict(_LOUDNESS), "mix_lufs": -10.5, "replaygain_db": -7.5}


class _RealSongs(unittest.TestCase):
    """A library whose full song is a real file, with a stems folder beside it."""

    def setUp(self) -> None:
        from brain import stem_separation as ss

        self.ss = ss
        self.folder = Path(tempfile.mkdtemp())
        (self.folder / "music").mkdir()
        self.source = str(self.folder / "music" / "08 Careless Whisper.mp3")
        Path(self.source).write_bytes(b"the original song")
        self.stems = self.folder / "stems"
        self.index = _index_with([
            {"track_id": VOCAL_ID, "title": "Int'l Players Anthem (I Choose You) (Explicit Acappella)",
             "artist": "UGK with Outkast", "duration_seconds": 236.2, "bpm": 79.0, "key": "Bbm"},
            {"track_id": BED_ID, "title": "Careless Whisper (Instrumental)", "artist": "Wham!",
             "duration_seconds": 303.0, "bpm": 77.0, "key": "Dm"},
            {"track_id": self.source, "title": "Careless Whisper", "artist": "Wham!", "duration_seconds": 300.0,
             "bpm": 77.0, "key": "Dm"},
        ])
        self._env = mock.patch.dict("os.environ", {"CLAWDJ_STEMS_DIR": str(self.stems)})
        self._env.start()
        self.addCleanup(self._env.stop)
        self.addCleanup(self._idle)

    def _idle(self) -> None:
        self.ss.wait(5)
        with self.ss._lock:
            self.ss._job.clear()
            self.ss._job.update(running=False, track_id=None, phase="idle", progress=None, progress_lines=[],
                                completed=False, record=None, error=None)

    def _make(self, worker=None, **kwargs) -> dict:
        return self.ss.separate(self.source, title="Careless Whisper", artist="Wham!", root=self.stems,
                                popen=worker or _FakeWorker(), finish=_finish, **kwargs)

    def _ids(self, record: dict) -> tuple[str, str]:
        return (self.ss.synthetic_id(self.source, "vocal", record["key"]),
                self.ss.synthetic_id(self.source, "instrumental", record["key"]))


class StemSeparationTests(_RealSongs):
    def test_a_song_is_separated_once_and_its_original_is_never_touched(self) -> None:
        ss = self.ss
        before = (Path(self.source).read_bytes(), Path(self.source).stat().st_mtime_ns)
        self.assertIsNone(ss.load_record(self.source, root=self.stems))
        phases, worker = [], _FakeWorker()
        record = self._make(worker, progress=lambda message: phases.append(message["phase"]))
        self.assertEqual(phases, ["decoding", "separating", "writing", "measuring"])
        self.assertFalse(record["reused"])
        self.assertTrue(record["stem_file"].endswith(".stem.mp4"))
        self.assertIn("Wham! - Careless Whisper [", Path(record["stem_file"]).name)
        self.assertEqual(Path(record["stem_file"]).parent, self.stems)         # outside the music folder
        self.assertEqual(record["stem_order"], ["drums", "bass", "other", "vocals"])
        self.assertEqual((record["model"], record["replaygain_db"], record["loudness_db"]["instrumental"]),
                         ("htdemucs", -7.5, -16.0))
        self.assertEqual(record["source_fingerprint"], ss.source_fingerprint(self.source))
        self.assertEqual(set(record["source_fingerprint"]), {"size", "mtime_ns"})
        self.assertEqual((Path(self.source).read_bytes(), Path(self.source).stat().st_mtime_ns), before)
        self.assertEqual(sorted(p.name for p in Path(self.source).parent.iterdir()), ["08 Careless Whisper.mp3"])
        self.assertEqual(ss.load_record(self.source, root=self.stems)["stem_file"], record["stem_file"])
        self.assertEqual(list(ss.current_records(self.stems)), [self.source])
        self.assertTrue(self._make(worker)["reused"])
        self.assertEqual(len(worker.commands), 1)                              # never separated twice

    def test_changed_source_or_missing_stem_file_no_longer_counts(self) -> None:
        import os

        ss = self.ss
        record = self._make()
        vocal_id, _ = self._ids(record)
        self.assertEqual(ss.resolve(vocal_id, root=self.stems)["role"], "vocal")
        os.utime(self.source, ns=(1, 1))                                       # the song's file was replaced
        self.assertIsNone(ss.load_record(self.source, root=self.stems))
        self.assertEqual(ss.current_records(self.stems), {})
        with self.assertRaises(ss.StaleStems) as raised:                       # the old part is no longer selectable
            ss.resolve(vocal_id, root=self.stems)
        self.assertIn("Make stems", str(raised.exception))
        self.assertNotIn("--", str(raised.exception))
        listed = ss.list_sources(search="careless", index_path=self.index, root=self.stems)
        self.assertEqual([(row["has_stems"], row["stale"], row["status"]) for row in listed], [(False, True, "stale")])
        fresh = self._make()
        self.assertNotEqual(fresh["key"], record["key"])
        Path(fresh["stem_file"]).unlink()
        self.assertIsNone(ss.load_record(self.source, root=self.stems))        # a record without its audio

    def test_a_failed_separation_says_why_and_leaves_nothing_behind(self) -> None:
        ss = self.ss
        with self.assertRaises(ss.SeparationError) as raised:
            self._make(_FakeWorker(fail="the separated parts do not add back up to the song"))
        self.assertIn("do not add back up", str(raised.exception))
        self.assertEqual(list(self.stems.iterdir()), [])                       # no record, no half file
        with self.assertRaises(ss.SeparationError):
            ss.separate(str(self.folder / "gone.mp3"), root=self.stems, popen=_FakeWorker(), finish=_finish)

        def no_uv(command, **kwargs):
            raise FileNotFoundError("uv")

        with self.assertRaises(ss.SeparationError) as raised:
            self._make(no_uv)
        self.assertIn("uv", str(raised.exception))

    def test_one_job_at_a_time_with_ordered_progress(self) -> None:
        import threading

        ss = self.ss
        self.assertEqual((ss.status()["running"], ss.status()["phase"]), (False, "idle"))
        with self.assertRaises(KeyError):
            ss.start("/not/in/the/library.mp3", index_path=self.index, root=self.stems)
        with self.assertRaises(ValueError):                                    # an acapella already is a part
            ss.start(VOCAL_ID, index_path=self.index, root=self.stems)
        gate, worker = threading.Event(), None
        worker = _FakeWorker(gate=gate)
        started = ss.start(self.source, index_path=self.index, root=self.stems, popen=worker, finish=_finish)
        self.assertEqual((started["running"], started["track_id"], started["label"]),
                         (True, self.source, "Wham! — Careless Whisper"))
        self.assertEqual(ss.start(self.source, index_path=self.index, root=self.stems)["track_id"], self.source)
        other = str(self.folder / "music" / "other.mp3")
        with self.assertRaises(ss.SeparationBusy):                             # another song must wait its turn
            ss.start(other, index_path=self.index, root=self.stems)
        running = ss.list_sources(search="careless whisper wham", index_path=self.index, root=self.stems)
        self.assertEqual([row["status"] for row in running], ["running"])
        gate.set()
        done = ss.wait(5)
        self.assertEqual((done["running"], done["completed"], done["error"], done["progress"]), (False, True, None, 1.0))
        self.assertEqual(len(worker.commands), 1)                              # one worker, however often it was asked
        lines = done["progress_lines"]
        self.assertEqual(lines[0], "making stems for Wham! — Careless Whisper")
        self.assertLess(lines.index("reading the song"), lines.index("writing the stem file"))
        self.assertTrue(lines[-1].startswith("stems made: "))
        self.assertEqual(done["record"]["stem_file"], ss.load_record(self.source, root=self.stems)["stem_file"])
        ready = ss.list_sources(search="careless", index_path=self.index, root=self.stems)
        self.assertEqual([(row["track_id"], row["has_stems"], row["status"]) for row in ready], [(self.source, True, "ready")])
        self.assertEqual(ss.list_sources(search="players anthem", index_path=self.index, root=self.stems), [])
        self.assertEqual(ss.list_sources(search="  ", index_path=self.index, root=self.stems), [])

    def test_a_failed_job_reports_plainly_and_can_be_run_again(self) -> None:
        ss = self.ss
        ss.start(self.source, index_path=self.index, root=self.stems, popen=_FakeWorker(fail="no room left on the disk"),
                 finish=_finish)
        failed = ss.wait(5)
        self.assertEqual((failed["running"], failed["completed"], failed["phase"]), (False, False, "failed"))
        self.assertIn("no room left on the disk", failed["error"])
        self.assertEqual(list(self.stems.iterdir()), [])
        ss.start(self.source, index_path=self.index, root=self.stems, popen=_FakeWorker(), finish=_finish)
        self.assertTrue(ss.wait(5)["completed"])


def _separated_measure(stem_file: str):
    vp = 60 / 77.0
    rms = [-80.0] * 300 + [-12.0] * 5000 + [-80.0] * 700     # the sung part from 15 s to 265 s
    song = {"beats": list(np.arange(0.2, 300.0, vp)), "snare_parity": 1, "bpm": 77.0, "drift_ms": 20.0,
            "snare_confidence": 0.7, "duration_seconds": 300.0}

    def measure(kind, path, **kw):
        if kind == "separated_vocal":
            assert kw["stem_path"] == stem_file and not path.startswith("separated:")
            return {**song, "first_seconds": 15.0, "last_seconds": 265.0, "rms_db_50ms": rms, "loudness_db": -18.0,
                    "mix_loudness_db": -14.0, "real_bpm": 77.0, "backbeat": "measured_via_full_mix"}
        if kind == "separated_bed":
            assert kw["stem_path"] == stem_file and not path.startswith("separated:")
            return {**song, "loudness_db": -16.0, "mix_loudness_db": -14.0}
        if kind == "vocal":
            return {"first_seconds": 20.0, "last_seconds": 170.0, "rms_db_50ms": [-80.0] * 400 + [-12.0] * 3000 + [-80.0] * 200,
                    "loudness_db": -20.0, "duration_seconds": 180.0, "real_bpm": 79.0, "drift_ms": 10.0,
                    "beats": list(np.arange(0.1, 180.0, 60 / 79.0)), "snare_parity": 1, "backbeat": "measured_via_full_mix"}
        return {"beats": _bed_beats(), "snare_parity": 0, "bpm": 77.0, "drift_ms": 0.0, "snare_confidence": 0.6,
                "loudness_db": -10.0, "duration_seconds": 300.0}

    return measure


class SeparatedLayerPlanTests(_RealSongs):
    def setUp(self) -> None:
        super().setUp()
        self.record = self._make()
        self.vocal_part, self.bed_part = self._ids(self.record)

    def _plan(self, vocal_id: str, bed_id: str, *, analysis: dict | None = None, **kwargs) -> dict:
        with mock.patch("brain.stem_crate._mixxx_analysis", return_value=analysis or {}):
            return slp.plan_layer(vocal_id, bed_id, index_path=self.index, mixxx_db=NO_MIXXX,
                                  measure=_separated_measure(self.record["stem_file"]), **kwargs)

    def test_a_full_song_needs_stems_before_its_vocal_can_be_layered(self) -> None:
        import os

        with self.assertRaises(slp.LayerPlanError) as raised:                   # it has stems: point at the row
            self._plan(self.source, BED_ID)
        self.assertIn("separated vocal", str(raised.exception))
        with self.assertRaises(slp.LayerPlanError) as raised:                   # the wrong part for the slot
            self._plan(self.bed_part, BED_ID)
        self.assertIn("Instrumentals list", str(raised.exception))
        os.utime(self.source, ns=(1, 1))                                        # the song changed: stems are stale
        for vocal in (self.source, self.vocal_part):
            with self.assertRaises(slp.LayerPlanError) as raised:
                self._plan(vocal, BED_ID)
            self.assertIn("Make stems", str(raised.exception))                  # the page action, by name
            self.assertNotIn("--", str(raised.exception))                       # never a command-line flag
            self.assertNotIn("/api/", str(raised.exception))
        with self.assertRaises(slp.LayerPlanError):                             # an instrumental is still no vocal
            self._plan(BED_ID, BED_ID)

    def test_a_separated_vocal_plays_from_its_stem_file_with_the_band_muted(self) -> None:
        plan = self._plan(self.vocal_part, BED_ID)
        vocal, bed = plan["vocal"], plan["bed"]
        self.assertEqual((vocal["material_type"], vocal["separated"], vocal["separated_role"]), ("separated", True, "vocal"))
        self.assertEqual((vocal["track_id"], vocal["source_track_id"], vocal["stem_file"]),
                         (self.vocal_part, self.source, self.record["stem_file"]))
        self.assertEqual(list(vocal["stem_mask"].items()),
                         [("drums", False), ("bass", False), ("other", False), ("vocals", True)])
        self.assertEqual((vocal["retained_stems"], vocal["muted_stems"]), (["vocals"], ["drums", "bass", "other"]))
        self.assertEqual((vocal["source_offset_seconds"], vocal["source_fingerprint"], vocal["cache_key"]),
                         (0.0, self.record["source_fingerprint"], self.record["key"]))
        self.assertEqual((vocal["separation_model"], vocal["part_loudness_db"]), ("htdemucs", -18.0))
        self.assertEqual((bed["material_type"], bed["separated"], "stem_file" in bed), ("studio", False, False))
        # Timing is the song's own beat map, offset 0: measured, never cross-correlated with another mix.
        self.assertEqual((vocal["tempo_source"], vocal["sibling"], plan["alignment"]["backbeat"]),
                         ("its_own_song", None, "measured"))
        self.assertEqual(vocal["anchor_index"] % 2, 0)                          # a kick beat (snare parity is 1)
        self.assertTrue(any("separated from the full song" in line for line in slp.describe(plan)))
        self.ss.validate_side(vocal, root=self.stems)                           # what the performer checks
        import json

        self.assertEqual(json.loads(json.dumps(plan))["vocal"]["stem_mask"], vocal["stem_mask"])   # survives --save-plan

    def test_a_separated_instrumental_mutes_only_the_vocal_and_keeps_its_mids(self) -> None:
        plan = self._plan(VOCAL_ID, self.bed_part)
        bed = plan["bed"]
        self.assertEqual((bed["separated_role"], bed["stem_file"], bed["muted_stems"], bed["retained_stems"]),
                         ("instrumental", self.record["stem_file"], ["vocals"], ["drums", "bass", "other"]))
        self.assertEqual(plan["vocal"]["material_type"], "studio")
        self.assertEqual(plan["levels"]["bed_eq"], {"low": 1.0, "mid": slp.BED_MID_INSTRUMENTAL, "high": 1.0})
        # The full song chosen as it is stays the old full-mix bed: its singer steps back, nothing is muted.
        whole = self._plan(VOCAL_ID, self.source)
        self.assertEqual((whole["bed"]["material_type"], whole["levels"]["bed_eq"]["mid"]), ("studio", slp.BED_MID_FULL_MIX))
        both = self._plan(self.vocal_part, self.bed_part)                       # the same stem file on both decks
        self.assertEqual(both["vocal"]["stem_file"], both["bed"]["stem_file"])
        self.assertNotEqual(both["vocal"]["stem_mask"], both["bed"]["stem_mask"])

    def test_levels_follow_the_loudness_of_the_parts_not_of_the_whole_song(self) -> None:
        stem_file = self.record["stem_file"]
        both = {VOCAL_ID: {"replaygain": 1.0}, BED_ID: {"replaygain": 0.5}, stem_file: {"replaygain": 0.42}}
        # ReplayGain on both files: the vocal part sits 4 dB under its levelled song.
        plan = self._plan(self.vocal_part, BED_ID, analysis=both)
        levels = plan["levels"]
        self.assertEqual(levels["method"], "mixxx_replaygain_and_separated_parts")
        self.assertAlmostEqual(plan["resolved_vocal_level_db"], 1.94, delta=0.05)    # where a studio acapella sits
        self.assertEqual((levels["vocal_pregain"], plan["vocal_level_source"]), (1.0, "calculated"))
        self.assertAlmostEqual(20 * math.log10(1.0 / levels["bed_pregain"]), 1.94 + 4.0, delta=0.05)
        explicit = self._plan(self.vocal_part, BED_ID, analysis=both, vocal_level_db=-4.0)
        self.assertEqual((explicit["resolved_vocal_level_db"], explicit["vocal_level_source"]), (-4.0, "explicit"))
        self.assertLessEqual(max(explicit["levels"]["vocal_pregain"], explicit["levels"]["bed_pregain"]), 1.0)
        # A separated instrumental is 2 dB under its song, so the vocal comes down by that much more.
        bed_plan = self._plan(VOCAL_ID, self.bed_part, analysis=both, vocal_level_db=-4.0)
        gains = bed_plan["levels"]
        self.assertAlmostEqual(20 * math.log10(gains["vocal_pregain"] / gains["bed_pregain"]), -4.0 - 2.0, delta=0.05)
        # The instrumental is unknown to Mixxx and plays raw; the stem file's own tag (-7.5 dB) still applies.
        raw = self._plan(self.vocal_part, BED_ID, vocal_level_db=0.0)
        self.assertEqual(raw["levels"]["method"], "measured_loudness_of_separated_parts")
        source = (-18.0 - 7.5) - (-10.0)
        self.assertAlmostEqual(20 * math.log10(raw["levels"]["vocal_pregain"] / raw["levels"]["bed_pregain"]),
                               0.0 - source, delta=0.05)
        self.assertEqual(raw["levels"]["vocal_pregain"], 1.0)                   # never boosted


class SeparatedLiveTests(_RealSongs):
    def setUp(self) -> None:
        super().setUp()
        self.record = self._make()
        self.vocal_part, self.bed_part = self._ids(self.record)
        self.loaded: dict[int, str] = {}
        self.expected_bpm: dict[int, float | None] = {}

    def _plan(self, vocal_id: str, bed_id: str) -> dict:
        with mock.patch("brain.stem_crate._mixxx_analysis", return_value={}):
            return slp.plan_layer(vocal_id, bed_id, index_path=self.index, mixxx_db=NO_MIXXX,
                                  measure=_separated_measure(self.record["stem_file"]))

    def _run(self, plan: dict, fake: FakeMixxx, clock: VirtualClock, *, stems_load: bool = True, on_load=None) -> dict:
        def load(mixxx, deck, path, cue_fraction=0.1, cue_seconds=None, expected_bpm=None, **_):
            self.loaded[deck] = path
            self.expected_bpm[deck] = expected_bpm
            mixxx.decks[f"[Channel{deck}]"].position = float(cue_seconds or 0.0)
            mixxx.decks[f"[Channel{deck}]"].values["stem_count"] = 4.0 if stems_load and path.endswith(".stem.mp4") else 0.0
            if on_load:
                on_load(deck)

        with mock.patch("hands.run_mix_plan.load_deck", load), \
                mock.patch("hands.run_mix_plan.reset_instrument", lambda m: None), \
                mock.patch("hands.run_mix_plan.time.monotonic", clock), \
                mock.patch("hands.audition_transition.running_mix_processes", lambda **k: []), \
                mock.patch("hands.audition_transition.playing_decks", lambda m: []):
            return stem_layer.run_layer(plan, port=1, control_factory=lambda **k: fake,
                                        clock=clock, sleep=clock.sleep)

    def test_each_deck_plays_the_stem_file_with_its_own_mask_then_gets_its_stems_back(self) -> None:
        plan = self._plan(self.vocal_part, self.bed_part)
        clock = VirtualClock()
        fake = StoppingMixxx(clock)
        fake.decks["[Channel2]"].duration = 300.0
        fake.master[("[Channel1_Stem2]", "mute")] = 1.0          # how the DJ had left deck 1's bass
        fake.master[("[Channel1_Stem2]", "volume")] = 0.5
        report = self._run(plan, fake, clock)
        self.assertEqual(self.loaded, {1: self.record["stem_file"], 2: self.record["stem_file"]})
        self.assertIsNone(self.expected_bpm[1])                # Mixxx has no BPM under the stem file's name
        mutes = [(at, group, value) for at, group, key, value in fake.writes if key == "mute"]
        first_play = min(at for at, group, key, value in fake.writes if key == "play" and value)
        before = {group: value for at, group, value in mutes if at <= first_play}
        self.assertEqual(before, {"[Channel1_Stem1]": 0, "[Channel1_Stem2]": 0, "[Channel1_Stem3]": 0,
                                  "[Channel1_Stem4]": 1,        # the instrumental deck: its singer is muted
                                  "[Channel2_Stem1]": 1, "[Channel2_Stem2]": 1, "[Channel2_Stem3]": 1,
                                  "[Channel2_Stem4]": 0})       # the vocal deck: only the voice sounds
        after = {(group, key): value for at, group, key, value in fake.writes if "_Stem" in group}
        self.assertEqual((after[("[Channel1_Stem2]", "mute")], after[("[Channel1_Stem2]", "volume")]), (1.0, 0.5))
        self.assertEqual({after[(f"[Channel2_Stem{lane}]", "mute")] for lane in (1, 2, 3, 4)}, {0.0})   # as they were
        self.assertLess(report["held_snares_within"], 30.0)    # the follower still holds the snares

    def test_stale_or_unloadable_stems_refuse_before_anything_sounds(self) -> None:
        import os

        plan = self._plan(self.vocal_part, BED_ID)
        clock = VirtualClock()
        fake = StoppingMixxx(clock)
        with self.assertRaises(stem_layer.LayerRefused) as raised:              # the deck shows no stems
            self._run(plan, fake, clock, stems_load=False)
        self.assertEqual(raised.exception.code, "stems_not_loaded")
        self.assertFalse(any(key == "play" and value for _, _, key, value in fake.writes))   # the whole song never sounded

        # The song's file changes after loading, just before play: nothing starts, and the decks are cleaned up.
        fake = StoppingMixxx(clock)
        with self.assertRaises(stem_layer.LayerRefused) as raised:
            self._run(plan, fake, clock, on_load=lambda deck: os.utime(self.source, ns=(1, 1)) if deck == 2 else None)
        self.assertEqual(raised.exception.code, "stale_stems")
        self.assertIn("Make stems", str(raised.exception))
        self.assertFalse(any(key == "play" and value for _, _, key, value in fake.writes))
        self.assertEqual({v for _, group, key, v in fake.writes if group == "[Channel2_Stem1]" and key == "mute"}, {1, 0.0})

        # Stale before Mixxx is even reached: no connection is made.
        with self.assertRaises(stem_layer.LayerRefused):
            stem_layer.run_layer(plan, port=1, control_factory=lambda **k: self.fail("Mixxx was contacted"))
        bad = {**plan, "vocal": {**plan["vocal"], "stem_mask": {"drums": True, "bass": False, "other": False, "vocals": True}}}
        with self.assertRaises(stem_layer.LayerRefused):                        # a mask that disagrees with the role
            stem_layer.run_layer(bad, port=1, dry_run=True)

    def test_an_ordinary_pair_never_touches_stem_controls(self) -> None:
        plan = _plan(self.index)
        clock = VirtualClock()
        fake = StoppingMixxx(clock)
        self._run(plan, fake, clock)
        self.assertEqual(self.loaded, {1: BED_ID, 2: VOCAL_ID})
        self.assertEqual([write for write in fake.writes if "_Stem" in write[1]], [])


class SeparatedCrateAndApiTests(_RealSongs):
    def _app(self):
        from brain.playlist_editor import PlaylistApp

        app = object.__new__(PlaylistApp)
        app.mix_run_thread = None
        app.mix_state = {"running": 0, "mixxx_control_port": 9995}
        app.control_port_override = None
        app.audition = mock.Mock(is_playing=lambda: False)
        app.stem_layer = mock.Mock(status=lambda: {"playing": True, "dry_run": False})    # a layer is playing
        app.registry_path, app.legacy_index = "/nonexistent/registry.json", self.index
        app.by_id = {}
        app._stem_rows, app._stem_rows_at = None, 0.0
        return app

    def test_a_separated_song_adds_a_vocal_row_and_an_instrumental_row(self) -> None:
        self.assertFalse(any(row.get("separated") for row in stem_crate.scan(self.index, mixxx_db=NO_MIXXX)))
        record = self._make()
        vocal_part, bed_part = self._ids(record)
        rows = stem_crate.scan(self.index, mixxx_db=NO_MIXXX)
        made = {row["track_id"]: row for row in rows if row.get("separated")}
        self.assertEqual(set(made), {vocal_part, bed_part})
        vocal, bed = made[vocal_part], made[bed_part]
        self.assertEqual((vocal["kind"], vocal["separated_role"], vocal["kind_source"], vocal["role_label"]),
                         ("vocals_only", "vocal", "separated", "separated vocal"))
        self.assertEqual((bed["kind"], bed["separated_role"], bed["role_label"]),
                         ("instrumental_only", "instrumental", "separated instrumental"))
        for row in (vocal, bed):
            self.assertEqual((row["source_track_id"], row["stem_file"], row["source_offset_seconds"]),
                             (self.source, record["stem_file"], 0))
            self.assertEqual((row["title"], row["artist"], row["bpm"], row["key"]), ("Careless Whisper", "Wham!", 77.0, "Dm"))
            self.assertEqual((row["source_fingerprint"], row["cache_key"], row["separation_model"], row["timing_source"]),
                             (record["source_fingerprint"], record["key"], "htdemucs", "source_song"))
        self.assertEqual((vocal["part_loudness_db"], bed["part_loudness_db"]), (-18.0, -16.0))
        self.assertEqual(vocal["stem_mask"], {"drums": False, "bass": False, "other": False, "vocals": True})
        listed = stem_crate.list_stems(rows=rows, search="careless")
        self.assertIn(vocal_part, [row["track_id"] for row in listed["vocals_only"]])
        self.assertIn(bed_part, [row["track_id"] for row in listed["instrumental_only"]])
        studio = [row for row in rows if row["track_id"] in (VOCAL_ID, BED_ID)]
        self.assertEqual([row["separated"] for row in studio], [False, False])  # studio parts stay told apart
        beds = stem_crate.suggest_beds(vocal, rows)
        own = next(row for row in beds if row["track_id"] == bed_part)
        self.assertTrue(own["same_song"])                                       # legal, not preferred
        with self.assertRaises(ValueError):                                     # a part has no type of its own
            stem_crate.set_track_kind(vocal_part, "full_mix", self.index)
        with closing(library_index.connect(self.index)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM tracks WHERE track_id LIKE 'separated:%'").fetchone()[0], 0)

    def test_routes_find_full_songs_and_make_stems_even_while_a_layer_plays(self) -> None:
        import threading

        from brain import api_router
        from brain.api import api_stems

        api_router.clear()
        for pattern, methods, handler in api_stems.ROUTES:
            api_router.register(pattern, methods, handler)
        self.assertIs(api_router.route("GET", "/api/stems/sources")[0], api_stems.sources)
        self.assertIs(api_router.route("POST", "/api/stems/separate")[0], api_stems.separate)
        api_router.clear()
        app = self._app()
        found, _ = api_stems.sources(app, {}, "GET", {}, {"q": ["careless wham"]})
        self.assertEqual([(row["track_id"], row["has_stems"], row["stale"], row["status"]) for row in found["sources"]],
                         [(self.source, False, False, "missing")])              # not the instrumental
        self.assertEqual(api_stems.separate(app, {}, "GET", {}, {})[0]["phase"], "idle")
        for bad in ({}, {"track_id": ""}, {"track_id": 3}):
            with self.assertRaises(api_stems.ApiError) as raised:
                api_stems.separate(app, {}, "POST", bad, {})
            self.assertEqual(raised.exception.status, 400)
        with self.assertRaises(api_stems.ApiError) as raised:
            api_stems.separate(app, {}, "POST", {"track_id": "/not/in/the/library.mp3"}, {})
        self.assertEqual(raised.exception.status, 404)
        with self.assertRaises(api_stems.ApiError) as raised:                   # an acapella already is a part
            api_stems.separate(app, {}, "POST", {"track_id": VOCAL_ID}, {})
        self.assertEqual(raised.exception.status, 400)
        gate = threading.Event()
        with mock.patch("brain.stem_separation.subprocess.Popen", _FakeWorker(gate=gate)), \
                mock.patch("brain.stem_separation._finish", _finish):
            started, _ = api_stems.separate(app, {}, "POST", {"track_id": self.source}, {})   # a layer playing is no refusal
            self.assertEqual((started["running"], started["track_id"]), (True, self.source))
            with self.assertRaises(api_stems.ApiError) as raised:               # one job at a time
                api_stems.separate(app, {}, "POST", {"track_id": "/m/another full song.mp3"}, {})
            self.assertEqual((raised.exception.status, raised.exception.payload["error"]), (409, "separation_busy"))
            gate.set()
            self.ss.wait(5)
        status, _ = api_stems.separate(app, {}, "GET", {}, {})
        self.assertEqual((status["running"], status["completed"], status["error"]), (False, True, None))
        rows = app.stem_rows()                                                  # the lists re-read by themselves
        self.assertEqual(sorted(row["separated_role"] for row in rows if row.get("separated")), ["instrumental", "vocal"])

    def test_the_page_is_pointed_at_make_stems_and_labels_follow_the_song(self) -> None:
        from brain.api import api_stems

        record = self._make()
        vocal_part, bed_part = self._ids(record)
        app = self._app()
        error = ("Careless Whisper is a full song and its vocal has not been separated yet: use Make stems on the "
                 "Stems page for it first, then choose its separated vocal")
        app.stem_layer = mock.Mock(status=lambda: {"playing": False, "phase": "failed", "error": error})
        status, _ = api_stems.layer(app, {}, "GET", {}, {})
        self.assertEqual((status["needs_stems"], status["stems_action"]), (True, "/api/stems/separate"))
        self.assertIn("Make stems", status["error"])
        self.assertNotIn("--", status["error"])
        self.assertNotIn("analyze_action", status)
        app.stem_layer = mock.Mock()
        api_stems.layer(app, {}, "POST", {"vocal_id": vocal_part, "bed_id": BED_ID, "dry_run": True}, {})
        kwargs = app.stem_layer.start.call_args.kwargs
        self.assertEqual((kwargs["vocal_id"], kwargs["bed_id"]), (vocal_part, BED_ID))   # the part's own id travels
        self.assertTrue(kwargs["info"]["vocal_label"].endswith("(separated vocal)"))
        tracks, lyric_ids = app.stem_analysis_targets(vocal_part, bed_part)     # a part is analyzed as its song
        self.assertEqual([track["track_id"] for track in tracks], [self.source])
        self.assertEqual(lyric_ids, {self.source})
        beds = app.stem_beds(vocal_part)
        self.assertEqual((beds["vocal"]["kind"], beds["vocal"]["separated"]), ("vocals_only", True))
        with self.assertRaises(api_stems.ApiError) as raised:
            api_stems.set_kind(app, {}, "POST", {"track_id": vocal_part, "kind": "full_mix"}, {})
        self.assertEqual(raised.exception.status, 400)


class _RemixFixture(unittest.TestCase):
    """Ernest, 2026-11-29: "As a user if I like something I'd like to save it ... just the .json or
    whatever needed for mixxx to replay it, with the options i chose." Two real (tiny) track files,
    a library that knows them, and an empty remixes folder."""

    def setUp(self) -> None:
        from brain import stem_remixes

        self.sr = stem_remixes
        self.folder = Path(tempfile.mkdtemp()).resolve()
        (self.folder / "music").mkdir()
        self.vocal = str(self.folder / "music" / "04 Criminology (Acappella).mp3")
        self.bed = str(self.folder / "music" / "03 99 Problems (Instrumental).mp3")
        for path in (self.vocal, self.bed):
            Path(path).write_bytes(b"audio")
        self.index = _index_with([
            {"track_id": self.vocal, "title": "Criminology (Acappella)", "artist": "Raekwon", "bpm": 98.0},
            {"track_id": self.bed, "title": "99 Problems (The Prodigy Remix - Instrumental)", "artist": "Jay-Z", "bpm": 100.0},
        ])
        self.root = self.folder / "remixes"

    def _plan(self, **kwargs) -> dict:
        vp = 60 / 79.0
        rms = [-80.0] * 400 + [-12.0] * 3000 + [-80.0] * 200

        def measure(kind, path, **kw):
            if kind == "vocal":
                return {"first_seconds": 20.0, "last_seconds": 170.0, "rms_db_50ms": rms, "loudness_db": -20.0,
                        "duration_seconds": 180.0, "real_bpm": 79.0, "drift_ms": 10.0,
                        "beats": list(np.arange(0.1, 180.0, vp)), "snare_parity": 1, "backbeat": "measured_via_full_mix"}
            return {"beats": _bed_beats(), "snare_parity": 0, "bpm": 77.0, "drift_ms": 0.0, "snare_confidence": 0.6,
                    "loudness_db": -18.0, "duration_seconds": 300.0}

        return slp.plan_layer(self.vocal, self.bed, index_path=self.index, mixxx_db=NO_MIXXX, measure=measure, **kwargs)

    def _succeeded(self, mode: str = "live", **kwargs) -> dict:
        return {**self._plan(**kwargs), "result": {"status": "succeeded", "mode": mode}}


class StemRemixStoreTests(_RemixFixture):
    def test_a_saved_remix_keeps_the_tracks_the_choices_the_heard_level_and_the_whole_plan(self) -> None:
        import json

        sr = self.sr
        plan = self._succeeded(lead_bars=4, count_shift_beats=2, ending="play_out", tempo_mode="match_instrumental",
                               vocal_from_seconds=30.0)
        self.assertEqual(sr.default_name(plan), "Criminology over 99 Problems")
        record = sr.save(sr.default_name(plan), plan, root=self.root)
        path = Path(record["path"])
        self.assertEqual((path.parent, path.name), (self.root, "criminology-over-99-problems.json"))
        stored = json.loads(path.read_text())                                  # readable by hand
        self.assertEqual((stored["kind"], stored["name"], stored["remix_id"]),
                         ("stem_remix", "Criminology over 99 Problems", "criminology-over-99-problems"))
        self.assertEqual((stored["vocal"]["track_id"], stored["instrumental"]["track_id"]), (self.vocal, self.bed))
        self.assertEqual((stored["vocal_start_seconds"], stored["instrumental_only_bars"], stored["count_shift_beats"],
                          stored["ending"], stored["tempo_mode"], stored["saved_from"]),
                         (30.0, 4, 2, "play_out", "match_instrumental", "live"))
        # No level was set: the calculated one that was heard is kept as its number.
        self.assertEqual((stored["vocal_level_db"], stored["vocal_level_source"]),
                         (plan["resolved_vocal_level_db"], "calculated"))
        self.assertIsInstance(stored["vocal_level_db"], float)
        expected = {key: value for key, value in plan.items() if key != "result"}
        self.assertEqual(stored["plan"], json.loads(json.dumps(expected)))      # the complete plan, unchanged
        self.assertEqual(len(stored["plan"]["bed"]["beat_map"]["beats"]), len(plan["bed"]["beat_map"]["beats"]))
        self.assertNotIn(b"RIFF", path.read_bytes())                           # decisions and timings, never audio
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["criminology-over-99-problems.json"])
        loaded = sr.load("criminology-over-99-problems", root=self.root)
        self.assertEqual(loaded["plan"], stored["plan"])
        self.assertEqual(json.loads(path.read_text()), stored)                 # loading rewrites nothing

    def test_a_name_in_use_gets_a_number_and_nothing_is_overwritten(self) -> None:
        sr = self.sr
        first = sr.save("Late Night", self._succeeded(), root=self.root)
        before = Path(first["path"]).read_bytes()
        second = sr.save("Late Night", self._succeeded(ending="play_out"), root=self.root)
        third = sr.save("late night", self._succeeded(), root=self.root)
        self.assertEqual([r["name"] for r in (first, second, third)], ["Late Night", "Late Night 2", "late night 3"])
        self.assertEqual([r["remix_id"] for r in (first, second, third)], ["late-night", "late-night-2", "late-night-3"])
        self.assertEqual(Path(first["path"]).read_bytes(), before)
        self.assertEqual(len(list(self.root.glob("*.json"))), 3)
        self.assertEqual(list(self.root.glob("*.partial")), [])

    def test_only_a_layer_that_succeeded_can_be_saved(self) -> None:
        sr = self.sr
        plan = self._plan()
        for bad in (plan, {**plan, "result": {"status": "failed"}}, {**plan, "result": {"status": "refused"}},
                    {"result": {"status": "succeeded"}}, {**self._succeeded(), "resolved_vocal_level_db": None},
                    {**self._succeeded(), "bed": {"track_id": self.bed}}):
            with self.assertRaises(ValueError):
                sr.save("Nope", bad, root=self.root)
        for blank in ("", "   ", None, 7):
            with self.assertRaises(ValueError):
                sr.save(blank, self._succeeded(), root=self.root)
        self.assertFalse(self.root.exists() and list(self.root.iterdir()))

    def test_list_is_newest_first_and_remove_takes_only_the_chosen_file(self) -> None:
        sr = self.sr
        with mock.patch("brain.stem_remixes._now", side_effect=["2026-11-29T10:00:00-08:00", "2026-11-29T11:00:00-08:00",
                                                                "2026-11-29T09:00:00-08:00"]):
            for name in ("Middle", "Newest", "Oldest"):
                sr.save(name, self._succeeded(), root=self.root)
        (self.root / "notes.json").write_text('{"kind": "something else"}')    # another file is never listed or touched
        listed = sr.list_remixes(root=self.root)
        self.assertEqual([r["name"] for r in listed], ["Newest", "Middle", "Oldest"])
        self.assertTrue(all("plan" not in r for r in listed))
        sr.remove("middle", root=self.root)
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["newest.json", "notes.json", "oldest.json"])
        self.assertTrue(Path(self.vocal).is_file() and Path(self.bed).is_file())   # the songs are not touched
        with self.assertRaises(KeyError):
            sr.remove("middle", root=self.root)
        with self.assertRaises(KeyError):
            sr.load("never-saved", root=self.root)
        with self.assertRaises(ValueError):                                    # not a saved remix: not deleted
            sr.remove("notes", root=self.root)
        for outside in ("../library", "a/b", "", "UPPER", ".hidden", None):
            with self.assertRaises(ValueError):
                sr.load(outside, root=self.root)
            with self.assertRaises(ValueError):
                sr.remove(outside, root=self.root)

    def test_replay_is_checked_against_the_files_as_they_are_now(self) -> None:
        import os

        from brain import stem_separation as ss

        sr = self.sr
        record = sr.save("Kept", self._succeeded(), root=self.root)
        self.assertEqual(sr.validate_replay(record)["ok"], True)
        self.assertEqual(sr.validate_replay(record)["plan"], record["plan"])
        Path(self.bed).unlink()
        check = sr.validate_replay(record)
        self.assertEqual((check["ok"], len(check["errors"])), (False, 1))
        self.assertIn("instrumental", check["errors"][0])
        self.assertIn("no longer at its place", check["errors"][0])
        self.assertEqual(sr.validate_replay({**record, "plan": {"kind": "other"}})["ok"], False)
        # A separated part must still match its song.
        song = str(self.folder / "music" / "08 Careless Whisper.mp3")
        Path(song).write_bytes(b"the original song")
        Path(self.bed).write_bytes(b"audio")
        stems = self.folder / "stems"
        made = ss.separate(song, title="Careless Whisper", artist="Wham!", root=stems, popen=_FakeWorker(), finish=_finish)
        side = {"separated": True, "separated_role": "instrumental", "source_track_id": song, "label": "Wham! — Careless Whisper",
                "stem_file": made["stem_file"], "source_fingerprint": made["source_fingerprint"], "cache_key": made["key"],
                "stem_mask": ss.stem_mask("instrumental"), "track_id": ss.synthetic_id(song, "instrumental", made["key"]),
                "beat_map": record["plan"]["bed"]["beat_map"]}
        separated = {**record, "plan": {**record["plan"], "bed": {**record["plan"]["bed"], **side}}}
        self.assertEqual(sr.validate_replay(separated, stems_root=stems)["ok"], True)
        os.utime(song, ns=(1, 1))                                              # the song's file changed
        stale = sr.validate_replay(separated, stems_root=stems)
        self.assertEqual(stale["ok"], False)
        self.assertIn("Make stems", stale["errors"][0])


class _PlanningChild:
    """Stands in for the layer child process: writes the plan it was asked to save, then ends."""

    def __init__(self, plan: dict | None, *, returncode: int = 0, lines: tuple[str, ...] = ()) -> None:
        self.plan, self.returncode, self.lines, self.commands = plan, returncode, lines, []

    def __call__(self, command, **kwargs):
        import json

        self.commands.append(list(command))
        if self.plan is not None and "--save-plan" in command:
            Path(command[command.index("--save-plan") + 1]).write_text(json.dumps(self.plan))
        proc = mock.Mock()
        proc.stdout = iter([line + "\n" for line in self.lines])
        proc.wait.return_value = self.returncode
        proc.poll.return_value = self.returncode
        proc.returncode = self.returncode
        return proc


def _settle(session) -> dict:
    for _ in range(200):
        status = session.status()
        if not status.get("playing"):
            return status
        time.sleep(0.01)
    raise AssertionError("the layer session never finished")


class SavedRemixReplayTests(_RemixFixture):
    def _saved(self, **kwargs) -> dict:
        return self.sr.save("Kept", self._succeeded(**kwargs), root=self.root)

    def _live(self, path, fake, clock, **kwargs):
        def load(mixxx, deck, track, cue_fraction=0.1, cue_seconds=None, expected_bpm=None, **_):
            mixxx.decks[f"[Channel{deck}]"].position = float(cue_seconds or 0.0)

        with mock.patch("hands.run_mix_plan.load_deck", load), \
                mock.patch("hands.run_mix_plan.reset_instrument", lambda m: None), \
                mock.patch("hands.run_mix_plan.time.monotonic", clock), \
                mock.patch("hands.audition_transition.running_mix_processes", lambda **k: []), \
                mock.patch("hands.audition_transition.playing_decks", lambda m: []):
            return stem_layer.run_saved_remix(Path(path), port=1, control_factory=lambda **k: fake,
                                              clock=clock, sleep=clock.sleep, **kwargs)

    def test_replay_plays_the_stored_plan_without_planning_or_measuring_again(self) -> None:
        record = self._saved(tempo_mode="match_instrumental", ending="play_out")
        before = Path(record["path"]).read_bytes()
        forbidden = mock.Mock(side_effect=AssertionError("a saved remix must not be planned or measured again"))
        seen = {}

        def spy(plan, **kwargs):
            seen["plan"], seen["kwargs"] = plan, kwargs
            plan["levels"]["vocal_pregain"] = 0.0             # a runner that scribbles on its input
            return {"plan": plan, "held_snares_within": 3.0}

        with mock.patch("brain.stem_layer_plan.plan_layer", forbidden), \
                mock.patch("brain.stem_layer_plan.measure_vocal", forbidden), \
                mock.patch("brain.stem_layer_plan.measure_drums", forbidden), \
                mock.patch("brain.stem_layer_plan.find_siblings", forbidden), \
                mock.patch("brain.stem_separation.separate", forbidden), \
                mock.patch("hands.stem_layer.run_layer", spy):
            report = stem_layer.run_saved_remix(Path(record["path"]), port=7, dry_run=True, take_over=True,
                                                control_factory="factory", clock="clock", sleep="sleep", ps_output="ps")
        self.assertEqual(seen["kwargs"], {"port": 7, "dry_run": True, "take_over": True, "control_factory": "factory",
                                          "clock": "clock", "sleep": "sleep", "ps_output": "ps"})
        self.assertEqual({**seen["plan"], "levels": record["plan"]["levels"]}, record["plan"])   # the stored plan itself
        self.assertEqual((report["saved_remix"], report["saved_remix_path"], report["remix_id"], report["held_snares_within"]),
                         (True, record["path"], "kept", 3.0))
        self.assertEqual(Path(record["path"]).read_bytes(), before)             # the saved file is never rewritten
        self.assertEqual(self.sr.load("kept", root=self.root)["plan"], record["plan"])

    def test_a_saved_remix_plays_live_and_holds_the_snares(self) -> None:
        record = self._saved()
        clock = VirtualClock()
        fake = StoppingMixxx(clock)
        report = self._live(record["path"], fake, clock)
        self.assertTrue(any(key == "play" and value for _, _, key, value in fake.writes))
        self.assertLess(report["held_snares_within"], 30.0)
        self.assertEqual(report["resolved_vocal_level_db"], record["vocal_level_db"])       # the level that was saved
        self.assertTrue(report["saved_remix"])

    def test_a_missing_track_refuses_before_mixxx_is_touched(self) -> None:
        record = self._saved()
        Path(self.vocal).unlink()
        before = Path(record["path"]).read_bytes()
        with self.assertRaises(stem_layer.SavedRemixRefused) as raised:
            stem_layer.run_saved_remix(Path(record["path"]), port=1,
                                       control_factory=lambda **k: self.fail("Mixxx was contacted"))
        self.assertEqual(raised.exception.code, "saved_remix")
        self.assertIn("vocal", str(raised.exception))
        self.assertIn("no longer at its place", str(raised.exception))
        with self.assertRaises(stem_layer.SavedRemixRefused):
            stem_layer.run_saved_remix(Path(record["path"]), dry_run=True)       # a dry run is checked the same way
        with self.assertRaises(stem_layer.SavedRemixRefused):
            stem_layer.run_saved_remix(self.root / "gone.json", dry_run=True)
        (self.root / "junk.json").write_text("not json")
        with self.assertRaises(stem_layer.SavedRemixRefused):
            stem_layer.run_saved_remix(self.root / "junk.json", dry_run=True)
        self.assertEqual(Path(record["path"]).read_bytes(), before)

    def test_command_line_replays_a_file_and_refuses_to_alter_it(self) -> None:
        import contextlib
        import io

        record = self._saved()
        out = io.StringIO()
        with contextlib.redirect_stdout(out), mock.patch("brain.stem_layer_plan.plan_layer",
                                                         side_effect=AssertionError("re-planned")):
            code = stem_layer.main(["--saved-remix", record["path"], "--dry-run"])
        self.assertEqual(code, 0)
        self.assertIn("saved remix:  Kept", out.getvalue())
        self.assertIn("dry-run: no Mixxx connection", out.getvalue())
        self.assertNotIn("[layer] error", out.getvalue())
        for extra in (["--vocal", self.vocal], ["--ending=play_out"], ["--save-plan", str(self.root / "x.json")],
                      ["--vocal-level-db=-4"], ["--count-shift", "0"]):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                stem_layer.main(["--saved-remix", record["path"], "--dry-run", *extra])
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            stem_layer.main(["--dry-run"])                                      # neither a pair nor a saved remix
        Path(self.bed).unlink()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = stem_layer.main(["--saved-remix", record["path"]])
        self.assertEqual(code, 2)
        self.assertIn("[layer] refused (saved_remix):", out.getvalue())
        self.assertNotIn("Traceback", out.getvalue())

    def test_only_an_ordinary_layer_that_ended_well_becomes_saveable(self) -> None:
        plan = self._plan()
        child = _PlanningChild(plan, lines=("[layer] phase: finished",))
        session = stem_layer.StemLayerSession(popen=child, python="py")
        self.assertIsNone(session.saveable())
        session.start(vocal_id=self.vocal, bed_id=self.bed, port=9, options={"dry_run": True})
        status = _settle(session)
        self.assertIn("--save-plan", child.commands[0])                         # the child hands back its own plan
        self.assertEqual((status["saveable"], status["default_remix_name"], status["saved_remix"]),
                         (True, "Criminology over 99 Problems", False))
        kept = session.saveable()
        self.assertEqual((kept["result"]["status"], kept["result"]["mode"]), ("succeeded", "dry_run"))
        self.assertEqual({k: v for k, v in kept.items() if k != "result"}, json_round_trip(plan))
        kept["vocal"]["track_id"] = "changed"                                   # a copy: the session's own is safe
        self.assertEqual(session.saveable()["vocal"]["track_id"], self.vocal)
        self.assertFalse(Path(child.commands[0][child.commands[0].index("--save-plan") + 1]).exists())

        # A failed attempt has nothing to save, and does not bring the older success back.
        failed = _PlanningChild(plan, returncode=1, lines=("[layer] error: the vocal's tempo is unknown",))
        session._popen = failed
        session.start(vocal_id=self.vocal, bed_id=self.bed, port=9, options={"dry_run": True})
        self.assertEqual((_settle(session)["saveable"], session.saveable()), (False, None))
        refused = _PlanningChild(plan, returncode=2, lines=("[layer] refused (decks_playing): deck 1 is playing",))
        session._popen = refused
        session.start(vocal_id=self.vocal, bed_id=self.bed, port=9, options={})
        self.assertEqual((_settle(session)["saveable"], session.saveable()), (False, None))

        # A live play counts only once it has ended; a replayed saved remix never does.
        live = _PlanningChild(plan, lines=("[layer] phase: finished",))
        session._popen = live
        session.start(vocal_id=self.vocal, bed_id=self.bed, port=9, options={})
        self.assertEqual(_settle(session)["saveable"], True)
        self.assertEqual(session.saveable()["result"]["mode"], "live")
        replay = _PlanningChild(plan, lines=("[layer] phase: finished",))
        session._popen = replay
        session.start(port=9, options={"dry_run": True}, saved_remix="/remixes/kept.json")
        status = _settle(session)
        self.assertEqual(replay.commands[0], ["py", "-u", "-m", "hands.stem_layer", "--saved-remix", "/remixes/kept.json",
                                              "--port", "9", "--dry-run"])    # no planning argument, no --save-plan
        self.assertEqual((status["saveable"], status["saved_remix"], status["saved_remix_path"], session.saveable()),
                         (False, True, "/remixes/kept.json", None))
        session.clear_saveable()
        self.assertIsNone(session.saveable())


def json_round_trip(value):
    import json

    return json.loads(json.dumps(value))


class SavedRemixApiTests(_RemixFixture):
    def setUp(self) -> None:
        super().setUp()
        self._root = mock.patch("brain.stem_remixes.remixes_root", lambda root=None: Path(root) if root else self.root)
        self._root.start()
        self.addCleanup(self._root.stop)

    def _app(self, saveable: dict | None = None):
        from brain.playlist_editor import PlaylistApp

        app = object.__new__(PlaylistApp)
        app.mix_run_thread, app.mix_state = None, {"running": 0, "mixxx_control_port": 9995}
        app.control_port_override = None
        app.audition = mock.Mock(is_playing=lambda: False)
        app.stem_layer = mock.Mock()
        app.stem_layer.saveable.return_value = saveable
        app.stem_layer.start.return_value = {"playing": True, "phase": "planning", "saved_remix": True}
        app.by_id = {}
        app.registry_path, app.legacy_index = "/nonexistent/registry.json", self.index
        return app

    def test_routes_and_strict_actions(self) -> None:
        from brain import api_router
        from brain.api import api_stems

        api_router.clear()
        for pattern, methods, handler in api_stems.ROUTES:
            api_router.register(pattern, methods, handler)
        for method in ("GET", "POST"):
            self.assertIs(api_router.route(method, "/api/stems/remixes")[0], api_stems.remixes)
        api_router.clear()
        app = self._app(self._succeeded())
        self.assertEqual(api_stems.remixes(app, {}, "GET", {}, {}), ({"remixes": []}, 200))
        bad = [None, [], {}, {"action": "copy"}, {"action": 3}, {"action": "save"}, {"action": "save", "name": " "},
               {"action": "save", "name": None}, {"action": "save", "name": True}, {"action": "save", "name": ["x"]},
               {"action": "save", "name": "Mine", "plan": {}}, {"action": "save", "name": "Mine", "path": "/x"},
               {"action": "save", "name": "Mine", "vocal_level_db": -4}, {"action": "load"},
               {"action": "load", "remix_id": 7}, {"action": "plan", "remix_id": "kept", "play_now": True},
               {"action": "play", "remix_id": "kept"}, {"action": "play", "remix_id": "kept", "play_now": False},
               {"action": "play", "remix_id": "kept", "play_now": "true"}, {"action": "play", "remix_id": "kept", "play_now": 1},
               {"action": "remove", "remix_id": "kept"}, {"action": "remove", "remix_id": "kept", "confirm": "yes"},
               {"action": "remove", "remix_id": "kept", "confirm": True, "all": True}]
        for body in bad:
            with self.assertRaises(api_stems.ApiError) as raised:
                api_stems.remixes(app, {}, "POST", body, {})
            self.assertEqual(raised.exception.status, 400, body)
        app.stem_layer.saveable.assert_not_called()                             # refused before anything is read
        app.stem_layer.start.assert_not_called()
        self.assertFalse(self.root.exists())

    def test_save_keeps_the_servers_own_plan_and_lists_it_without_the_plan_or_full_paths(self) -> None:
        from brain.api import api_stems

        nothing = self._app(None)
        with self.assertRaises(api_stems.ApiError) as raised:                   # nothing planned or played yet
            api_stems.remixes(nothing, {}, "POST", {"action": "save", "name": "Mine"}, {})
        self.assertEqual(raised.exception.status, 400)
        self.assertIn("nothing to save yet", str(raised.exception))
        damaged = self._app({**self._succeeded(), "resolved_vocal_level_db": float("nan")})
        with self.assertRaises(api_stems.ApiError) as raised:
            api_stems.remixes(damaged, {}, "POST", {"action": "save", "name": "Mine"}, {})
        self.assertEqual(raised.exception.status, 400)
        damaged.stem_layer.clear_saveable.assert_called()                       # a damaged copy is dropped
        app = self._app(self._succeeded(tempo_mode="match_instrumental"))
        saved, _ = api_stems.remixes(app, {}, "POST", {"action": "save", "name": "Criminology over 99 Problems"}, {})
        again, _ = api_stems.remixes(app, {}, "POST", {"action": "save", "name": "Criminology over 99 Problems"}, {})
        self.assertEqual((saved["saved"]["remix_id"], again["saved"]["name"], again["saved"]["remix_id"]),
                         ("criminology-over-99-problems", "Criminology over 99 Problems 2", "criminology-over-99-problems-2"))
        self.assertEqual(saved["saved"]["path"], "criminology-over-99-problems.json")
        self.assertNotIn("plan", saved["saved"])
        app.stem_layer.start.assert_not_called()                                # saving plays nothing
        listed, _ = api_stems.remixes(app, {}, "GET", {}, {})
        self.assertEqual(len(listed["remixes"]), 2)
        for row in listed["remixes"]:
            self.assertNotIn("plan", row)
            self.assertNotIn("/", row["path"])
            self.assertEqual(row["tempo_mode"], "match_instrumental")
        loaded, _ = api_stems.remixes(app, {}, "POST", {"action": "load", "remix_id": saved["saved"]["remix_id"]}, {})
        remix = loaded["remix"]
        self.assertEqual((remix["vocal"]["track_id"], remix["instrumental"]["track_id"], remix["instrumental_only_bars"],
                          remix["count_shift_beats"], remix["ending"], remix["tempo_mode"]),
                         (self.vocal, self.bed, 8, 0, "fade_after_vocal", "match_instrumental"))
        self.assertIsInstance(remix["vocal_level_db"], float)
        self.assertEqual(remix["plan"]["kind"], "vocal_over_instrumental")
        app.stem_layer.clear_saveable.assert_not_called()                       # loading changes nothing saveable
        with self.assertRaises(api_stems.ApiError):                             # even a refused new attempt clears it
            api_stems.layer(app, {}, "POST", {"vocal_id": self.vocal, "bed_id": self.bed, "ending": "nope"}, {})
        app.stem_layer.clear_saveable.assert_called()

    def test_plan_play_and_remove_a_saved_remix(self) -> None:
        from brain.api import api_stems

        app = self._app(self._succeeded())
        saved, _ = api_stems.remixes(app, {}, "POST", {"action": "save", "name": "Kept"}, {})
        path = str(self.root / "kept.json")
        api_stems.remixes(app, {}, "POST", {"action": "plan", "remix_id": "kept"}, {})
        kwargs = app.stem_layer.start.call_args.kwargs
        self.assertEqual((kwargs["saved_remix"], kwargs["options"]["dry_run"], kwargs["port"]), (path, True, 9995))
        self.assertEqual((kwargs["info"]["remix_name"], kwargs["info"]["remix_id"]), ("Kept", "kept"))
        self.assertNotIn("vocal_id", kwargs)                                    # nothing to plan from: the file is the plan
        api_stems.remixes(app, {}, "POST", {"action": "play", "remix_id": "kept", "play_now": True}, {})
        self.assertEqual(app.stem_layer.start.call_args.kwargs["options"]["dry_run"], False)
        for action in ({"action": "plan", "remix_id": "gone"}, {"action": "load", "remix_id": "gone"},
                       {"action": "play", "remix_id": "gone", "play_now": True},
                       {"action": "remove", "remix_id": "gone", "confirm": True}):
            with self.assertRaises(api_stems.ApiError) as raised:
                api_stems.remixes(app, {}, "POST", action, {})
            self.assertEqual(raised.exception.status, 404, action)
        app.mix_state["running"] = 1                                            # a full mix is playing
        with self.assertRaises(api_stems.ApiError) as raised:
            api_stems.remixes(app, {}, "POST", {"action": "play", "remix_id": "kept", "play_now": True}, {})
        self.assertEqual(raised.exception.status, 409)
        app.mix_state["running"] = 0
        starts = app.stem_layer.start.call_count
        Path(self.bed).unlink()                                                 # the instrumental's file is gone
        for action in ({"action": "plan", "remix_id": "kept"}, {"action": "play", "remix_id": "kept", "play_now": True}):
            with self.assertRaises(api_stems.ApiError) as raised:
                api_stems.remixes(app, {}, "POST", action, {})
            self.assertEqual(raised.exception.status, 422)
            self.assertIn("no longer at its place", str(raised.exception))
        self.assertEqual(app.stem_layer.start.call_count, starts)               # refused before any process or Mixxx
        Path(self.root / "other.json").write_text((self.root / "kept.json").read_text().replace('"kept"', '"other"'))
        removed, _ = api_stems.remixes(app, {}, "POST", {"action": "remove", "remix_id": "kept", "confirm": True}, {})
        self.assertEqual(removed, {"removed": "kept"})
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["other.json"])
        self.assertTrue(Path(self.vocal).is_file())


class TempoTests(unittest.TestCase):
    def test_whole_file_tempo_is_precise_enough_for_a_long_layer(self) -> None:
        frame = slp.HOP / slp.ANALYSIS_SR
        bpm = 93.37
        seconds = 180
        times = np.arange(int(seconds / frame)) * frame
        envelope = np.zeros_like(times)
        beat = 60 / bpm
        for k in range(int(seconds / beat)):
            envelope[int(round(k * beat / frame))] += 1.0 if k % 2 else 0.6   # kick / snare
        found = slp.refine_tempo(envelope, frame_seconds=frame, coarse_bpm=93.0)
        # 0.02% over 150 s is 30 ms of drift: the guard
        self.assertLess(abs(found - bpm) / bpm, 0.0002, found)
