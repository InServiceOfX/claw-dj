"""Every Mix feel and Build mix plan follow the DJ's per-song notes."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from brain.build_mix_plan import build_plan, compose_mix_plan, track_directives
from brain.dj_formats import get_format
from brain.mix_order_brief import order_from_brief
from brain.mix_profiles import PROFILES as PROFILE_TABLE
from brain.plan_notes import carry_library_skips

PROFILES = ("dj-showcase", "club-set", "mix-to-listen")


def _rows(n: int = 6) -> list[dict]:
    return [
        {
            "track_id": f"/music/{i}.mp3",
            "artist": f"Artist{i}",
            "title": f"Title{i}",
            "bpm": 92.0 + i * 0.5,
            "key": "Am",
            "duration_seconds": 240.0,
        }
        for i in range(n)
    ]


class DjNotesRespectedTest(TestCase):
    def setUp(self) -> None:
        patcher = patch("brain.mix_order_brief._snare_confidence", return_value={})
        patcher.start()
        self.addCleanup(patcher.stop)

    def _build(self, profile: str, notes: dict[str, str]) -> dict:
        rows = _rows()
        with TemporaryDirectory() as directory:
            playlist = Path(directory) / "playlist.json"
            playlist.write_text(json.dumps(rows))
            return compose_mix_plan(
                playlist=playlist,
                profile_name=profile,
                order_engine="none",
                out=Path(directory) / "mix_plan.json",
                dj_notes_lookup=notes,
            )

    def test_ride_and_cue_notes_win_in_every_profile(self) -> None:
        notes = {"/music/3.mp3": "cue_seconds=12.5; ride_beats=40; trust_ride_beats"}
        for profile in PROFILES:
            with self.subTest(profile=profile):
                plan = self._build(profile, notes)
                bodies = [e for e in plan["events"] if e["op"] == "play_body" and e.get("track_id") == "/music/3.mp3"]
                track = next(t for t in plan["tracks"] if t["track_id"] == "/music/3.mp3")
                self.assertAlmostEqual(float(track["cue_seconds"]), 12.5, delta=0.6)
                if bodies:  # not the closing song
                    self.assertEqual(bodies[0]["beats"], 40)
                    self.assertTrue(bodies[0].get("trust_ride_beats"))

    def test_opener_and_full_track_notes_pin_the_ends(self) -> None:
        rows = _rows()
        rows[4]["dj_notes"] = "opener_style=juggle_intro"
        rows[1]["dj_notes"] = "full_track"
        ordered, notes, _ = order_from_brief(rows, "", engine="none")
        self.assertEqual(ordered[0]["track_id"], "/music/4.mp3")
        self.assertEqual(ordered[-1]["track_id"], "/music/1.mp3")
        self.assertTrue(any("opener_style" in n for n in notes))

    def test_model_review_cannot_move_a_pinned_closer(self) -> None:
        rows = _rows()
        rows[1]["dj_notes"] = "full_track"

        def ask(prompt: str) -> str:
            # Ids follow the optimized order, so t005 is the pinned closer;
            # the model tries to open with it.
            return json.dumps({"order": ["t005", "t000", "t001", "t002", "t003", "t004"], "notes": []})

        ordered, notes, _ = order_from_brief(rows, "", engine="claude-cli", ask=ask)
        self.assertEqual(ordered[-1]["track_id"], "/music/1.mp3")
        self.assertTrue(any("rejected" in n for n in notes))

    def test_listen_ride_accounts_for_a_skip_note(self) -> None:
        notes = {"/music/2.mp3": "skip_from_seconds=100; skip_to_seconds=160"}
        plain = self._build("mix-to-listen", {})
        skipped = self._build("mix-to-listen", notes)

        def beats(plan):
            return next(e["beats"] for e in plan["events"] if e["op"] == "play_body" and e.get("track_id") == "/music/2.mp3")

        # 60 s skipped at ~93 BPM ≈ 93 fewer live beats.
        self.assertLess(beats(skipped), beats(plain) - 60)


def _song(name: str, notes: str = "", *, seconds: float = 240.0, bpm: float = 92.0) -> dict:
    return {"track_id": f"/music/{name}.mp3", "artist": name, "title": name, "bpm": bpm, "key": "Am",
            "duration_seconds": seconds, "dj_notes": notes}


class SongTimePointsTest(TestCase):
    """Where a song may start, and what must play in full (Ernest, 2026-12-24)."""

    # The Firm, Executive Decision: harmony to 0:13, percussion from beat 20 of its grid.
    GRID = {"bpm": 92.1163, "first_beat_seconds": 0.5126, "snare_parity": 1, "confidence": 0.8}

    def plan(self, first: dict, second: dict, *, profile: str = "mix-to-listen", grids=None, segments=None, **options) -> dict:
        songs = [first, second, _song("last")]
        grids = {song["track_id"]: {"bpm": song["bpm"], "first_beat_seconds": 0.0, "snare_parity": 1, "confidence": 0.8}
                 for song in songs} | (grids or {})
        return build_plan(songs, count=3, seconds_per_track=40.0, affinity_lookup={}, beat_phase_lookup=grids,
                          lyric_segment_lookup=segments or {}, profile=PROFILE_TABLE[profile], **options)

    def body(self, plan: dict, name: str) -> dict:
        return next(e for e in plan["events"] if e["op"] == "play_body" and e["track_id"] == f"/music/{name}.mp3")

    def fade_seconds(self, plan: dict, name: str) -> float:
        anchor = self.body(plan, name)["phase_anchor"]
        return anchor["first_beat_seconds"] + anchor["planned_anchor_beat_index"] * 60 / anchor["grid_bpm"]

    def test_nothing_before_a_hard_start_plays_in_any_profile(self) -> None:
        for profile in PROFILES:
            for note in ("mandatory_start_seconds=13.4", "cue_seconds=0; trust_cue_seconds; mandatory_start_seconds=13.4"):
                with self.subTest(profile=profile, note=note):
                    plan = self.plan(_song("a"), _song("firm", note, bpm=92.1163), profile=profile,
                                     grids={"/music/firm.mp3": self.GRID})
                    cue = plan["tracks"][1]["cue_seconds"]
                    self.assertGreaterEqual(cue, 13.38)
                    beats = (cue - 0.5126) / (60 / 92.1163)
                    self.assertAlmostEqual(beats, round(beats), places=2)  # on a real beat of the song

    def test_a_start_after_the_limit_is_left_alone(self) -> None:
        plan = self.plan(_song("a"), _song("firm", "cue_seconds=14.8423; mandatory_start_seconds=13.4", bpm=92.1163),
                         grids={"/music/firm.mp3": self.GRID})
        self.assertAlmostEqual(plan["tracks"][1]["cue_seconds"], 14.8423, places=3)

    def test_a_hard_start_survives_a_plans_own_note(self) -> None:
        note = carry_library_skips("Beat starts at 0:14. cue_seconds=13.54; mandatory_start_seconds=13.4",
                                   "cue_seconds=0; ride_beats=64")
        self.assertEqual(track_directives({"dj_notes": note})["mandatory_start_seconds"], 13.4)
        self.assertEqual(track_directives({"dj_notes": note})["cue_seconds"], 0.0)

    def test_the_blend_out_waits_for_a_passage_to_finish(self) -> None:
        # Without the note this song leaves on its last chorus, at 2:30.
        segments = {"/music/b.mp3": [{"kind": "verse", "start": 20.0, "end": 150.0}, {"kind": "chorus", "start": 150.0, "end": 185.0},
                                     {"kind": "verse", "start": 185.0, "end": 238.0}]}
        plain = self.plan(_song("a"), _song("b"), segments=segments)
        noted = self.plan(_song("a"), _song("b", "play_through_from_seconds=185; play_through_to_seconds=210"), segments=segments)
        self.assertLess(self.fade_seconds(plain, "b"), 160)
        self.assertGreaterEqual(self.fade_seconds(noted, "b"), 210)
        self.assertEqual((self.body(noted, "b")["beats"] - self.body(plain, "b")["beats"]) % 4, 0)  # the count stays

    def test_a_highlight_mix_plays_the_passage_itself(self) -> None:
        note = "play_through_from_seconds=167.2; play_through_to_seconds=206.2"
        for profile in ("dj-showcase", "club-set"):
            with self.subTest(profile=profile):
                plan = self.plan(_song("a"), _song("paradise", note), profile=profile)
                cue = plan["tracks"][1]["cue_seconds"]
                self.assertTrue(140 < cue < 167.2, cue)
                self.assertGreaterEqual(self.fade_seconds(plan, "paradise"), 206.2)

    def test_a_ride_counted_by_ear_is_not_stretched(self) -> None:
        note = "ride_beats=40; trust_ride_beats; play_through_from_seconds=100; play_through_to_seconds=180"
        self.assertEqual(self.body(self.plan(_song("a"), _song("b", note)), "b")["beats"], 40)

    def test_a_passage_near_the_end_leaves_room_for_the_blend(self) -> None:
        plan = self.plan(_song("a"), _song("b", "play_through_from_seconds=200; play_through_to_seconds=239"))
        blend = [e for e in plan["events"] if e["op"] == "transition"][1]["transition_beats"]
        self.assertLessEqual(self.fade_seconds(plan, "b") + blend * 60 / 92.0, 240.0)

    def test_a_start_a_whole_beat_before_the_grid_keeps_the_count(self) -> None:
        # Nas, The Message: the guitar starts at 0:00 and the first grid beat is
        # almost a beat later, so 0:00 is beat -1 of its grid, not beat 0.
        grid = {"bpm": 89.2186, "first_beat_seconds": 0.6076, "snare_parity": 1, "confidence": 0.8}
        plan = self.plan(_song("a", bpm=89.2186), _song("message", "cue_seconds=0; trust_cue_seconds", bpm=89.2186),
                         grids={"/music/message.mp3": grid})
        self.assertEqual(plan["tracks"][1]["cue_seconds"], 0.0)
        # count 1 of both songs is grid beat 0, so beat -1 comes in on a count 4
        self.assertEqual(self.body(plan, "a")["phase_anchor"]["target_beat_mod4"], 3)
        leaving = self.body(plan, "message")
        blend_in = [e for e in plan["events"] if e["op"] == "transition"][0]["transition_beats"]
        self.assertEqual(leaving["phase_anchor"]["planned_anchor_beat_index"], -1 + blend_in + leaving["beats"] + 1)

    def test_a_guided_format_moves_a_pickup_start_to_the_next_count_1(self) -> None:
        # Deep Cover's bass line starts on beat 25; one song's note must not fail a whole Build.
        plan = self.plan(_song("a"), _song("cover", "cue_seconds=16.28; mandatory_start_seconds=16", bpm=95.0),
                         profile="dj-showcase", grids={"/music/cover.mp3": {"bpm": 95.0, "first_beat_seconds": 0.486,
                                                                            "snare_parity": 1, "confidence": 0.8}},
                         dj_format=get_format("hiphop-rnb-guided"))
        cue = plan["tracks"][1]["cue_seconds"]
        self.assertAlmostEqual(cue, 0.486 + 28 * 60 / 95.0, places=2)
