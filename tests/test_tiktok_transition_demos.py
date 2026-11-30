from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from docs.live_experiments import tiktok_transitions as demos
from hands.live_kit import Track


class TikTokTransitionDemoTests(TestCase):
    def test_reuses_existing_control_api_without_starting_mixxx(self):
        with (patch.object(demos, "discover_mixxx_control_port", return_value=10057) as discover,
              patch.object(demos.subprocess, "run") as launch):
            self.assertEqual(demos.ready_mixxx_port(None), 10057)
        discover.assert_called_once_with(explicit=None)
        launch.assert_not_called()

    def test_starts_installed_patched_app_when_mixxx_is_closed(self):
        with (patch.object(demos, "discover_mixxx_control_port", side_effect=demos.MixxxNotRunning),
              patch.object(demos, "MIXXX_APP") as app,
              patch.object(demos.subprocess, "run") as launch,
              patch.object(demos, "validates_mixxx_control", return_value=True) as ping):
            app.is_dir.return_value = True
            app.__str__.return_value = "/Applications/Mixxx.app"
            self.assertEqual(demos.ready_mixxx_port(10057), 10057)
        launch.assert_called_once_with(
            ["open", "-a", "/Applications/Mixxx.app", "--args", "--control-api-port", "10057"],
            check=True,
        )
        ping.assert_called_once_with(10057)

    def test_does_not_replace_running_mixxx_without_control_api(self):
        with (patch.object(demos, "discover_mixxx_control_port", side_effect=demos.MixxxControlUnavailable),
              patch.object(demos.subprocess, "run") as launch):
            with self.assertRaisesRegex(demos.MixxxControlUnavailable, "Quit Mixxx and reopen"):
                demos.ready_mixxx_port(None)
        launch.assert_not_called()

    def test_json_rejects_recording_options(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "demo.json"
            path.write_text('{"version": 1, "ramp": {}, "record": true}')
            with self.assertRaisesRegex(ValueError, "version-1"):
                demos.read_plan(path)

    def test_live_demo_leaves_an_active_recording_alone(self):
        mixxx = Mock()
        mixxx.get.return_value = 2
        plan = demos.DemoPlan(Track("Artist", "A", 88, 0), Track("Artist", "B", 93, 0),
                              0, 4, 16, 40, demos.Ramp(16, 4))
        with patch.object(demos, "MixxxControl") as connection:
            connection.return_value.__enter__.return_value = mixxx
            with self.assertRaisesRegex(RuntimeError, "active Mixxx recording"):
                demos.audition(plan, 9995)
        mixxx.get.assert_called_once_with("[Recording]", "status")
        mixxx.set.assert_not_called()
        mixxx.load.assert_not_called()

    def test_live_demo_refuses_a_playing_deck_but_not_a_loaded_stopped_one(self):
        plan = demos.DemoPlan(Track("Artist", "A", 88, 0), Track("Artist", "B", 93, 0),
                              0, 4, 16, 40, demos.Ramp(16, 4))

        def state(playing):
            return lambda group, key: {"status": 0, "play": playing, "track_loaded": 1}[key]

        mixxx = Mock()
        mixxx.get.side_effect = state(1)
        with patch.object(demos, "MixxxControl") as connection:
            connection.return_value.__enter__.return_value = mixxx
            with self.assertRaisesRegex(RuntimeError, "Stop decks 1 and 2"):
                demos.audition(plan, 9995)
        mixxx.set.assert_not_called()

        mixxx = Mock()
        mixxx.get.side_effect = state(0)
        with (patch.object(demos, "MixxxControl") as connection,
              patch.object(demos, "Live", side_effect=StopIteration("reached deck setup"))):
            connection.return_value.__enter__.return_value = mixxx
            with self.assertRaisesRegex(StopIteration, "reached deck setup"):
                demos.audition(plan, 9995)


class HookSwapTests(TestCase):
    """The incoming song comes up under the outgoing build; its hook lands on the outgoing hook."""

    OUT, IN = Track("Artist", "A", 100.0, 0.0), Track("Artist", "B", 100.0, 10.0)   # 0.6 s per beat
    SWAP = demos.Swap(mid_cut=0.45, mid_swap_beat=16, low_swap_beat=24)

    def run_swap(self):
        from tests.test_live_kit import ClockMixxx

        seen = []

        class Recorder(ClockMixxx):
            def set(inner, group, key, value):
                super().set(group, key, value)
                seen.append((self.IN.beat_at(inner.seconds.get("[Channel2]", 0.0)), group, key, value))

        mixxx = Recorder(step=0.03)
        mixxx.values[("[Channel2]", "play")] = 1.0
        mixxx.cue(2, self.IN.at(demos.BLEND_START))
        plan = demos.DemoPlan(self.OUT, self.IN, 0, 16, 32, 64, self.SWAP)
        with patch.object(demos.time, "sleep", lambda _s: None), patch("builtins.print"):
            demos.hook_swap(demos.Live(mixxx), plan, self.SWAP)
        return mixxx, seen

    def test_swap_ends_with_the_incoming_song_alone_at_full_range(self):
        mixxx, _seen = self.run_swap()
        eq1, eq2 = demos.eq_group(1), demos.eq_group(2)
        self.assertEqual(mixxx.values[("[Channel2]", "volume")], 1.0)
        self.assertEqual(mixxx.values[("[Channel1]", "volume")], 0.0)
        self.assertEqual(mixxx.values[("[Channel1]", "play")], 0)
        self.assertEqual((mixxx.values[(eq2, "parameter1")], mixxx.values[(eq2, "parameter2")]), (1.0, 1.0))
        self.assertEqual(mixxx.values[(eq1, "parameter1")], 0.0)

    def test_incoming_bass_stays_out_and_outgoing_stays_whole_until_their_swaps(self):
        _mixxx, seen = self.run_swap()
        eq1, eq2 = demos.eq_group(1), demos.eq_group(2)
        for beat, group, key, value in seen:
            if beat < self.SWAP.low_swap_beat:
                if (group, key) == (eq2, "parameter1"):
                    self.assertEqual(value, 0.0, beat)
                if (group, key) == (eq1, "parameter1"):
                    self.assertEqual(value, 1.0, beat)
            if beat < self.SWAP.mid_swap_beat:
                if (group, key) == (eq2, "parameter2"):
                    self.assertEqual(value, self.SWAP.mid_cut, beat)
                if (group, key) == ("[Channel1]", "volume"):
                    self.assertEqual(value, 1.0, beat)

    def test_both_channel_faders_move_no_faster_than_a_sweep_per_sixteen_counts(self):
        _mixxx, seen = self.run_swap()
        for channel in ("[Channel1]", "[Channel2]"):
            moves = [(beat, value) for beat, group, key, value in seen if (group, key) == (channel, "volume")]
            for (b0, v0), (b1, v1) in zip(moves, moves[1:]):
                if b1 > b0 and b1 <= 32.25:          # the final stop() zeroes an already silent fader
                    self.assertLessEqual(abs(v1 - v0) / (b1 - b0), 1 / 16 + 1e-6, (channel, b0, b1))

    def test_plan_needs_a_fade_in_and_a_fade_out_of_sixteen_counts_each(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "a.mp3").write_bytes(b"a")
            (root / "b.mp3").write_bytes(b"b")

            def plan(blend, swap):
                from hashlib import sha256
                source = lambda name: {"artist": "X", "title": name, "file": f"{name}.mp3", "bpm": 100, "first_beat_seconds": 0,
                                       "sha256": sha256(name.encode()).hexdigest()}
                path = root / "plan.json"
                path.write_text(__import__("json").dumps({
                    "version": 1, "music_root": ".", "outgoing": source("a"), "incoming": source("b"),
                    "start_beat": 0, "handoff_beat": 16, "blend_beats": blend, "fade_beat": blend + 32, "swap": swap}))
                return path

            good = demos.read_plan(plan(32, {"mid_cut": 0.45, "mid_swap_beat": 16, "low_swap_beat": 24}))
            self.assertEqual(good.effect, demos.Swap(0.45, 16, 24))
            with self.assertRaisesRegex(ValueError, "at least 32 blend_beats"):
                demos.read_plan(plan(16, {"mid_cut": 0.45, "mid_swap_beat": 16, "low_swap_beat": 24}))
            with self.assertRaisesRegex(ValueError, "before the hook"):
                demos.read_plan(plan(32, {"mid_cut": 0.45, "mid_swap_beat": 16, "low_swap_beat": 32}))
            with self.assertRaisesRegex(ValueError, "low_swap_beat"):
                demos.read_plan(plan(32, {"mid_cut": 0.45, "mid_swap_beat": 16, "low_swap_beat": 20}))


class VirtualMixxx:
    """Decks advance with one shared virtual clock, so waits and time limits behave as live."""

    def __init__(self, duration: float = 300.0):
        self.now, self.duration = 0.0, duration
        self.values: dict[tuple[str, str], float] = {}
        self.cued: dict[str, float] = {}
        self.started: dict[str, float] = {}

    def seconds(self, group: str) -> float:
        playing = self.values.get((group, "play"), 0.0) >= 0.5
        speed = self.values.get((group, "rate_ratio"), 1.0) or 1.0
        raw = self.cued.get(group, 0.0) + ((self.now - self.started[group]) * speed if playing else 0.0)
        rate = self.values.get((group, "track_samplerate"), 44100.0)
        if rate and self.values.get((group, "loop_enabled"), 0.0) >= 0.5:
            start = self.values[(group, "loop_start_position")] / 2 / rate
            length = self.values[(group, "loop_end_position")] / 2 / rate - start
            if raw >= start + length:
                raw = start + (raw - start) % length
        return raw

    def get(self, group: str, key: str) -> float:
        if key == "duration":
            return self.duration
        if key == "playposition":
            return self.seconds(group) / self.duration
        return self.values.get((group, key), 44100.0 if key == "track_samplerate" else 0.0)

    def set(self, group: str, key: str, value: float) -> None:
        if key == "playposition":
            self.cued[group], self.started[group] = value * self.duration, self.now
        elif key in ("play", "rate_ratio"):
            self.cued[group], self.started[group] = self.seconds(group), self.now
        if key == "reloop_toggle":
            self.values[(group, "loop_enabled")] = 1.0
        if key != "playposition":
            self.values[(group, key)] = value

    def sleep(self, seconds: float) -> None:
        self.now += seconds


class LaunchTests(TestCase):
    def test_a_sixteen_count_lead_in_does_not_trip_the_stall_limit(self):
        # Heard live 2026-11-29: a 16-count lead-in (9.8 s) hit the fixed 8 s limit and
        # the audition stopped with "Mixxx clock stalled" although the deck was playing.
        outgoing, incoming = Track("Artist", "A", 97.86, 0.0), Track("Artist", "B", 98.12, 10.0)
        plan = demos.DemoPlan(outgoing, incoming, 0, 16, 32, 64, demos.Swap(0.45, 16, 24))
        mixxx = VirtualMixxx()
        mixxx.set("[Channel2]", "playposition", incoming.at(0) / mixxx.duration)
        mixxx.set("[Channel1]", "play", 1)
        live = demos.Live(mixxx)
        with (patch.object(demos.time, "sleep", mixxx.sleep), patch.object(demos.time, "monotonic", lambda: mixxx.now),
              patch("builtins.print")):
            demos.launch_incoming(live, plan, lambda: outgoing.beat_at(live.pos(1)), plan.handoff_beat)
        self.assertEqual(mixxx.values[("[Channel2]", "play")], 1)
        self.assertAlmostEqual(outgoing.beat_at(mixxx.seconds("[Channel1]")) - 16,
                               incoming.beat_at(mixxx.seconds("[Channel2]")), delta=0.05)

    def test_a_deck_that_really_stops_still_ends_the_audition(self):
        outgoing, incoming = Track("Artist", "A", 97.86, 0.0), Track("Artist", "B", 98.12, 10.0)
        plan = demos.DemoPlan(outgoing, incoming, 0, 16, 32, 64, demos.Swap(0.45, 16, 24))
        mixxx = VirtualMixxx()                      # deck 1 never starts
        live = demos.Live(mixxx)
        with (patch.object(demos.time, "sleep", mixxx.sleep), patch.object(demos.time, "monotonic", lambda: mixxx.now),
              patch("builtins.print")):
            with self.assertRaisesRegex(TimeoutError, "stalled"):
                demos.launch_incoming(live, plan, lambda: outgoing.beat_at(live.pos(1)), plan.handoff_beat)

    def launch_after_one_late_start(self, keep_landing, LATE=0.3):
        outgoing, incoming = Track("Artist", "A", 100.0, 0.0), Track("Artist", "B", 100.0, 10.0)
        plan = demos.DemoPlan(outgoing, incoming, 0, 16, 32, 64, demos.Swap(0.45, 16, 24))

        class LateOnce(VirtualMixxx):
            late = LATE                                  # the first Play lands this late

            def set(inner, group, key, value):
                if (group, key, value) == ("[Channel2]", "play", 1) and inner.late:
                    inner.now, inner.late = inner.now + inner.late, 0.0
                super().set(group, key, value)

        mixxx = LateOnce()
        mixxx.set("[Channel2]", "playposition", incoming.at(0) / mixxx.duration)
        mixxx.set("[Channel1]", "play", 1)
        live = demos.Live(mixxx)
        with (patch.object(demos.time, "sleep", mixxx.sleep), patch.object(demos.time, "monotonic", lambda: mixxx.now),
              patch("builtins.print")):
            entry = demos.launch_incoming(live, plan, lambda: outgoing.beat_at(live.pos(1)), plan.handoff_beat,
                                          keep_landing=keep_landing)
        return entry, outgoing.beat_at(mixxx.seconds("[Channel1]")) - incoming.beat_at(mixxx.seconds("[Channel2]"))

    def test_a_hook_swap_retry_enters_one_bar_in_so_the_hook_still_lands_on_the_hook(self):
        # Heard live 2026-11-29: the first launch missed, the retry started the whole intro
        # one bar late, and the incoming hook landed a bar after the outgoing hook.
        entry, outgoing_minus_incoming = self.launch_after_one_late_start(keep_landing=True)
        self.assertEqual(entry, 4.0)
        self.assertAlmostEqual(outgoing_minus_incoming, 16.0, delta=0.05)   # the planned alignment

    def test_a_small_miss_is_bent_into_time_while_silent_without_losing_a_bar(self):
        # Heard live 2026-11-29: launches landed -62 to +20 ms and half of them cost a bar.
        for late in (0.055, 0.02, 0.09):
            entry, outgoing_minus_incoming = self.launch_after_one_late_start(keep_landing=True, LATE=late)
            self.assertEqual(entry, 0.0, late)
            self.assertAlmostEqual(outgoing_minus_incoming, 16.0, delta=0.012 * 100 / 60, msg=late)   # within 12 ms

    def test_ramp_and_scratch_retries_still_restart_the_intro_one_bar_later(self):
        entry, outgoing_minus_incoming = self.launch_after_one_late_start(keep_landing=False)
        self.assertEqual(entry, 0.0)
        self.assertAlmostEqual(outgoing_minus_incoming, 20.0, delta=0.05)


class PreviewAndRedropTests(TestCase):
    """Scratch-out first pass: the incoming intro rides, spins back, and is cued to drop again."""

    def test_preview_rides_then_leaves_the_incoming_deck_silent_and_cued_for_the_redrop(self):
        outgoing, incoming = Track("Artist", "A", 93.0, 0.0), Track("Artist", "B", 93.0, 5.0)
        scratch = demos.Scratch(1.1, (19.5, 27.0), 0.42, preview_beats=16, preview_gain=0.8)
        plan = demos.DemoPlan(outgoing, incoming, 4, 8, 16, 40, scratch)
        heard = []

        class Recorder(VirtualMixxx):
            def set(inner, group, key, value):
                super().set(group, key, value)
                if (group, key) == ("[Channel2]", "volume"):
                    heard.append((outgoing.beat_at(inner.seconds("[Channel1]")), value))

        mixxx = Recorder()
        mixxx.set("[Channel1]", "playposition", outgoing.at(4) / mixxx.duration)
        mixxx.set("[Channel2]", "playposition", incoming.at(0) / mixxx.duration)
        mixxx.set("[Channel1]", "play", 1)
        live = demos.Live(mixxx)
        with (patch.object(demos.time, "sleep", mixxx.sleep), patch.object(demos.time, "monotonic", lambda: mixxx.now),
              patch("builtins.print")):
            target = demos.preview_and_reset(live, plan, scratch)
        self.assertEqual(target, 8 + 16 + 4)                      # preview, then one bar alone
        self.assertEqual(mixxx.values[("[Channel2]", "play")], 0)
        self.assertEqual(mixxx.values[("[Channel2]", "volume")], 0)
        self.assertEqual(mixxx.values[("[Channel2]", "scratch2_enable")], 0)
        self.assertAlmostEqual(mixxx.seconds("[Channel2]"), incoming.at(0), places=6)
        self.assertLess(outgoing.beat_at(mixxx.seconds("[Channel1]")), target - 0.5)   # time left to launch
        riding = [value for beat, value in heard if beat <= 22]   # fader open from just after the one
        self.assertEqual(riding[-1], 0.8)
        self.assertLess(max(beat for beat, value in heard if beat <= 22), 9)
        gap = [value for beat, value in heard if 24.2 <= beat < 26.4]
        self.assertTrue(all(value == 0 for value in gap), gap)    # outgoing record alone before the scratch-in

    def test_plain_scratch_plan_has_no_preview(self):
        self.assertEqual(demos.Scratch(1.1, (19.5,), 0.42).preview_beats, 0)


class CatchAndDropTests(TestCase):
    """Baby-scratch tease, a silent phase-checked run-up, the drop on the one, a gentle exit."""

    def run_drop(self):
        outgoing, incoming = Track("Artist", "A", 90.0, 0.0), Track("Artist", "B", 90.0, 1.0)
        drop = demos.Drop(run_up_beats=4, offsets=(-2.5, -1.5), gain=0.5)
        plan = demos.DemoPlan(outgoing, incoming, 288, 304, 16, 52, drop)
        events = []

        class Recorder(VirtualMixxx):
            def set(inner, group, key, value):
                super().set(group, key, value)
                events.append((outgoing.beat_at(inner.seconds("[Channel1]")), group, key, value))

        mixxx = Recorder(duration=400.0)
        mixxx.set("[Channel1]", "playposition", outgoing.at(288) / mixxx.duration)
        mixxx.set("[Channel2]", "playposition", incoming.at(0) / mixxx.duration)
        mixxx.set("[Channel1]", "volume", 1.0)
        mixxx.set("[Channel1]", "play", 1)
        live = demos.Live(mixxx)
        with (patch.object(demos.time, "sleep", mixxx.sleep), patch.object(demos.time, "monotonic", lambda: mixxx.now),
              patch("builtins.print")):
            demos.catch_and_drop(live, plan, drop)
        return mixxx, events, incoming

    def test_incoming_is_silent_through_the_run_up_and_opens_on_the_one(self):
        mixxx, events, _incoming = self.run_drop()
        volume = [(beat, value) for beat, group, key, value in events if (group, key) == ("[Channel2]", "volume")]
        before_the_one = [value for beat, value in volume if beat < 307.9]
        self.assertEqual(before_the_one[-1], 0)                                # closed going into the run-up
        self.assertFalse([value for beat, value in volume if 303.2 <= beat < 307.9 and value > 0])
        opened = min(beat for beat, value in volume if beat > 304 and value == 1.0)
        self.assertAlmostEqual(opened, 308.0, delta=0.06)                     # within about 40 ms of the one
        self.assertEqual(mixxx.values[(demos.eq_group(2), "parameter1")], 1.0)  # full bass for the drop
        self.assertEqual(mixxx.values[("[Channel2]", "scratch2_enable")], 0)

    def test_teases_stay_below_full_level_and_end_before_the_run_up(self):
        _mixxx, events, _incoming = self.run_drop()
        teases = [(beat, value) for beat, group, key, value in events
                  if (group, key) == ("[Channel2]", "volume") and beat < 303.2]
        self.assertEqual(max(value for _beat, value in teases), 0.5)
        self.assertEqual(teases[-1][1], 0)

    def test_outgoing_song_fades_over_sixteen_counts_after_the_drop(self):
        mixxx, events, _incoming = self.run_drop()
        fade = [(beat, value) for beat, group, key, value in events
                if (group, key) == ("[Channel1]", "volume") and beat > 304]
        self.assertGreater(min(beat for beat, value in fade if value == 0), 308 + 16)
        for (b0, v0), (b1, v1) in zip(fade, fade[1:]):
            if b1 > b0 and v1 > 0:
                self.assertLessEqual(abs(v1 - v0) / (b1 - b0), 1 / 16 + 1e-6)
        self.assertEqual(mixxx.values[("[Channel1]", "play")], 0)
        self.assertEqual(mixxx.values[(demos.eq_group(1), "parameter1")], 0.0)


def virtual_session(outgoing, incoming, start_beat, recorder=None):
    """A virtual Mixxx with deck 1 playing from start_beat and deck 2 cued at its entry."""
    mixxx = (recorder or VirtualMixxx)(duration=400.0)
    for deck in (1, 2):
        mixxx.values[(f"[Channel{deck}]", "track_samplerate")] = 44100.0
    mixxx.set("[Channel1]", "playposition", outgoing.at(start_beat) / mixxx.duration)
    mixxx.set("[Channel2]", "playposition", incoming.at(0) / mixxx.duration)
    mixxx.set("[Channel1]", "volume", 1.0)
    mixxx.set("[Channel1]", "play", 1)
    return mixxx


def on_virtual_clock(mixxx):
    from contextlib import ExitStack
    stack = ExitStack()
    stack.enter_context(patch.object(demos.time, "sleep", mixxx.sleep))
    stack.enter_context(patch.object(demos.time, "monotonic", lambda: mixxx.now))
    stack.enter_context(patch("builtins.print"))
    return stack


class LaunchOffsetTests(TestCase):
    def test_one_reading_a_buffer_apart_does_not_decide_the_launch(self):
        # Heard live 2026-11-29: about half the launches retried a bar late on single
        # readings of -32 to -55 ms although the blends that followed were in time.
        incoming = Track("Artist", "B", 120.0, 0.0)               # 0.5 s per beat
        late = iter([0.0, 0.0, 0.0, 0.0, 0.046, 0.0, 0.0, 0.0, 0.0, 0.0])   # one outgoing read lags a buffer
        live = Mock()
        live.pos.return_value = 0.25
        with patch.object(demos.time, "sleep", lambda _s: None):
            offset = demos.launch_offset(live, incoming, lambda: 16.5 - next(late) * 2, 16.0, 0.0)
        self.assertAlmostEqual(offset, 0.0, places=6)


class PlainBlendTests(TestCase):
    OUT, IN = Track("Artist", "A", 100.0, 0.0), Track("Artist", "B", 100.0, 10.0)

    def run_blend(self, style):
        writes = []

        class Recorder(VirtualMixxx):
            def set(inner, group, key, value):
                super().set(group, key, value)
                writes.append((self.IN.beat_at(inner.seconds("[Channel2]")), group, key, value))

        mixxx = virtual_session(self.OUT, self.IN, 0, Recorder)
        mixxx.set("[Channel2]", "play", 1)
        plan = demos.DemoPlan(self.OUT, self.IN, 0, 16, 32, 64, demos.Blend(style))
        with on_virtual_clock(mixxx):
            demos.plain_blend(demos.Live(mixxx), plan, plan.effect)
        return mixxx, writes

    def assert_gentle(self, writes):
        for channel in ("[Channel1]", "[Channel2]"):
            moves = [(beat, value) for beat, group, key, value in writes if (group, key) == (channel, "volume")]
            for (b0, v0), (b1, v1) in zip(moves, moves[1:]):
                if b1 > b0 and b1 <= 32.25:
                    self.assertLessEqual(abs(v1 - v0) / (b1 - b0), 1 / 16 + 1e-6, (channel, b0, b1))

    def test_volume_only_blend_never_touches_the_bass_trade(self):
        mixxx, writes = self.run_blend("volume_only")
        self.assertEqual((mixxx.values[("[Channel1]", "volume")], mixxx.values[("[Channel2]", "volume")]), (0.0, 1.0))
        self.assertFalse([w for w in writes if w[1] == demos.eq_group(1)])            # outgoing EQ untouched
        self.assertTrue(all(value == 1.0 for _b, group, _k, value in writes if group == demos.eq_group(2)))
        self.assert_gentle(writes)

    def test_bass_swap_trades_the_bass_gradually_around_the_middle(self):
        mixxx, writes = self.run_blend("bass_swap")
        eq1, eq2 = demos.eq_group(1), demos.eq_group(2)
        incoming_low = [(beat, value) for beat, group, key, value in writes if (group, key) == (eq2, "parameter1")]
        self.assertTrue(all(value == 0.0 for beat, value in incoming_low if beat < 12))
        self.assertTrue(any(0.2 < value < 0.8 for beat, value in incoming_low if 12 < beat < 20))   # a ramp, not a switch
        self.assertEqual((mixxx.values[(eq2, "parameter1")], mixxx.values[(eq1, "parameter1")]), (1.0, 0.0))
        self.assertEqual((mixxx.values[("[Channel1]", "volume")], mixxx.values[("[Channel2]", "volume")]), (0.0, 1.0))
        self.assert_gentle(writes)


class LoopChopTests(TestCase):
    def test_vocal_loop_opens_only_on_the_pattern_and_ends_closed(self):
        outgoing, incoming = Track("Artist", "A", 90.0, 0.0), Track("Artist", "B", 90.0, 1.0)
        chop = demos.Chop(source_beat=304, at=20, beats=8, pattern="x.x.x..xx.x.x.x.", gain=0.6)
        plan = demos.DemoPlan(outgoing, incoming, 288, 296, 16, 48, chop)
        opened = []

        class Recorder(VirtualMixxx):
            def set(inner, group, key, value):
                super().set(group, key, value)
                if (group, key) == ("[Channel1]", "volume") and value > 0:
                    opened.append(incoming.beat_at(inner.seconds("[Channel2]")))

        mixxx = virtual_session(outgoing, incoming, 288, Recorder)
        mixxx.set("[Channel1]", "play", 0)
        mixxx.set("[Channel1]", "volume", 0.0)
        opened.clear()
        mixxx.set("[Channel2]", "playposition", incoming.at(19) / mixxx.duration)
        mixxx.set("[Channel2]", "play", 1)
        with on_virtual_clock(mixxx):
            demos.loop_chops(demos.Live(mixxx), plan, chop)
        self.assertTrue(opened)
        for beat in opened:
            sixteenth = round((beat - 20) * 4)
            self.assertAlmostEqual(beat, 20 + sixteenth / 4, delta=0.03)
            self.assertEqual(chop.pattern[sixteenth % 16], "x", beat)
        self.assertEqual(mixxx.values[("[Channel1]", "volume")], 0)
        self.assertEqual(mixxx.values[("[Channel1]", "play")], 0)
        self.assertEqual(mixxx.values[(demos.eq_group(1), "parameter1")], 0.0)
        loop = mixxx.values[("[Channel1]", "loop_end_position")] - mixxx.values[("[Channel1]", "loop_start_position")]
        self.assertAlmostEqual(loop / 2 / 44100, 60 / 90, places=3)                  # exactly one beat


class RampCutTests(TestCase):
    def test_cuts_start_at_their_count_and_the_loop_is_open_when_the_ramp_settles(self):
        outgoing, incoming = Track("Artist", "A", 88.0, 0.0), Track("Artist", "B", 100.0, 0.0)
        ramp = demos.Ramp(beats=32, loop_beats=4, cut_from=24, cut_pattern="x.x.xxx.")
        plan = demos.DemoPlan(outgoing, incoming, 24, 28, 16, 40, ramp)
        mixxx = virtual_session(outgoing, incoming, 24)
        live = demos.Live(mixxx)
        cuts = []
        original = mixxx.set

        def record(group, key, value):
            original(group, key, value)
            if (group, key) == ("[Channel1]", "volume"):
                cuts.append((clock_holder[0].read() if clock_holder else -1, value))

        clock_holder = []
        real_clock = demos.LoopClock

        def capture(*args):
            clock_holder.append(real_clock(*args))
            return clock_holder[0]

        with on_virtual_clock(mixxx), patch.object(mixxx, "set", record), patch.object(demos, "LoopClock", capture):
            demos.ramp_in_loop(live, plan, ramp)
        self.assertTrue(all(count >= 24 - 0.01 for count, _value in cuts))            # untouched before count 24
        self.assertIn(0.0, [value for _count, value in cuts])
        self.assertEqual(cuts[-1][1], 1.0)
        self.assertAlmostEqual(mixxx.values[("[Channel1]", "rate_ratio")], 100 / 88, places=6)

    def test_plain_ramp_never_moves_the_fader(self):
        outgoing, incoming = Track("Artist", "A", 88.0, 0.0), Track("Artist", "B", 93.0, 0.0)
        ramp = demos.Ramp(beats=16, loop_beats=4)
        plan = demos.DemoPlan(outgoing, incoming, 24, 28, 16, 40, ramp)
        mixxx = virtual_session(outgoing, incoming, 24)
        writes = []
        original = mixxx.set
        with on_virtual_clock(mixxx), patch.object(mixxx, "set", lambda g, k, v: (writes.append((g, k)), original(g, k, v))):
            demos.ramp_in_loop(demos.Live(mixxx), plan, ramp)
        self.assertNotIn(("[Channel1]", "volume"), writes)


class WholeAuditionTests(TestCase):
    """Every plan kind runs start to finish on the virtual deck. On 2026-11-29 two new kinds
    crashed in the set-up code that only the whole audition reaches."""

    OUT, IN = Track("Artist", "A", 92.0, 0.2), Track("Artist", "B", 93.0, 5.0)
    KINDS = {
        "ramp with cuts": (4, 8, 16, 40, demos.Ramp(16, 4, 8, "x.x.xxx.")),
        "scratch-out": (4, 8, 16, 40, demos.Scratch(1.1, (19.5, 27.0), 0.42)),
        "scratch-out with preview": (4, 8, 16, 40, demos.Scratch(1.1, (19.5, 27.0), 0.42, 16, 0.8)),
        "hook swap": (0, 16, 32, 64, demos.Swap(0.45, 16, 24)),
        "catch and drop": (0, 16, 16, 52, demos.Drop(4, (-2.5, -1.5), 0.5)),
        "faders-only blend": (0, 16, 32, 64, demos.Blend("volume_only")),
        "bass-swap blend": (0, 16, 32, 64, demos.Blend("bass_swap")),
        "loop chops": (0, 8, 16, 48, demos.Chop(24.0, 20, 8, "x.x.x..xx.x.x.x.", 0.6)),
    }

    def test_each_kind_finishes_and_leaves_both_decks_stopped_and_silent(self):
        for name, (start, handoff, blend, fade, effect) in self.KINDS.items():
            with self.subTest(kind=name):
                outgoing, incoming = Track("Artist", "A", 92.0, 0.2), Track("Artist", "B", 93.0, 5.0)
                outgoing._path, incoming._path = "/music/a.mp3", "/music/b.mp3"
                mixxx = VirtualMixxx(duration=300.0)

                def load(control, deck, path, cue_seconds=None, expected_bpm=None, **_):
                    control.set(f"[Channel{deck}]", "play", 0)
                    control.set(f"[Channel{deck}]", "playposition", cue_seconds / control.duration)
                    control.set(f"[Channel{deck}]", "track_loaded", 1)

                plan = demos.DemoPlan(outgoing, incoming, start, handoff, blend, fade, effect)
                with (on_virtual_clock(mixxx), patch.object(demos, "MixxxControl") as connection,
                      patch("hands.live_kit.load_deck", load)):
                    connection.return_value.__enter__.return_value = mixxx
                    demos.audition(plan, 9995)
                for deck in (1, 2):
                    self.assertEqual(mixxx.values[(f"[Channel{deck}]", "play")], 0, name)
                    self.assertEqual(mixxx.values[(f"[Channel{deck}]", "volume")], 0, name)
                    self.assertEqual(mixxx.values[(f"[Channel{deck}]", "eject")], 1, name)
                self.assertGreater(mixxx.now, 20, name)                      # it really played through
