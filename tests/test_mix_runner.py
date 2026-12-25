import io
from contextlib import redirect_stdout
from unittest import TestCase
from unittest.mock import MagicMock, patch

from brain.plan_paths import PlanNotFound
from hands.run_mix_plan import (
    _run_events,
    _safe_body_beats,
    cue_deck,
    default_plan_path,
    load_deck,
    load_executable_plan,
    perform_juggle_brake_intro,
    perform_juggle_intro,
    perform_transition,
    ramp_bpm_target,
    reset_instrument,
    resolve_plan_argument,
    run_plan,
    set_bpm_target,
    start_at_transition,
)
from hands.transition import _phase_corrected_beat_count


class FakeMixxx:
    def __init__(self) -> None:
        self.values = {
            ("[Channel1]", "bpm"): 120.0,
            ("[Master]", "crossfader"): -1.0,
        }
        self.writes: list[tuple[str, str, float]] = []

    def get(self, group: str, key: str) -> float:
        return self.values.get((group, key), 0.0)

    def set(self, group: str, key: str, value: float) -> None:
        self.values[(group, key)] = value
        self.writes.append((group, key, value))


class MixRunnerTests(TestCase):
    def test_runtime_phase_correction_preserves_full_bar_position(self) -> None:
        # Parity-only correction would choose 111 (11 + 111 is even) but that
        # lands on beat index 2 within the bar. The planned bar position is 0,
        # so the nearest safe reduction is 109 (11 + 109 == 120).
        self.assertEqual(
            _phase_corrected_beat_count(
                112,
                first_counted_beat_index=11,
                target_beat_mod4=0,
            ),
            109,
        )

    @patch(
        "hands.run_mix_plan.wait_for_next_beat",
        side_effect=TimeoutError("deck is not playing"),
    )
    def test_dead_outgoing_anchor_continues_on_incoming_deck(self, _wait) -> None:
        mixxx = FakeMixxx()
        perform_transition(  # type: ignore[arg-type]
            mixxx,
            {
                "from_deck": 1,
                "to_deck": 2,
                "transition_beats": 32,
                "technique": "smooth_blend",
                "moves": ["sync", "crossfade"],
            },
            port=9995,
        )

        self.assertIn(("[Channel2]", "play", 1), mixxx.writes)
        self.assertIn(("[Master]", "crossfader", 1.0), mixxx.writes)
        self.assertIn(("[Channel1]", "play", 0), mixxx.writes)

    @patch("hands.run_mix_plan.wait_for_next_beat")
    @patch("hands.run_mix_plan.time.sleep")
    @patch("hands.run_mix_plan.time.monotonic", side_effect=[0.0, 0.0, 30.0, 30.0])
    def test_snare_align_jumps_incoming_one_beat_after_sync(
        self, _monotonic, _sleep, _wait_for_next_beat
    ) -> None:
        mixxx = FakeMixxx()
        mixxx.values[("[Channel1]", "bpm")] = 94.0
        mixxx.values[("[Channel1]", "play")] = 1.0
        perform_transition(
            mixxx,
            {
                "from_deck": 1,
                "to_deck": 2,
                "transition_beats": 32,
                "technique": "smooth_blend",
                "moves": ["sync", "snare_align", "crossfade"],
            },
            port=9995,
        )
        sync_at = mixxx.writes.index(("[Channel2]", "beatsync", 1))
        jump_at = mixxx.writes.index(("[Channel2]", "beatjump_1_forward", 1))
        self.assertGreater(jump_at, sync_at)

    @patch("hands.run_mix_plan.wait_for_next_beat")
    @patch("hands.run_mix_plan.time.sleep")
    @patch("hands.run_mix_plan.time.monotonic", side_effect=[0.0, 0.0, 30.0, 30.0])
    def test_an_incoming_nudge_is_a_beat_jump_by_part_of_a_beat_after_phase_sync(
        self, _monotonic, _sleep, _wait_for_next_beat
    ) -> None:
        # Prince's intro hits sit ~112 ms after his grid ticks (2026-10-15).
        mixxx = FakeMixxx()
        mixxx.values[("[Channel1]", "bpm")] = 108.98
        mixxx.values[("[Channel1]", "play")] = 1.0
        mixxx.values[("[Channel2]", "bpm")] = 106.51
        with patch("hands.run_mix_plan.set_bpm_target"):
            perform_transition(
                mixxx,
                {
                    "from_deck": 1,
                    "to_deck": 2,
                    "transition_beats": 32,
                    "technique": "smooth_blend",
                    "moves": ["sync", "crossfade"],
                    "incoming_bpm_target": 106.51,
                    "incoming_nudge_ms": 100,
                },
                port=9995,
            )
        sync_at = mixxx.writes.index(("[Channel2]", "beatsync_phase", 1))
        jump_at = next(i for i, w in enumerate(mixxx.writes) if w[:2] == ("[Channel2]", "beatjump"))
        self.assertGreater(jump_at, sync_at)
        self.assertAlmostEqual(mixxx.writes[jump_at][2], 0.1 * 106.51 / 60.0)
        # Never from the slider position: Mixxx refreshes that 15 times a second, too coarse for milliseconds.
        self.assertFalse([w for w in mixxx.writes if w[:2] in {("[Channel2]", "playposition"), ("[Channel2]", "quantize")}])

    def test_incoming_nudge_refuses_more_than_half_a_slow_beat(self) -> None:
        # Up to half a beat is needed where Mixxx's beat lines sit between a song's beats (Coolie High, 2026-12-25).
        from hands.run_mix_plan import MAX_NUDGE_MS, nudge_incoming

        self.assertEqual(MAX_NUDGE_MS, 450.0)
        for nudge in (500.0, -460.0):
            with self.assertRaises(ValueError):
                nudge_incoming(FakeMixxx(), 2, nudge)  # type: ignore[arg-type]

    def test_an_impossible_nudge_is_refused_before_anything_plays(self) -> None:
        # Halfway through a mix the same refusal would end it.
        from hands.run_mix_plan import run_plan

        def plan(nudge):
            return {"events": [{"op": "transition", "from_deck": 1, "to_deck": 2, "from_track": "Out", "to_track": "In",
                                "technique": "smooth_blend", "transition_beats": 32, "moves": ["sync", "crossfade"],
                                "incoming_nudge_ms": nudge}]}

        with redirect_stdout(io.StringIO()):
            for fine in (None, 0, -285.0, 450):
                run_plan(plan(fine), port=9995, dry_run=True, max_events=None)
        for bad in (500.0, -451, float("nan"), True, "95"):
            for dry_run in (True, False):
                with self.subTest(bad=bad, dry_run=dry_run), patch("hands.run_mix_plan.MixxxControl") as connection, \
                        redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, "Out -> In must be a number within ±450"):
                    run_plan(plan(bad), port=9995, dry_run=dry_run, max_events=None)
                connection.assert_not_called()

    class PhaseMixxx(FakeMixxx):
        """Deck 2 is on a tick until it jumps; deck 1 sits on a tick."""

        def __init__(self, *, out_bpm: float = 100.0, in_bpm: float = 100.0, drops: int = 0) -> None:
            super().__init__()
            self.values.update({
                ("[Channel1]", "bpm"): out_bpm, ("[Channel1]", "beat_distance"): 0.0, ("[Channel2]", "bpm"): in_bpm,
            })
            self.beats, self.drops, self.jumps = 50.0, drops, 0

        def get(self, group: str, key: str) -> float:
            if (group, key) == ("[Channel2]", "beat_distance"):
                return self.beats % 1.0
            return super().get(group, key)

        def set(self, group: str, key: str, value: float) -> None:
            if (group, key) == ("[Channel2]", "beatjump"):
                self.jumps += 1
                if self.jumps > self.drops:
                    self.beats += value
            super().set(group, key, value)

    @patch("hands.run_mix_plan.time.sleep")
    def test_incoming_nudge_reports_the_measured_deck_lead(self, _sleep) -> None:
        from hands.run_mix_plan import nudge_incoming

        mixxx = self.PhaseMixxx()
        lead = nudge_incoming(mixxx, 2, 140.0, from_deck=1)  # type: ignore[arg-type]
        self.assertAlmostEqual(lead, 140.0, places=3)
        self.assertEqual(mixxx.jumps, 1)

    @patch("hands.run_mix_plan.time.sleep")
    def test_an_incoming_nudge_that_did_not_happen_is_made_again(self, _sleep) -> None:
        # Ernest, 2026-10-17: #199 with +140 ms still sounded off by more than an eighth note; the move had been lost.
        from hands.run_mix_plan import nudge_incoming

        mixxx = self.PhaseMixxx(drops=1)
        lead = nudge_incoming(mixxx, 2, -220.0, from_deck=1)  # type: ignore[arg-type]
        self.assertAlmostEqual(lead, -220.0, places=3)
        self.assertEqual(mixxx.jumps, 2)

    @patch("hands.run_mix_plan.time.sleep")
    def test_a_deck_without_a_tempo_is_not_nudged(self, _sleep) -> None:
        from hands.run_mix_plan import nudge_incoming

        mixxx = self.PhaseMixxx(in_bpm=0.0)
        self.assertIsNone(nudge_incoming(mixxx, 2, 140.0, from_deck=1))  # type: ignore[arg-type]
        self.assertEqual(mixxx.jumps, 0)

    @patch("hands.run_mix_plan.time.sleep")
    def test_a_nudge_is_measured_right_when_one_grid_counts_twice(self, _sleep) -> None:
        # Firm Family (170 BPM grid) -> Coming Of Age (87): the outgoing beat counter turns twice as fast,
        # and comparing the two as they are would have "corrected" a nudge that was already right.
        from hands.run_mix_plan import nudge_incoming, phase_lead_ms

        for out_bpm, in_bpm, nudge in ((200.0, 100.0, 325.0), (200.0, 100.0, -100.0), (100.0, 200.0, 140.0), (100.0, 200.0, -90.0)):
            with self.subTest(out_bpm=out_bpm, in_bpm=in_bpm, nudge=nudge):
                mixxx = self.PhaseMixxx(out_bpm=out_bpm, in_bpm=in_bpm)
                nudge_incoming(mixxx, 2, nudge, from_deck=1)  # type: ignore[arg-type]
                self.assertEqual(mixxx.jumps, 1)                               # right at once: no second jump
                self.assertAlmostEqual(mixxx.beats, 50.0 + nudge * in_bpm / 60000.0, places=6)
                finer = 300.0                                                  # one beat of the 200 BPM grid
                self.assertAlmostEqual((phase_lead_ms(mixxx, 1, 2) - nudge + finer / 2) % finer - finer / 2, 0.0, places=3)

    def test_cue_deck_retries_when_the_first_seek_is_ignored(self) -> None:
        # Live: Back Down rode to end-of-track, then loading Magic Stick
        # onto that deck timed out on the first 3s playposition wait.
        class SlowSeekMixxx(FakeMixxx):
            def __init__(self) -> None:
                super().__init__()
                self._ignores = 3

            def set(self, group: str, key: str, value: float) -> None:
                if key == "playposition" and self._ignores > 0:
                    self._ignores -= 1
                    self.writes.append((group, key, value))
                    return
                super().set(group, key, value)

        mixxx = SlowSeekMixxx()
        mixxx.values[("[Channel2]", "duration")] = 243.0
        mixxx.values[("[Channel2]", "playposition")] = 0.99
        position, _label = cue_deck(
            mixxx,
            2,
            cue_seconds=0.14,
            duration=200.0,
            settle_s=0.0,
            timeout_s=1.0,
        )
        self.assertAlmostEqual(position, 0.14 / 200.0, places=4)

    def test_cue_deck_does_not_kill_the_mix_when_seek_never_holds(self) -> None:
        class StuckMixxx(FakeMixxx):
            def set(self, group: str, key: str, value: float) -> None:
                self.writes.append((group, key, value))
                if key != "playposition":
                    self.values[(group, key)] = value

        mixxx = StuckMixxx()
        mixxx.values[("[Channel2]", "duration")] = 243.0
        mixxx.values[("[Channel2]", "playposition")] = 0.99
        position, _label = cue_deck(
            mixxx,
            2,
            cue_seconds=0.14,
            duration=200.0,
            settle_s=0.0,
            timeout_s=0.2,
        )
        self.assertAlmostEqual(position, 0.99)

    def test_wrapped_beatgrid_cue_seeks_to_start_not_end_of_track(self) -> None:
        # Live 50centgunitera: unsigned first-beat / 44100 became a
        # 418-trillion-second cue; min(0.95, cue/duration) parked the deck
        # at 198s of a 209s file and the next 32-beat blend ran off the end.
        mixxx = FakeMixxx()
        mixxx.values[("[Channel1]", "duration")] = 209.13
        mixxx.values[("[Channel1]", "playposition")] = 0.0
        position, _label = cue_deck(
            mixxx,
            1,
            cue_seconds=418293516410647.44,
            duration=209.13,
            settle_s=0.0,
        )
        self.assertAlmostEqual(position, 0.0)
        self.assertAlmostEqual(mixxx.get("[Channel1]", "playposition"), 0.0)

    def test_safe_body_beats_reserves_anchor_and_next_transition(self) -> None:
        mixxx = FakeMixxx()
        mixxx.values[("[Channel1]", "duration")] = 60.0
        mixxx.values[("[Channel1]", "playposition")] = 0.5
        mixxx.values[("[Channel1]", "bpm")] = 120.0

        # 30 seconds = 60 beats remain. Reserve 32 transition beats, one
        # anchor beat, and four safety beats. Preserve the requested mod-4
        # count, so 40 clamps to 20 rather than overrunning the file.
        self.assertEqual(
            _safe_body_beats(mixxx, 1, 40, next_transition_beats=32),
            20,
        )

    def test_safe_body_beats_leaves_a_safe_ride_unchanged(self) -> None:
        mixxx = FakeMixxx()
        mixxx.values[("[Channel1]", "duration")] = 180.0
        mixxx.values[("[Channel1]", "playposition")] = 0.25
        mixxx.values[("[Channel1]", "bpm")] = 100.0

        self.assertEqual(
            _safe_body_beats(mixxx, 1, 40, next_transition_beats=32),
            40,
        )

    def test_safe_body_beats_reserves_an_in_play_skip_jump(self) -> None:
        # Live Who Shot Ya Club Mix: skip 32 extra audio beats that the live
        # wait does not count. 30s remain = 60 beats. Reserve 16 transition,
        # one anchor, four safety, and the 32-beat skip → 7 body beats, which
        # clamps 40 to 4 so the file cannot end during the remaining ride.
        mixxx = FakeMixxx()
        mixxx.values[("[Channel1]", "duration")] = 60.0
        mixxx.values[("[Channel1]", "playposition")] = 0.5
        mixxx.values[("[Channel1]", "bpm")] = 120.0

        self.assertEqual(
            _safe_body_beats(
                mixxx, 1, 40, next_transition_beats=16, skip_beats=32
            ),
            4,
        )

    @patch("hands.run_mix_plan.wait_for_beats")
    def test_play_body_forwards_the_planned_phase_anchor(self, wait) -> None:
        mixxx = FakeMixxx()
        mixxx.values[("[Channel1]", "play")] = 1.0
        anchor = {
            "grid_bpm": 120.0,
            "first_beat_seconds": 0.0,
            "planned_anchor_beat_index": 9,
            "target_beat_mod4": 1,
            "target_beat_parity": 1,
        }

        _run_events(
            mixxx,
            [{"op": "play_body", "deck": 1, "beats": 8, "phase_anchor": anchor}],
            {},
            port=9995,
        )

        wait.assert_called_once_with(
            9995,
            "[Channel1]",
            8,
            timeout_s=90.0,
            phase_anchor=anchor,
            trust_ride_beats=False,
        )

    @patch("hands.run_mix_plan.plan_paths.resolve")
    def test_default_plan_path_uses_active_gui_plan(self, resolve) -> None:
        expected = MagicMock()
        resolve.return_value.mix_plan = expected

        self.assertIs(default_plan_path(), expected)
        resolve.assert_called_once_with()

    @patch(
        "hands.run_mix_plan.plan_paths.resolve",
        side_effect=PlanNotFound(None),
    )
    def test_default_plan_path_refuses_to_guess_when_no_plan_is_active(self, _resolve) -> None:
        with self.assertRaisesRegex(SystemExit, "no active named mix plan"):
            default_plan_path()

    def test_resolve_plan_argument_accepts_directory_and_mix_plan_file(self) -> None:
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mix = root / "mix_plan.json"
            mix.write_text('{"events": []}\n')
            self.assertEqual(resolve_plan_argument(root), mix.resolve())
            self.assertEqual(resolve_plan_argument(mix), mix.resolve())
            with self.assertRaisesRegex(SystemExit, "missing built mix plan"):
                resolve_plan_argument(root / "missing-plan-dir")

    def test_load_executable_plan_rejects_metadata_and_playlist(self) -> None:
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan_meta = root / "plan.json"
            plan_meta.write_text('{"slug": "demo"}\n')
            with self.assertRaisesRegex(SystemExit, "plan metadata"):
                load_executable_plan(plan_meta)

            playlist = root / "playlist.json"
            playlist.write_text("[]\n")
            with self.assertRaisesRegex(SystemExit, "playlist.json"):
                load_executable_plan(playlist)

            good = root / "mix_plan.json"
            good.write_text('{"events": [{"op": "start"}]}\n')
            payload = load_executable_plan(good)
            self.assertEqual(payload["events"][0]["op"], "start")

    @patch("hands.run_mix_plan.wait_for_next_beat")
    @patch("hands.run_mix_plan.time.sleep")
    @patch("hands.run_mix_plan.time.monotonic", side_effect=[0.0, 16.0])
    def test_strict_intro_loop_jumps_loops_and_enters_together(
        self, _monotonic, _sleep, _wait_for_next_beat
    ) -> None:
        mixxx = FakeMixxx()
        mixxx.values[("[Channel1]", "duration")] = 240.0
        perform_transition(
            mixxx,
            {
                "from_deck": 1,
                "to_deck": 2,
                "transition_beats": 32,
                "technique": "dj_format_intro_loop_under_entry",
                "moves": [
                    "outgoing_intro_loop_8_bars",
                    "sync",
                    "crossfade",
                ],
                "outgoing_loop_seconds": 24.0,
                "outgoing_loop_beats": 32,
            },
            port=9995,
        )
        self.assertIn(("[Channel1]", "playposition", 0.1), mixxx.writes)
        self.assertIn(("[Channel1]", "beatloop_32_activate", 1), mixxx.writes)
        self.assertIn(("[Channel2]", "play", 1), mixxx.writes)
        self.assertIn(("[Channel2]", "beatsync", 1), mixxx.writes)
        self.assertIn(("[Channel1]", "reloop_toggle", 1), mixxx.writes)
        self.assertEqual(mixxx.get("[Channel1]", "play"), 0)

    @patch("hands.run_mix_plan.time.sleep")
    def test_bpm_target_uses_rate_readback(self, _sleep) -> None:
        class RateMixxx(FakeMixxx):
            def __init__(self) -> None:
                super().__init__()
                self.values[("[Channel2]", "rate")] = 0.0
                self.values[("[Channel2]", "rateRange")] = 0.08

            def get(self, group: str, key: str) -> float:
                if (group, key) == ("[Channel2]", "bpm"):
                    rate = self.values[(group, "rate")]
                    rate_range = self.values[(group, "rateRange")]
                    return 124.5 * (1.0 + rate * rate_range)
                return super().get(group, key)

        mixxx = RateMixxx()
        set_bpm_target(mixxx, 2, 100.0)
        self.assertAlmostEqual(mixxx.get("[Channel2]", "bpm"), 100.0, delta=0.5)

    @patch("hands.run_mix_plan.time.sleep")
    def test_playing_tempo_ramp_reaches_target_without_recueing(self, _sleep) -> None:
        class RampMixxx(FakeMixxx):
            def __init__(self) -> None:
                super().__init__()
                self.values[("[Channel1]", "bpm")] = 92.86
                self.values[("[Channel1]", "rate")] = 0.0
                self.values[("[Channel1]", "rateRange")] = 0.08

            def get(self, group: str, key: str) -> float:
                if (group, key) == ("[Channel1]", "bpm"):
                    return 92.86 * (
                        1.0
                        + self.values[(group, "rate")]
                        * self.values[(group, "rateRange")]
                    )
                return super().get(group, key)

        mixxx = RampMixxx()
        ramp_bpm_target(
            mixxx, 1, native_bpm=92.86, target_bpm=100.0, beats=8
        )
        self.assertAlmostEqual(mixxx.get("[Channel1]", "bpm"), 100.0, delta=0.1)
        self.assertFalse(any(key == "playposition" for _, key, _ in mixxx.writes))

    @patch("hands.run_mix_plan.wait_for_next_beat")
    @patch("hands.run_mix_plan.time.sleep")
    @patch("hands.run_mix_plan.time.monotonic", side_effect=[0.0, 2.0])
    def test_key_blend_applies_then_restores_pitch(
        self, _monotonic, _sleep, _wait_for_next_beat
    ) -> None:
        mixxx = FakeMixxx()
        perform_transition(
            mixxx,
            {
                "from_deck": 1,
                "to_deck": 2,
                "transition_beats": 4,
                "technique": "key_adjusted_blend",
                "moves": ["key_blend", "sync", "crossfade"],
                "pitch_adjust_semitones": -1,
                "pitch_adjust_target": "F",
            },
            port=9995,
        )
        pitch_writes = [
            value for group, key, value in mixxx.writes
            if group == "[Channel2]" and key == "pitch_adjust"
        ]
        self.assertEqual(pitch_writes[0], -1.0)
        self.assertEqual(pitch_writes[-1], 0.0)

    @patch("hands.run_mix_plan.wait_for_next_beat")
    @patch("hands.run_mix_plan.time.sleep")
    @patch("hands.run_mix_plan.time.monotonic", side_effect=[0.0, 0.0, 4.0, 8.0, 40.0])
    def test_outgoing_level_eases_down_gently_then_restores(
        self, _monotonic, _sleep, _wait_for_next_beat
    ) -> None:
        mixxx = FakeMixxx()
        perform_transition(
            mixxx,
            {
                "from_deck": 1,
                "to_deck": 2,
                "transition_beats": 64,
                "technique": "smooth_blend",
                "moves": ["crossfade"],
                "outgoing_level": 0.85,
            },
            port=9995,
        )
        levels = [v for g, k, v in mixxx.writes if (g, k) == ("[Channel1]", "volume")]
        stop = mixxx.writes.index(("[Channel1]", "play", 0))
        last_level = max(i for i, w in enumerate(mixxx.writes) if w[:2] == ("[Channel1]", "volume"))
        self.assertAlmostEqual(min(levels), 0.85)
        self.assertGreater(levels[1], 0.85)  # eased, not jumped
        self.assertEqual(levels[-1], 1.0)
        self.assertGreater(last_level, stop)  # restored only after the deck stops

    def test_key_blend_rejects_excessive_shift(self) -> None:
        mixxx = FakeMixxx()
        with self.assertRaises(ValueError):
            perform_transition(
                mixxx,
                {
                    "from_deck": 1,
                    "to_deck": 2,
                    "technique": "key_adjusted_blend",
                    "moves": ["key_blend"],
                    "pitch_adjust_semitones": 3,
                },
                port=9995,
            )


class RecordingMixxx(FakeMixxx):
    """Simulates Mixxx flipping [Recording],status after toggle_recording."""

    def __init__(self, *, starts_recording: bool = True, initial_status: float = 0.0) -> None:
        super().__init__()
        self.values[("[Recording]", "status")] = initial_status
        self._starts_recording = starts_recording

    def set(self, group: str, key: str, value: float) -> None:
        super().set(group, key, value)
        if (group, key) == ("[Recording]", "toggle_recording") and self._starts_recording:
            current = self.values[("[Recording]", "status")]
            self.values[("[Recording]", "status")] = 0.0 if current >= 1.0 else 1.0


class RecordingControlTests(TestCase):
    @patch("hands.run_mix_plan.time.sleep")
    def test_start_recording_toggles_and_confirms(self, _sleep) -> None:
        from hands.run_mix_plan import start_recording

        mixxx = RecordingMixxx(initial_status=0.0)
        started = start_recording(mixxx)
        self.assertTrue(started)
        self.assertEqual(mixxx.get("[Recording]", "status"), 1.0)
        self.assertIn(("[Recording]", "toggle_recording", 1), mixxx.writes)

    @patch("hands.run_mix_plan.time.sleep")
    def test_start_recording_leaves_existing_recording_alone(self, _sleep) -> None:
        from hands.run_mix_plan import start_recording

        mixxx = RecordingMixxx(initial_status=1.0)
        started = start_recording(mixxx)
        self.assertFalse(started)
        self.assertNotIn(
            ("[Recording]", "toggle_recording", 1),
            mixxx.writes,
            "must never toggle a recording that was already running",
        )

    @patch("hands.run_mix_plan.time.sleep")
    @patch("hands.run_mix_plan.time.monotonic", side_effect=[0.0, 0.0, 10.0])
    def test_start_recording_times_out_without_crashing(self, _monotonic, _sleep) -> None:
        from hands.run_mix_plan import start_recording

        mixxx = RecordingMixxx(starts_recording=False, initial_status=0.0)
        started = start_recording(mixxx, timeout_s=5.0)
        self.assertFalse(started)

    @patch("hands.run_mix_plan.time.sleep")
    def test_stop_recording_toggles_and_confirms(self, _sleep) -> None:
        from hands.run_mix_plan import stop_recording

        mixxx = RecordingMixxx(initial_status=1.0)
        stop_recording(mixxx)
        self.assertEqual(mixxx.get("[Recording]", "status"), 0.0)
        self.assertIn(("[Recording]", "toggle_recording", 1), mixxx.writes)


class IncomingBpmTargetMixxx(FakeMixxx):
    """Deck 2's readback bpm tracks its rate, like a real Mixxx deck would."""

    def __init__(self, *, outgoing_bpm: float = 6000.0, native_incoming_bpm: float = 96.8) -> None:
        super().__init__()
        self.values[("[Channel1]", "bpm")] = outgoing_bpm
        self.values[("[Channel2]", "rate")] = 0.0
        self.values[("[Channel2]", "rateRange")] = 0.08
        self._native_incoming_bpm = native_incoming_bpm

    def get(self, group: str, key: str) -> float:
        if (group, key) == ("[Channel2]", "bpm"):
            rate = self.values[("[Channel2]", "rate")]
            rate_range = self.values[("[Channel2]", "rateRange")]
            return self._native_incoming_bpm * (1.0 + rate * rate_range)
        return super().get(group, key)


class IncomingBpmTargetTests(TestCase):
    @patch("hands.run_mix_plan.wait_for_next_beat")
    @patch("hands.run_mix_plan.time.sleep")
    def test_incoming_bpm_target_survives_the_sync_move(self, _sleep, _wait_for_next_beat) -> None:
        # Regression for 2026-07-16: a play_bpm bridge target set via
        # set_bpm_target was getting silently overwritten by a later
        # beatsync call when "sync" was also in the technique's moves,
        # snapping the incoming deck back toward the outgoing deck's
        # tempo. transition_beats=16 (the gentle minimum) at a very high outgoing bpm keeps
        # the crossfade loop's real elapsed time negligible.
        mixxx = IncomingBpmTargetMixxx()
        perform_transition(
            mixxx,
            {
                "from_deck": 1,
                "to_deck": 2,
                "transition_beats": 16,
                "technique": "standard_blend",
                "moves": ["sync", "eq_dip_out_mid", "crossfade", "eq_restore"],
                "incoming_bpm_target": 103.0,
            },
            port=9995,
        )
        self.assertNotIn(("[Channel2]", "beatsync", 1), mixxx.writes)
        self.assertAlmostEqual(mixxx.get("[Channel2]", "bpm"), 103.0, delta=0.5)

    @patch("hands.run_mix_plan.wait_for_next_beat")
    @patch("hands.run_mix_plan.time.sleep")
    def test_incoming_pitch_hold_is_written_and_not_released(self, _sleep, _wait_for_next_beat) -> None:
        mixxx = IncomingBpmTargetMixxx()
        perform_transition(
            mixxx,
            {
                "from_deck": 1,
                "to_deck": 2,
                "transition_beats": 16,
                "technique": "standard_blend",
                "moves": ["sync", "crossfade", "eq_restore"],
                "incoming_bpm_target": 103.0,
                "incoming_pitch_semitones": 0.6,
            },
            port=9995,
        )
        pitch_writes = [v for g, k, v in mixxx.writes if g == "[Channel2]" and k == "pitch_adjust"]
        self.assertEqual(pitch_writes, [0.6])

    @patch("hands.run_mix_plan.wait_for_next_beat")
    @patch("hands.run_mix_plan.time.sleep")
    def test_incoming_bpm_target_still_gets_a_phase_only_sync(self, _sleep, _wait_for_next_beat) -> None:
        # Found 2026-07-17: a play_bpm hold skipping "sync" entirely meant
        # tempo was correct but the incoming deck's PHASE never actually
        # locked to the outgoing deck's beat -- half this mix's transitions
        # had a play_bpm hold, and beat-matching suffered for it compared
        # to a set that used real sync almost everywhere. beatsync_phase
        # snaps phase without touching tempo, so it can run alongside a
        # play_bpm hold instead of trading phase-lock away entirely.
        mixxx = IncomingBpmTargetMixxx()
        perform_transition(
            mixxx,
            {
                "from_deck": 1,
                "to_deck": 2,
                "transition_beats": 16,
                "technique": "standard_blend",
                "moves": ["sync", "eq_dip_out_mid", "crossfade", "eq_restore"],
                "incoming_bpm_target": 103.0,
            },
            port=9995,
        )
        self.assertIn(("[Channel2]", "beatsync_phase", 1), mixxx.writes)
        # Tempo must still hold at the target -- phase-only sync must not
        # touch it.
        self.assertAlmostEqual(mixxx.get("[Channel2]", "bpm"), 103.0, delta=0.5)

    @patch("hands.run_mix_plan.wait_for_next_beat")
    @patch("hands.run_mix_plan.time.sleep")
    def test_half_time_or_cut_gets_no_phase_only_sync_either(self, _sleep, _wait_for_next_beat) -> None:
        mixxx = IncomingBpmTargetMixxx()
        perform_transition(
            mixxx,
            {
                "from_deck": 1,
                "to_deck": 2,
                "transition_beats": 16,
                "technique": "half_time_or_cut",
                "moves": ["sync", "hard_cut"],
                "incoming_bpm_target": 103.0,
            },
            port=9995,
        )
        self.assertNotIn(("[Channel2]", "beatsync_phase", 1), mixxx.writes)
        self.assertNotIn(("[Channel2]", "beatsync", 1), mixxx.writes)

    @patch("hands.run_mix_plan.wait_for_next_beat")
    @patch("hands.run_mix_plan.time.sleep")
    def test_sync_move_still_fires_without_a_bpm_target(self, _sleep, _wait_for_next_beat) -> None:
        mixxx = IncomingBpmTargetMixxx()
        perform_transition(
            mixxx,
            {
                "from_deck": 1,
                "to_deck": 2,
                "transition_beats": 16,
                "technique": "standard_blend",
                "moves": ["sync", "eq_dip_out_mid", "crossfade", "eq_restore"],
            },
            port=9995,
        )
        self.assertIn(("[Channel2]", "beatsync", 1), mixxx.writes)


class JuggleBrakeIntroTests(TestCase):
    @patch("hands.run_mix_plan.rust_gesture", return_value=True)
    @patch("hands.run_mix_plan.time.sleep")
    def test_brakes_and_rewinds_to_the_original_cue(self, _sleep, _rust_gesture) -> None:
        mixxx = FakeMixxx()
        mixxx.values[("[Channel1]", "playposition")] = 0.0
        # No track_id -> skips the juggle-against-a-second-copy step (that
        # part is unmodified perform_juggle_intro code); this isolates the
        # new brake + rewind-to-cue behavior.
        perform_juggle_brake_intro(mixxx, {"deck": 1}, port=9995)
        self.assertAlmostEqual(mixxx.get("[Channel1]", "playposition"), 0.0)
        self.assertEqual(mixxx.get("[Channel1]", "volume"), 1.0)
        # Resumes immediately -- no dead pause waiting for a later `start`.
        self.assertEqual(mixxx.get("[Channel1]", "play"), 1)
        self.assertEqual(mixxx.writes[-1], ("[Channel1]", "play", 1))

    @patch("hands.run_mix_plan.rust_gesture", return_value=False)
    @patch("hands.run_mix_plan.time.sleep")
    def test_falls_back_to_manual_fade_without_clawdj_binary(self, _sleep, _rust_gesture) -> None:
        mixxx = FakeMixxx()
        mixxx.values[("[Channel1]", "playposition")] = 0.3
        perform_juggle_brake_intro(mixxx, {"deck": 1}, port=9995)
        # Fallback fade ramps volume down to 0 and stops the deck itself
        # (rust_gesture unavailable means brake() never sets play=0 for us),
        # but playback still resumes immediately after the rewind.
        self.assertIn(("[Channel1]", "play", 0), mixxx.writes)
        volume_writes = [v for g, k, v in mixxx.writes if (g, k) == ("[Channel1]", "volume")]
        self.assertIn(0.0, volume_writes)
        self.assertEqual(volume_writes[-1], 1.0)
        self.assertAlmostEqual(mixxx.get("[Channel1]", "playposition"), 0.3)
        self.assertEqual(mixxx.get("[Channel1]", "play"), 1)
        self.assertEqual(mixxx.writes[-1], ("[Channel1]", "play", 1))


class JuggleIntroTests(TestCase):
    @patch("hands.run_mix_plan.load_deck")
    @patch("hands.run_mix_plan.time.sleep")
    def test_repeats_cue_drops_then_replays_cleanly(self, _sleep, load) -> None:
        mixxx = FakeMixxx()
        mixxx.values[("[Channel1]", "playposition")] = 0.08
        perform_juggle_intro(
            mixxx,
            {
                "deck": 1,
                "track": "Nas — If I Ruled The World",
                "track_id": "/music/nas.mp3",
                "cue_fraction": 0.08,
                "juggle_chops": 4,
            },
        )

        load.assert_called_once_with(
            mixxx, 2, "/music/nas.mp3",
            cue_fraction=0.08, cue_seconds=None, expected_bpm=120.0,
        )
        deck_one_drops = [
            value for group, key, value in mixxx.writes
            if (group, key) == ("[Channel1]", "playposition")
        ]
        deck_two_drops = [
            value for group, key, value in mixxx.writes
            if (group, key) == ("[Channel2]", "playposition")
        ]
        self.assertGreaterEqual(deck_one_drops.count(0.08), 3)
        self.assertGreaterEqual(deck_two_drops.count(0.08), 3)
        self.assertAlmostEqual(mixxx.get("[Channel1]", "playposition"), 0.08)
        self.assertEqual(mixxx.get("[Channel1]", "play"), 1)
        self.assertEqual(mixxx.get("[Channel2]", "play"), 0)
        self.assertEqual(mixxx.get("[Master]", "crossfader"), -1.0)
        self.assertIn(("[Channel1]", "quantize", 0), mixxx.writes)
        self.assertEqual(mixxx.get("[Channel1]", "quantize"), 1)

    @patch("hands.run_mix_plan.load_deck")
    @patch("hands.run_mix_plan.time.sleep")
    def test_odd_chop_count_continues_without_rewinding_the_opener(self, _sleep, load) -> None:
        mixxx = FakeMixxx()
        mixxx.values[("[Channel1]", "playposition")] = 0.0
        perform_juggle_intro(
            mixxx,
            {
                "deck": 1,
                "track": "50 Cent — What Up Gangsta",
                "track_id": "/music/gangsta.mp3",
                "cue_seconds": 0.0,
                "juggle_chops": 3,
                "juggle_hold_beats": 4,
            },
        )
        last_play = max(
            i for i, (group, key, value) in enumerate(mixxx.writes)
            if (group, key, value) == ("[Channel1]", "play", 1)
        )
        rewind_after_last_play = [
            i for i, (group, key, value) in enumerate(mixxx.writes)
            if i > last_play and group == "[Channel1]" and key == "playposition"
        ]
        self.assertEqual(rewind_after_last_play, [])
        self.assertEqual(mixxx.get("[Channel1]", "play"), 1)


class GentleBlendTests(TestCase):
    """Ernest, 2026-10-03: agents move the faders TOO FAST. A blend into a
    different song takes at least GENTLE_BLEND_BEATS, on a steady ramp."""

    def _transition(self, beats, technique="standard_blend", moves=("sync", "crossfade")):
        return {"op": "transition", "from_deck": 1, "to_deck": 2, "transition_beats": beats,
                "technique": technique, "moves": list(moves),
                "from_track": "A — Out", "to_track": "B — In"}

    def test_a_plan_with_a_short_blend_is_refused_before_anything_plays(self) -> None:
        from hands.run_mix_plan import check_gentle_blends
        with self.assertRaisesRegex(ValueError, "A — Out -> B — In.*12 beats"):
            check_gentle_blends([self._transition(32), self._transition(12)])

    def test_cuts_exits_and_gentle_blends_pass_the_check(self) -> None:
        from hands.run_mix_plan import GENTLE_BLEND_BEATS, check_gentle_blends
        self.assertGreaterEqual(GENTLE_BLEND_BEATS, 16)
        check_gentle_blends([
            self._transition(16), self._transition(32),
            self._transition(4, technique="half_time_or_cut"),
            self._transition(4, technique="beat_drop_entry", moves=("brake_out", "hard_cut")),
            self._transition(4, technique="echo_out_exit", moves=("echo_out_exit",)),
            self._transition(4, technique="filter_drop_exit", moves=("filter_drop_exit",)),
            {"op": "load", "deck": 1},
        ])

    def test_unrequested_abrupt_exits_are_refused_before_anything_plays(self) -> None:
        # Ernest, 2026-10-17, on a 4-beat echo-out "fix" for Sade - Turn My
        # Back -> Sorry: "I hate the sharp cut off of Sade's song. DO NOT DO THAT."
        from hands.run_mix_plan import check_no_abrupt_exits
        for technique, moves in (
            ("echo_out_exit", ("echo_out_exit",)),
            ("filter_drop_exit", ("filter_drop_exit",)),
            ("half_time_or_cut", ("brake_out", "hard_cut")),
            ("beat_drop_entry", ("brake_out", "hard_cut")),
            ("standard_blend", ("sync", "spinback_out", "crossfade")),
        ):
            with self.subTest(technique=technique), self.assertRaisesRegex(ValueError, "A — Out -> B — In"):
                check_no_abrupt_exits([self._transition(32), self._transition(4, technique, moves)])

    def test_abrupt_exit_with_ernests_reason_and_gentle_blends_pass(self) -> None:
        from hands.run_mix_plan import check_no_abrupt_exits
        asked = self._transition(4, "echo_out_exit", ("echo_out_exit",))
        asked["abrupt_exit"] = {"reason": "highlight the drop"}
        check_no_abrupt_exits([
            asked, self._transition(32),
            self._transition(24, "tempo_gap_blend", ("rate_nudge_in", "filter_sweep_out", "crossfade")),
        ])
        asked["abrupt_exit"] = {"reason": "  "}
        with self.assertRaises(ValueError):
            check_no_abrupt_exits([asked])

    def test_run_plan_refuses_a_plan_with_an_unrequested_echo_out(self) -> None:
        plan = {"events": [
            {"op": "reset_instrument"},
            self._transition(4, "echo_out_exit", ("echo_out_exit",)),
        ]}
        from hands.run_mix_plan import run_plan
        with patch("hands.source_cutoffs.prepare_plan", side_effect=lambda p, dry_run: p), \
                self.assertRaisesRegex(ValueError, "abrupt cut-off"):
            run_plan(plan, port=9995, dry_run=True, max_events=None)

    def test_perform_transition_refuses_a_short_blend(self) -> None:
        mixxx = FakeMixxx()
        with self.assertRaises(ValueError):
            perform_transition(mixxx, self._transition(8), port=9995)  # type: ignore[arg-type]
        self.assertEqual(mixxx.writes, [])

    @patch("hands.run_mix_plan.wait_for_next_beat")
    @patch("hands.run_mix_plan.time.sleep")
    def test_the_crossfader_moves_on_a_steady_ramp(self, _sleep, _wait) -> None:
        mixxx = FakeMixxx()
        clock = iter([0.0] + [i * 0.5 for i in range(0, 40)])
        with patch("hands.run_mix_plan.time.monotonic", lambda: next(clock)):
            perform_transition(mixxx, self._transition(16), port=9995)  # type: ignore[arg-type]
        xf = [v for g, k, v in mixxx.writes if (g, k) == ("[Master]", "crossfader")]
        inner = [v for v in xf if -1.0 < v < 1.0]
        steps = [round(b - a, 6) for a, b in zip(inner, inner[1:])]
        self.assertTrue(steps and max(steps) - min(steps) < 1e-6)       # equal steps: linear


class VerseLandingMissTests(TestCase):
    @patch("hands.run_mix_plan.wait_for_next_beat")
    @patch("hands.run_mix_plan.time.sleep")
    def test_missed_landing_snaps_and_continues_instead_of_crashing(self, _sleep, _wait) -> None:
        # Seen live 2026-07-19: a track whose grid Mixxx re-analyzed into a
        # different tempo family made the pre-roll run short; the old hard
        # RuntimeError killed the whole set mid-mix, twice. Must recover.
        mixxx = FakeMixxx()
        mixxx.values[("[Channel2]", "duration")] = 268.0
        mixxx.values[("[Channel2]", "playposition")] = 76.6 / 268.0  # short of 84.27
        mixxx.values[("[Channel1]", "bpm")] = 6000.0          # 16-beat blend in 0.16 s of test time
        perform_transition(
            mixxx,
            {
                "from_deck": 1, "to_deck": 2, "transition_beats": 16,
                "technique": "verse_landing_blend",
                "moves": ["crossfade"],
                "landing_seconds": 84.27,
                "landing_tolerance_seconds": 1.0,
            },
            port=9995,
        )
        self.assertIn(
            ("[Channel2]", "playposition", 84.27 / 268.0), mixxx.writes
        )


class EchoOutExitTests(TestCase):
    @patch("hands.run_mix_plan.wait_for_next_beat")
    @patch("hands.run_mix_plan.time.sleep")
    def test_echo_out_uses_the_reserved_echo_unit_when_loaded(self, _sleep, _wait) -> None:
        mixxx = FakeMixxx()
        mixxx.values[("[EffectRack1_EffectUnit2_Effect3]", "loaded")] = 1.0
        perform_transition(
            mixxx,
            {
                "from_deck": 1, "to_deck": 2, "transition_beats": 4,
                "technique": "echo_out_exit", "moves": ["echo_out_exit"],
            },
            port=9995,
        )
        self.assertIn(("[EffectRack1_EffectUnit2_Effect3]", "enabled", 1), mixxx.writes)
        self.assertIn(("[EffectRack1_EffectUnit2]", "group_[Channel1]_enable", 1), mixxx.writes)
        self.assertIn(("[EffectRack1_EffectUnit2_Effect3]", "parameter1", 0.5), mixxx.writes)
        self.assertIn(("[EffectRack1_EffectUnit2_Effect3]", "parameter2", 0.68), mixxx.writes)
        self.assertIn(("[EffectRack1_EffectUnit2_Effect3]", "parameter4", 0.75), mixxx.writes)
        self.assertIn(("[EffectRack1_EffectUnit2_Effect3]", "button_parameter1", 1), mixxx.writes)
        # Outgoing stopped, incoming started clean; no sync of any kind.
        self.assertEqual(mixxx.get("[Channel1]", "play"), 0)
        self.assertEqual(mixxx.get("[Channel2]", "play"), 1)
        self.assertNotIn(("[Channel2]", "beatsync", 1), mixxx.writes)
        self.assertNotIn(("[Channel2]", "beatsync_phase", 1), mixxx.writes)

    @patch("hands.run_mix_plan.wait_for_next_beat")
    @patch("hands.run_mix_plan.time.sleep")
    def test_echo_out_falls_back_to_plain_fade_without_echo_loaded(self, _sleep, _wait) -> None:
        mixxx = FakeMixxx()  # ECHO_SLOT loaded reads 0.0
        perform_transition(
            mixxx,
            {
                "from_deck": 1, "to_deck": 2, "transition_beats": 4,
                "technique": "echo_out_exit", "moves": ["echo_out_exit"],
            },
            port=9995,
        )
        volume_writes = [v for g, k, v in mixxx.writes if (g, k) == ("[Channel1]", "volume")]
        self.assertIn(0.0, volume_writes)
        self.assertEqual(volume_writes[-1], 1.0)  # restored after the stop
        self.assertEqual(mixxx.get("[Channel1]", "play"), 0)
        self.assertEqual(mixxx.get("[Channel2]", "play"), 1)

    @patch("hands.run_mix_plan.wait_for_next_beat")
    @patch("hands.run_mix_plan.time.sleep")
    def test_echo_out_never_leaves_a_silent_gap(self, _sleep, _wait) -> None:
        # Found live 2026-07-19: the original sequential version (ramp the
        # outgoing deck fully to silence, THEN stop it, THEN start the
        # incoming one) left real dead air -- the opposite of "keep the
        # beat going". The incoming deck must start playing WHILE the
        # outgoing deck is still audible, not after.
        mixxx = FakeMixxx()
        mixxx.values[("[EffectRack1_EffectUnit2_Effect3]", "loaded")] = 1.0
        perform_transition(
            mixxx,
            {
                "from_deck": 1, "to_deck": 2, "transition_beats": 4,
                "technique": "echo_out_exit", "moves": ["echo_out_exit"],
            },
            port=9995,
        )
        play_index = mixxx.writes.index(("[Channel2]", "play", 1))
        # Every volume write on the outgoing deck strictly before the
        # incoming deck starts must still be audible (> 0) -- there is no
        # point in the sequence where both decks are silent at once.
        for group, key, value in mixxx.writes[:play_index]:
            if (group, key) == ("[Channel1]", "volume"):
                self.assertGreater(value, 0.0)
        # And the incoming starts before the outgoing deck is stopped.
        stop_index = mixxx.writes.index(("[Channel1]", "play", 0))
        self.assertLess(play_index, stop_index)
        # The delay stays routed after the dry deck stops, so Mixxx can
        # render its buffered repeats instead of cutting the tail off.
        unroute_index = mixxx.writes.index(
            ("[EffectRack1_EffectUnit2]", "group_[Channel1]_enable", 0)
        )
        self.assertLess(stop_index, unroute_index)
        _sleep.assert_any_call(2.0)  # four beats at FakeMixxx's 120 BPM


class SameSongHandoffTests(TestCase):
    @patch("hands.run_mix_plan.time.sleep")
    @patch("hands.run_mix_plan.load_deck")
    @patch("hands.run_mix_plan.wait_for_beats")
    def test_play_body_hands_off_to_the_copy_and_loads_the_next_song(self, wait, load, _sleep) -> None:
        mixxx = FakeMixxx()
        mixxx.values[("[Channel2]", "play")] = 1.0
        mixxx.values[("[Channel2]", "bpm")] = 109.25
        mixxx.values[("[Channel2]", "pitch_adjust")] = 0.6
        _run_events(
            mixxx,
            [{
                "op": "play_body", "deck": 2, "beats": 200, "track": "B — Middle", "trust_ride_beats": True,
                "handoff": {
                    "to_deck": 1, "after_beats": 60, "blend_beats": 4,
                    "skip_from_seconds": 69.03, "skip_to_seconds": 121.88,
                    "then_load": {"track_id": "/music/c.mp3", "cue_seconds": 0.5, "cue_fraction": 0.1},
                },
            }],
            {"/music/c.mp3": 104.0},
            port=9995,
        )
        waited = [(call.args[1], call.args[2]) for call in wait.call_args_list]
        self.assertEqual(waited, [("[Channel2]", 60), ("[Channel1]", 136)])
        self.assertIn(("[Channel1]", "play", 1), mixxx.writes)
        self.assertIn(("[Channel1]", "beatsync", 1), mixxx.writes)
        self.assertIn(("[Channel1]", "pitch_adjust", 0.6), mixxx.writes)
        self.assertEqual(mixxx.values[("[Channel2]", "play")], 0)
        self.assertEqual(mixxx.values[("[Master]", "crossfader")], -1.0)   # copy deck 1 is left
        self.assertNotIn(("[Channel2]", "beatjump_forward", 1), mixxx.writes)
        load.assert_called_once()
        self.assertEqual(load.call_args.args[1:3], (2, "/music/c.mp3"))


class SkipVerseTests(TestCase):
    @patch("hands.run_mix_plan.wait_for_beats")
    def test_play_body_beatjumps_over_a_skipped_verse(self, wait) -> None:
        mixxx = FakeMixxx()
        mixxx.values[("[Channel2]", "play")] = 1.0
        mixxx.values[("[Channel2]", "bpm")] = 92.3
        _run_events(
            mixxx,
            [
                {
                    "op": "play_body",
                    "deck": 2,
                    "beats": 268,
                    "track": "50 Cent — I Get Money (1, 2, 3 Remix) (Album)",
                    "skip_after_beats": 140,
                    "skip_beats": 64,
                    "skip_from_seconds": 91.34,
                    "skip_to_seconds": 132.93,
                    "trust_ride_beats": True,
                }
            ],
            {},
            port=9995,
        )
        self.assertIn(("[Channel2]", "beatjump_size", 64.0), mixxx.writes)
        self.assertIn(("[Channel2]", "beatjump_forward", 1), mixxx.writes)
        waited = [call.args[2] for call in wait.call_args_list]
        self.assertEqual(waited, [140, 128])

    @patch("hands.run_mix_plan.wait_for_beats")
    def test_play_body_jumps_immediately_when_skip_after_is_zero(self, wait) -> None:
        mixxx = FakeMixxx()
        mixxx.values[("[Channel2]", "play")] = 1.0
        mixxx.values[("[Channel2]", "bpm")] = 92.3
        _run_events(
            mixxx,
            [
                {
                    "op": "play_body",
                    "deck": 2,
                    "beats": 200,
                    "track": "50 Cent — I Get Money (1, 2, 3 Remix) (Album)",
                    "skip_after_beats": 0,
                    "skip_beats": 80,
                    "skip_from_seconds": 21.0,
                    "skip_to_seconds": 73.0,
                    "trust_ride_beats": True,
                }
            ],
            {},
            port=9995,
        )
        self.assertIn(("[Channel2]", "beatjump_size", 80.0), mixxx.writes)
        waited = [call.args[2] for call in wait.call_args_list]
        self.assertEqual(waited, [200])

    @patch("hands.run_mix_plan.wait_for_beats")
    def test_play_body_reserves_skip_jump_when_clamping_to_end_of_track(
        self, wait
    ) -> None:
        mixxx = FakeMixxx()
        mixxx.values[("[Channel2]", "play")] = 1.0
        mixxx.values[("[Channel2]", "bpm")] = 120.0
        mixxx.values[("[Channel2]", "duration")] = 60.0
        mixxx.values[("[Channel2]", "playposition")] = 0.5
        _run_events(
            mixxx,
            [
                {
                    "op": "play_body",
                    "deck": 2,
                    "beats": 40,
                    "track": "The_Notorious_BIG — Who_Shot_Ya (Club Mix)",
                    "skip_after_beats": 0,
                    "skip_beats": 32,
                    "skip_from_seconds": 202.0,
                    "skip_to_seconds": 223.7,
                    "trust_ride_beats": True,
                }
            ],
            {},
            port=9995,
        )
        waited = [call.args[2] for call in wait.call_args_list]
        # 30s remain = 60 beats. Reserve 1+4+32 skip = 37, so 40 clamps to 20.
        # skip_after is 0, so one wait of the clamped remaining ride.
        self.assertEqual(waited, [20])

    @patch("hands.run_mix_plan.wait_for_beats")
    def test_play_body_shortens_remaining_ride_after_skip_near_end(
        self, wait
    ) -> None:
        class JumpNearEndMixxx(FakeMixxx):
            def set(self, group: str, key: str, value: float) -> None:
                super().set(group, key, value)
                if key == "beatjump_forward" and value:
                    self.values[(group, "playposition")] = 0.95

        mixxx = JumpNearEndMixxx()
        mixxx.values[("[Channel2]", "play")] = 1.0
        mixxx.values[("[Channel2]", "bpm")] = 120.0
        mixxx.values[("[Channel2]", "duration")] = 60.0
        mixxx.values[("[Channel2]", "playposition")] = 0.5
        _run_events(
            mixxx,
            [
                {
                    "op": "play_body",
                    "deck": 2,
                    "beats": 80,
                    "track": "The_Notorious_BIG — Who_Shot_Ya (Club Mix)",
                    "skip_after_beats": 4,
                    "skip_beats": 32,
                    "skip_from_seconds": 202.0,
                    "skip_to_seconds": 223.7,
                    "trust_ride_beats": True,
                }
            ],
            {},
            port=9995,
        )
        waited = [call.args[2] for call in wait.call_args_list]
        # After the jump Mixxx is at 0.95, so the remaining wait is dropped
        # instead of riding off the end.
        self.assertEqual(waited, [4])


class VocalOverBedTests(TestCase):
    @patch("hands.run_mix_plan.wait_for_next_beat")
    @patch("hands.run_mix_plan.time.sleep")
    @patch("hands.run_mix_plan.time.monotonic", side_effect=[0.0, 0.1, 8.0])
    def test_vocal_over_bed_keeps_instrumental_playing(self, _monotonic, _sleep, _wait) -> None:
        mixxx = FakeMixxx()
        mixxx.values[("[Channel1]", "play")] = 1.0
        perform_transition(
            mixxx,
            {
                "from_deck": 1,
                "to_deck": 2,
                "transition_beats": 16,
                "technique": "vocal_over_bed",
                "moves": ["sync", "vocal_over_bed"],
                "keep_outgoing_live": True,
            },
            port=9995,
        )
        self.assertEqual(mixxx.get("[Channel2]", "play"), 0)
        self.assertEqual(mixxx.get("[Channel1]", "play"), 1)
        self.assertNotIn(("[Channel1]", "play", 0), mixxx.writes)
        self.assertIn(("[Channel2]", "play", 1), mixxx.writes)
        self.assertIn(("[Channel2]", "beatsync", 1), mixxx.writes)

    @patch("hands.run_mix_plan.wait_for_next_beat")
    @patch("hands.run_mix_plan.time.sleep")
    @patch("hands.run_mix_plan.time.monotonic", side_effect=[0.0, 0.1, 8.0])
    def test_vocal_over_bed_loops_full_mix_instrumental_section(self, _monotonic, _sleep, _wait) -> None:
        mixxx = FakeMixxx()
        mixxx.values[("[Channel1]", "play")] = 1.0
        perform_transition(
            mixxx,
            {
                "from_deck": 1,
                "to_deck": 2,
                "transition_beats": 16,
                "technique": "vocal_over_bed",
                "moves": ["sync", "vocal_over_bed", "bed_loop"],
                "keep_outgoing_live": True,
                "bed_loop_beats": 32,
            },
            port=9995,
        )
        self.assertIn(("[Channel1]", "beatloop_32_activate", 1), mixxx.writes)
        self.assertIn(("[Channel1]", "loop_enabled", 0), mixxx.writes)
        self.assertEqual(mixxx.get("[Channel1]", "play"), 1)


class FilterDropExitTests(TestCase):
    @patch("hands.run_mix_plan.wait_for_next_beat")
    @patch("hands.run_mix_plan.time.sleep")
    def test_filter_drop_cuts_on_phrase_without_echo_or_sync(self, _sleep, _wait) -> None:
        mixxx = FakeMixxx()
        perform_transition(
            mixxx,
            {
                "from_deck": 1, "to_deck": 2, "transition_beats": 4,
                "technique": "filter_drop_exit", "moves": ["filter_drop_exit"],
            },
            port=9995,
        )
        self.assertEqual(mixxx.get("[Channel1]", "play"), 0)
        self.assertEqual(mixxx.get("[Channel2]", "play"), 1)
        self.assertEqual(mixxx.get("[Master]", "crossfader"), 1.0)
        self.assertIn(("[QuickEffectRack1_[Channel1]]", "super1", 0.5), mixxx.writes)
        self.assertFalse(any(group.startswith("[EffectRack1") for group, _, _ in mixxx.writes))
        self.assertNotIn(("[Channel2]", "beatsync", 1), mixxx.writes)


class RunPlanInterruptTests(TestCase):
    @patch("hands.run_mix_plan._run_events", side_effect=KeyboardInterrupt)
    @patch("hands.run_mix_plan.MixxxControl")
    def test_ctrl_c_stops_both_decks_instead_of_leaving_them_playing(
        self, mock_mixxx_control, _run_events
    ) -> None:
        mixxx = FakeMixxx()
        mock_mixxx_control.return_value.__enter__ = MagicMock(return_value=mixxx)
        mock_mixxx_control.return_value.__exit__ = MagicMock(return_value=False)

        # Should not raise -- KeyboardInterrupt is caught and handled, not
        # left to unwind as a bare traceback.
        run_plan({"events": []}, port=9995, dry_run=False, max_events=None)

        self.assertIn(("[Channel1]", "play", 0), mixxx.writes)
        self.assertIn(("[Channel2]", "play", 0), mixxx.writes)


class StartEventBpmTargetTests(TestCase):
    @patch("hands.run_mix_plan.time.sleep")
    def test_start_event_bpm_target_applies_before_play(self, _sleep) -> None:
        class RateMixxx(FakeMixxx):
            def __init__(self) -> None:
                super().__init__()
                self.values[("[Channel1]", "rate")] = 0.0
                self.values[("[Channel1]", "rateRange")] = 0.08

            def get(self, group: str, key: str) -> float:
                if (group, key) == ("[Channel1]", "bpm"):
                    rate = self.values[("[Channel1]", "rate")]
                    rate_range = self.values[("[Channel1]", "rateRange")]
                    return 100.0 * (1.0 + rate * rate_range)
                return super().get(group, key)

        mixxx = RateMixxx()
        _run_events(mixxx, [{"op": "start", "deck": 1, "bpm_target": 103.0}], {}, port=9995)
        self.assertAlmostEqual(mixxx.get("[Channel1]", "bpm"), 103.0, delta=0.5)
        # The rate bump must land before play=1, not after (no audible jump).
        rate_writes = [i for i, w in enumerate(mixxx.writes) if w[1] == "rate" and w[2] != 0.0]
        play_writes = [i for i, w in enumerate(mixxx.writes) if w[1] == "play" and w[2] == 1]
        self.assertTrue(rate_writes and play_writes)
        self.assertLess(min(rate_writes), min(play_writes))

    @patch("hands.run_mix_plan.time.sleep")
    def test_start_event_without_bpm_target_is_unaffected(self, _sleep) -> None:
        mixxx = FakeMixxx()
        _run_events(mixxx, [{"op": "start", "deck": 1}], {}, port=9995)
        self.assertIn(("[Channel1]", "play", 1), mixxx.writes)


class LoadDeckBpmTimeoutTests(TestCase):
    @patch("hands.run_mix_plan.LOAD_TIMEOUT_S", 0.02)
    @patch("hands.run_mix_plan.time.sleep")
    def test_bpm_confirmation_timeout_does_not_crash_the_set(self, _sleep) -> None:
        # A newly-added track whose analysis hasn't settled into Mixxx's own
        # cache yet can report a bpm that never matches the plan's expected
        # value -- confirmed live, 2026-07-16 (a track added earlier the
        # same session). One track's slow/flaky analysis must not raise
        # and crash the whole live set.
        class StubbornBpmMixxx(FakeMixxx):
            def __init__(self) -> None:
                super().__init__()
                # Starts unloaded so the eject-wait (v < 0.5) resolves
                # immediately; .load() below flips it, same as a real deck.
                self.values[("[Channel1]", "track_loaded")] = 0.0
                self.values[("[Channel1]", "duration")] = 200.0
                self.values[("[Channel1]", "bpm")] = 200.0  # never near expected_bpm
                self.values[("[Channel1]", "playposition")] = 0.0

            def load(self, deck: int, path: str, play: bool = False) -> None:
                self.values[("[Channel1]", "track_loaded")] = 1.0

        mixxx = StubbornBpmMixxx()
        load_deck(mixxx, 1, "/music/new_track.mp3", expected_bpm=103.176)
        # Must have proceeded past the bpm wait (cue_deck ran) rather than
        # raising TimeoutError.
        self.assertIn(("[Channel1]", "volume", 1.0), mixxx.writes)


class WaitForBeatsResubscribeTests(TestCase):
    def test_runtime_phase_guard_corrects_a_delayed_body_start(self) -> None:
        """A variable preload must not move the planned bar position.

        The plan expects the transition anchor at beat 0 modulo four. By the
        time the body counter subscribes, the live deck's first counted edge
        is beat 11. Counting 112 edges would anchor on beat 123 (position 3),
        so the live counter must stop after 109 and anchor on beat 120.
        """
        from hands.transition import wait_for_beats

        class GridAwareMixxx:
            emitted = 0

            def __init__(self, *args, **kwargs) -> None:
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args) -> None:
                return None

            def get(self, group: str, key: str) -> float:
                if key == "bpm":
                    return 120.0
                if key == "play":
                    return 1.0
                if key == "duration":
                    return 120.0
                if key == "playposition":
                    # Beat 11 on a 120 BPM grid whose first beat is at 0.
                    return 5.5 / 120.0
                return 0.0

            def subscribe(self, *args) -> None:
                return None

            def events(self):
                for _ in range(112):
                    yield {"value": 0.0}
                    type(self).emitted += 1
                    yield {"value": 1.0}

        GridAwareMixxx.emitted = 0
        with patch("hands.transition.MixxxControl", GridAwareMixxx):
            wait_for_beats(
                9995,
                "[Channel1]",
                beats=112,
                timeout_s=180.0,
                phase_anchor={
                    "grid_bpm": 120.0,
                    "first_beat_seconds": 0.0,
                    "target_beat_mod4": 0,
                    "target_beat_parity": 0,
                },
            )

        self.assertEqual(GridAwareMixxx.emitted, 109)

    @patch("hands.transition.time.sleep")
    def test_resubscribes_after_mid_ride_stream_gap(self, _sleep) -> None:
        from hands.transition import wait_for_beats

        class ProbeMixxx:
            def __init__(self, *args, **kwargs) -> None:
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args) -> None:
                return None

            def get(self, group: str, key: str) -> float:
                if key == "bpm":
                    return 120.0
                if key == "play":
                    return 1.0
                return 0.0

            def set(self, *args) -> None:
                return None

        class GapThenRecoverEvents:
            instances = 0
            subscribes = 0

            def __init__(self, *args, **kwargs) -> None:
                type(self).instances += 1
                self._n = type(self).instances

            def __enter__(self):
                return self

            def __exit__(self, *args) -> None:
                return None

            def subscribe(self, group: str, key: str) -> None:
                type(self).subscribes += 1

            def events(self):
                if self._n == 1:
                    # First subscription dies after a few beats.
                    yield {"value": 0.0}
                    yield {"value": 1.0}
                    yield {"value": 0.0}
                    yield {"value": 1.0}
                    raise TimeoutError("stream quiet")
                # Second subscription finishes the ride.
                for _ in range(4):
                    yield {"value": 0.0}
                    yield {"value": 1.0}

        GapThenRecoverEvents.instances = 0
        GapThenRecoverEvents.subscribes = 0

        class Factory:
            n = 0

            def __call__(self, *args, **kwargs):
                type(self).n += 1
                # wait_for_beats alternates probe connections and event streams.
                if type(self).n % 2 == 1:
                    return ProbeMixxx()
                return GapThenRecoverEvents()

        Factory.n = 0
        with patch("hands.transition.MixxxControl", side_effect=Factory()):
            wait_for_beats(9995, "[Channel1]", beats=4, timeout_s=30.0)

        self.assertGreaterEqual(GapThenRecoverEvents.subscribes, 2)

    @patch("hands.transition.time.sleep")
    def test_raises_if_deck_stays_stopped_after_stream_gap(self, _sleep) -> None:
        from hands.transition import wait_for_beats

        class AliveThenDead:
            calls = 0

            def __init__(self, *args, **kwargs) -> None:
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args) -> None:
                return None

            def get(self, group: str, key: str) -> float:
                if key == "bpm":
                    return 120.0
                if key == "play":
                    type(self).calls += 1
                    # Initial probe only: playing. After the stream gap, stay dead.
                    return 1.0 if type(self).calls == 1 else 0.0
                return 0.0

            def set(self, *args) -> None:
                return None

            def subscribe(self, *args) -> None:
                return None

            def events(self):
                yield {"value": 1.0}
                raise TimeoutError("stream quiet")

        AliveThenDead.calls = 0
        with patch("hands.transition.MixxxControl", AliveThenDead):
            with self.assertRaisesRegex(TimeoutError, "stopped during ride"):
                wait_for_beats(9995, "[Channel1]", beats=8, timeout_s=10.0)

    @patch("hands.transition.time.sleep")
    def test_end_of_track_during_ride_does_not_abort_the_set(self, _sleep) -> None:
        from hands.transition import wait_for_beats

        class AliveThenEndOfTrack:
            calls = 0

            def __init__(self, *args, **kwargs) -> None:
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args) -> None:
                return None

            def get(self, group: str, key: str) -> float:
                if key == "bpm":
                    return 120.0
                if key == "duration":
                    return 180.0
                if key == "playposition":
                    return 0.995
                if key == "play":
                    type(self).calls += 1
                    return 1.0 if type(self).calls == 1 else 0.0
                return 0.0

            def set(self, *args) -> None:
                return None

            def subscribe(self, *args) -> None:
                return None

            def events(self):
                yield {"value": 1.0}
                raise TimeoutError("stream quiet")

        AliveThenEndOfTrack.calls = 0
        with patch("hands.transition.MixxxControl", AliveThenEndOfTrack):
            wait_for_beats(9995, "[Channel1]", beats=121, timeout_s=10.0)

class SettleBpmTests(TestCase):
    """A track can be entered sped up and then ridden somewhere in between."""

    @patch("hands.run_mix_plan.time.sleep")
    def test_settle_bpm_stops_the_glide_part_way_home(self, _sleep) -> None:
        from hands.run_mix_plan import settle_rate

        mixxx = FakeMixxx()
        # Luchini's real case: native 83, dragged up to Keni Burke's 94 by the
        # blend, asked to ride at 90 rather than snapping all the way back.
        mixxx.values[("[Channel2]", "rate")] = 0.40
        mixxx.values[("[Channel2]", "bpm")] = 94.0
        settle_rate(mixxx, 2, steps=4, settle_bpm=90.0, native_bpm=83.0)
        rates = [value for group, key, value in mixxx.writes if key == "rate"]
        # (90-83)/(94-83) = 0.636 of the way up, so 0.40 * 0.636 = 0.2545.
        self.assertAlmostEqual(rates[-1], 0.2545, places=3)
        # Monotonic downward, never overshooting past the target.
        self.assertTrue(all(a >= b for a, b in zip(rates, rates[1:])), rates)
        self.assertGreater(rates[-1], 0.0)

    @patch("hands.run_mix_plan.time.sleep")
    def test_without_settle_bpm_it_still_goes_all_the_way_to_native(self, _sleep) -> None:
        from hands.run_mix_plan import settle_rate

        mixxx = FakeMixxx()
        mixxx.values[("[Channel2]", "rate")] = 0.40
        mixxx.values[("[Channel2]", "bpm")] = 94.0
        settle_rate(mixxx, 2, steps=4)
        rates = [value for group, key, value in mixxx.writes if key == "rate"]
        self.assertAlmostEqual(rates[-1], 0.0, places=6)

    @patch("hands.run_mix_plan.time.sleep")
    def test_a_settle_target_above_the_blend_tempo_never_speeds_up(self, _sleep) -> None:
        from hands.run_mix_plan import settle_rate

        mixxx = FakeMixxx()
        mixxx.values[("[Channel2]", "rate")] = 0.40
        mixxx.values[("[Channel2]", "bpm")] = 94.0
        # Asking for 120 on a deck already at 94 must clamp, not accelerate.
        settle_rate(mixxx, 2, steps=4, settle_bpm=120.0, native_bpm=83.0)
        rates = [value for group, key, value in mixxx.writes if key == "rate"]
        self.assertLessEqual(max(rates), 0.40 + 1e-9)


class EqAndFilterStateTests(TestCase):
    """Mixxx's EQ unity is 1.0 (parameterN_set_default reads 1.0 on every band)
    and the QuickEffect filter is neutral at 0.5 (verified live 2026-10-03)."""

    def test_reset_instrument_sets_eq_to_mixxx_unity(self) -> None:
        mixxx = FakeMixxx()
        reset_instrument(mixxx)  # type: ignore[arg-type]
        for deck in (1, 2):
            for band in (1, 2, 3):
                self.assertIn(
                    (f"[EqualizerRack1_[Channel{deck}]_Effect1]", f"parameter{band}", 1.0), mixxx.writes
                )

    def test_ctrl_c_mid_mix_reopens_filters_and_resets_eq(self) -> None:
        # Regression (2026-10-02): a mix stopped mid-blend left deck 1's filter
        # at super1 0.13 (a heavy low-pass), so the next run sounded muffled.
        mixxx = FakeMixxx()
        mixxx.values[("[QuickEffectRack1_[Channel1]]", "super1")] = 0.13
        control = MagicMock()
        control.return_value.__enter__.return_value = mixxx
        with (
            patch("hands.run_mix_plan.MixxxControl", control),
            patch("hands.source_cutoffs.prepare_plan", side_effect=lambda plan, **_: plan),
            patch("hands.run_mix_plan._run_events", side_effect=KeyboardInterrupt),
        ):
            run_plan({"events": [{"op": "reset_instrument"}], "tracks": []},
                     port=9995, dry_run=False, max_events=None)
        for deck in (1, 2):
            self.assertEqual(mixxx.values[(f"[QuickEffectRack1_[Channel{deck}]]", "super1")], 0.5)
            for band in (1, 2, 3):
                self.assertEqual(mixxx.values[(f"[EqualizerRack1_[Channel{deck}]_Effect1]", f"parameter{band}")], 1.0)


def _four_song_events() -> list[dict]:
    return [
        {"op": "reset_instrument"},
        {"op": "load", "deck": 1, "track_id": "/a.mp3", "cue_seconds": 1.0},
        {"op": "load", "deck": 2, "track_id": "/b.mp3", "cue_seconds": 2.0},
        {"op": "start", "deck": 1},
        {"op": "play_body", "deck": 1, "beats": 100, "track": "A", "track_id": "/a.mp3"},
        {"op": "preload_after_transition", "deck": 1, "track_id": "/c.mp3", "cue_seconds": 3.0},
        {"op": "transition", "from_deck": 1, "to_deck": 2, "to_track": "B", "transition_beats": 32},
        {"op": "play_body", "deck": 2, "beats": 200, "track": "B", "track_id": "/b.mp3"},
        {"op": "preload_after_transition", "deck": 2, "track_id": "/d.mp3", "cue_seconds": 4.0},
        {"op": "transition", "from_deck": 2, "to_deck": 1, "to_track": "C", "transition_beats": 24,
         "incoming_bpm_target": 99.0},
        {"op": "play_body", "deck": 1, "beats": 300, "track": "C", "track_id": "/c.mp3"},
        {"op": "transition", "from_deck": 1, "to_deck": 2, "to_track": "D", "transition_beats": 16},
        {"op": "finale", "deck": 2, "beats": 64},
        {"op": "stop_all"},
    ]


class StartAtTransitionTests(TestCase):
    def test_resumes_with_the_outgoing_song_cued_and_the_next_song_on_the_other_deck(self) -> None:
        events = _four_song_events()
        resumed = start_at_transition(events, 3)
        self.assertEqual(resumed[0], {"op": "reset_instrument"})
        self.assertEqual(resumed[1], {"op": "load", "deck": 1, "track_id": "/c.mp3", "cue_seconds": 3.0})
        self.assertEqual(resumed[2], {"op": "load", "deck": 2, "track_id": "/d.mp3", "cue_seconds": 4.0})
        self.assertEqual(resumed[3]["op"], "start")
        self.assertEqual(resumed[3]["deck"], 1)
        # The full mix holds C at the bridge tempo from its blend on.
        self.assertEqual(resumed[3]["bpm_target"], 99.0)
        # C's ride is counted after its 24-beat blend in; that blend is skipped.
        self.assertEqual(resumed[4]["beats"], 324)
        self.assertEqual(resumed[5:], events[11:])
        self.assertEqual(events[10]["beats"], 300)

    def test_second_transition_uses_the_first_load_as_its_cue(self) -> None:
        events = _four_song_events()
        resumed = start_at_transition(events, 2)
        self.assertEqual(resumed[1], {"op": "load", "deck": 2, "track_id": "/b.mp3", "cue_seconds": 2.0})
        self.assertEqual(resumed[2], {"op": "load", "deck": 1, "track_id": "/c.mp3", "cue_seconds": 3.0})
        self.assertNotIn("bpm_target", resumed[3])
        self.assertEqual(resumed[4]["beats"], 232)
        self.assertEqual(resumed[5:], events[8:])

    def test_first_transition_is_the_whole_plan_and_out_of_range_refuses(self) -> None:
        events = _four_song_events()
        self.assertEqual(start_at_transition(events, 1), events)
        for number in (0, 4):
            with self.assertRaises(ValueError):
                start_at_transition(events, number)

    def test_a_planned_skip_handoff_keeps_its_place_in_the_song(self) -> None:
        events = _four_song_events()
        events[10]["handoff"] = {"to_deck": 2, "after_beats": 50, "blend_beats": 4}
        resumed = start_at_transition(events, 3)
        self.assertEqual(resumed[4]["handoff"]["after_beats"], 74)
        self.assertEqual(events[10]["handoff"]["after_beats"], 50)

    def test_explicit_performances_refuse_start_at(self) -> None:
        with self.assertRaises(ValueError):
            run_plan({"performance": {}, "events": []}, port=9995, dry_run=True, max_events=None, start_at=2)
