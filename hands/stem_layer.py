"""Play one vocal over one instrumental, live in Mixxx, for the vocal's length.

The plan comes from brain.stem_layer_plan (measured snare timing in source
seconds; nothing rendered). Deck 1 plays the instrumental (bed) from its cue
at the vocal's tempo with keylock on; the vocal plays at its own speed on
deck 2, so the voice is never time-stretched. The crossfader sits at center
(additive curve: both decks at full) for the whole layer, not a crossfade.

Timing: both records carry beat maps (brain.stem_layer_plan), so the plan
knows where every beat really falls, even on a drifting, live-drummed record.
The vocal deck starts off the instrumental's audio-callback source clock one
bar before its first word. From then on the instrumental's deck rides its
tempo slider 20 times a second (feed-forward from both beat maps plus a
gentle correction), the way a DJ rides the pitch, so its snares stay on the
vocal's. After the last word the instrumental fades over 16 beats (gentle,
never a cut), or with --ending play_out it plays on to the end of its own
recording at the same level and tempo.

The instrumental is steered only while there is a vocal to follow. From the
last word of a whole vocal track it holds the tempo it had been running
(its average over the last eight seconds): a vocal deck that has reached the
end of its file stops, and following a stopped deck drags the instrumental
3% slow (heard and measured 2026-11-29: 77.9 down to 74.4 BPM).

--tempo-mode says whose tempo the layer runs at: match_vocal (default; the
voice is never stretched), match_instrumental (the vocal deck is slowed or
sped with the pitch held) or compromise (both move to a tempo in between).

    python -m hands.stem_layer --vocal TRACK_ID --bed TRACK_ID [--vocal-from 20.5]
        [--count-shift 2] [--lead-bars 8] [--vocal-level-db -4] [--ending play_out]
        [--tempo-mode compromise] [--port 9995] [--dry-run]
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from collections import deque
from pathlib import Path

from hands.mixxx_control import DEFAULT_PORT, MixxxControl

BED_DECK = 1
VOCAL_DECK = 2
EQ_KEYS = {"low": "parameter1", "mid": "parameter2", "high": "parameter3"}
REPO_ROOT = Path(__file__).resolve().parents[1]


class LayerRefused(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(message)


RATE_RANGE = 0.08          # +/-8% on the instrumental's tempo slider
MAX_CORRECTION = 0.03      # the follower never moves more than 3% off the feed-forward
STEM_COUNT = 4             # Mixxx stem decks: drums, bass, other, vocals
STEM_WAIT_S = 6.0          # how long a loaded stem file may take to report its stems
FOLLOW_GAIN = 0.4          # speed correction per beat of error: ~2 s time constant
FOLLOW_INTERVAL_S = 0.05
HOLD_AVERAGE_S = 8.0       # the held tempo is the average the instrumental ran at over this long
PLAY_OUT_TAIL_S = 0.3      # stop this close to the end of the instrumental's recording
# Inside a running mix the instrumental is already sounding, so nothing about it may jump.
IN_MIX_SETUP_BEATS = 2.0   # the vocal deck is ready at least this long before its first beat
IN_MIX_SLEW_PER_S = 0.01   # a sounding instrumental moves towards the layer's tempo 1% a second
IN_MIX_RETURN_PER_S = 0.005  # and back to its own tempo afterwards at half that
IN_MIX_LEVEL_SECONDS = 4.0 # its gain and mids move over this long, both ways
IN_MIX_RESERVE_BEATS = 48  # instrumental kept back for the blend into the next song


def _maps(plan: dict):
    from brain.stem_layer_plan import BeatMap

    return BeatMap.from_dict(plan["bed"]["beat_map"]), BeatMap.from_dict(plan["vocal"]["beat_map"])


def schedule(plan: dict, *, bed_rate: float | None = None) -> dict:
    """Real-time offsets (seconds after the instrumental starts) for the layer."""
    from brain.stem_layer_plan import resolved_level

    bed_map, vocal_map = _maps(plan)
    vocal, bed = plan["vocal"], plan["bed"]
    rate = float(bed_rate or plan["tempo"]["bed_rate"])
    vocal_rate = float(plan["tempo"].get("vocal_rate", 1.0))      # 1.0: the voice is not stretched
    ending = plan.get("ending", "fade_after_vocal")               # older plans always faded
    cue_index = vocal_map.index_at(vocal["cue_seconds"])
    preroll = vocal["anchor_index"] - cue_index              # beats of vocal before its anchor
    start_bed_index = bed["entry_index"] - preroll
    bed_lead = (bed_map.time_at(start_bed_index) - bed["cue_seconds"]) / rate
    if bed_lead < 0:
        raise ValueError("the instrumental lead-in is shorter than the vocal's pre-roll; raise --lead-bars")
    layer_end = bed_lead + (vocal_map.time_at(vocal["end_index"]) - vocal["cue_seconds"]) / vocal_rate
    fade = int(plan.get("fade_beats", 16)) * 60.0 / (float(vocal["bpm"]) * vocal_rate)
    last_bed_index = len(bed_map.beats) - 1 - int(plan.get("fade_beats", 16))
    bed_end_after = (bed_map.time_at(last_bed_index) - bed["cue_seconds"]) / rate
    layer_end = min(layer_end, max(bed_lead, bed_end_after))
    first_word = float(vocal.get("first_word_seconds", vocal["cue_seconds"]))
    last_word = float(vocal.get("last_word_seconds", vocal_map.time_at(vocal["end_index"])))
    level_db, level_source = resolved_level(plan)
    timing = {
        "bed_rate": round(rate, 6),
        "vocal_rate": round(vocal_rate, 6),
        "vocal_start_bed_index": round(start_bed_index, 4),
        "vocal_start_after_s": round(bed_lead, 4),
        "vocal_end_after_s": round(bed_lead + (last_word - vocal["cue_seconds"]) / vocal_rate, 3),
        "vocal_measurement_seconds": round(max(0.0, last_word - first_word) / vocal_rate, 3),
        "layer_end_after_s": round(layer_end, 3),
        "fade_seconds": round(fade, 3),
        "ending": ending,
        "resolved_vocal_level_db": level_db,
        "vocal_level_source": level_source,
        "tempo_mode": plan.get("tempo_mode", "match_vocal"),          # older plans matched the vocal
        "playback_bpm": plan.get("playback_bpm", round(float(vocal["bpm"]) * vocal_rate, 3)),
        "vocal_tempo_movement_percent": round((vocal_rate - 1) * 100, 2),
        "bed_tempo_movement_percent": round((rate - 1) * 100, 2),
    }
    if ending == "play_out":
        source_end = float(bed.get("duration_seconds") or bed_map.beats[-1])
        bed_end = max(layer_end, (source_end - PLAY_OUT_TAIL_S - bed["cue_seconds"]) / rate)
        timing.update(bed_end_after_s=round(bed_end, 3), total_seconds=round(bed_end, 3))
    else:
        timing["total_seconds"] = round(layer_end + fade, 3)
    return timing


def lock_error_beats(plan: dict, bed_index: float, vocal_index: float) -> float:
    """+ means the instrumental is ahead of the vocal (in beats)."""
    return (bed_index - plan["bed"]["entry_index"]) - (vocal_index - plan["vocal"]["anchor_index"])


def follow_speed(plan: dict, bed_map, vocal_map, bed_index: float, vocal_index: float | None) -> float:
    """Instrumental deck speed (source seconds per real second).

    Feed-forward: the bed's local beat length over the vocal's, so the bed's
    beats arrive at the vocal's tempo even where the bed's own tempo drifts.
    Feedback: close the remaining beat error with a ~2 s time constant.
    """
    vocal_rate = float(plan["tempo"].get("vocal_rate", 1.0))     # the vocal deck's own speed
    if vocal_index is None:       # before the vocal: the vocal's tempo at its anchor
        vocal_period = vocal_map.period_at(plan["vocal"]["anchor_index"])
        return bed_map.period_at(bed_index) / vocal_period * vocal_rate
    ff = bed_map.period_at(bed_index) / vocal_map.period_at(vocal_index) * vocal_rate
    error = lock_error_beats(plan, bed_index, vocal_index)
    correction = max(-MAX_CORRECTION, min(MAX_CORRECTION, -FOLLOW_GAIN * error))
    return ff * (1.0 + correction)


def describe_schedule(plan: dict, timing: dict) -> list[str]:
    vocal_rate = timing.get("vocal_rate", 1.0)
    vocal_speed = "at its own speed" if abs(vocal_rate - 1.0) < 1e-6 else f"at x{vocal_rate} with the pitch held"
    if timing.get("ending") == "play_out":
        after = (f"both at full (crossfader center) until {timing['layer_end_after_s']:.1f}s, then the instrumental "
                 f"plays out to the end of its recording with no fade; total {timing['total_seconds']:.0f}s")
    else:
        after = (f"both at full (crossfader center) until {timing['layer_end_after_s']:.1f}s, "
                 f"then the instrumental fades over {timing['fade_seconds']:.1f}s; total {timing['total_seconds']:.0f}s")
    return [
        f"deck {BED_DECK} instrumental from {plan['bed']['cue_seconds']:.2f}s at about x{timing['bed_rate']}, "
        "riding its tempo beat by beat (keylock on)",
        f"deck {VOCAL_DECK} vocal from {plan['vocal']['cue_seconds']:.2f}s {vocal_speed}, "
        f"{timing['vocal_start_after_s']:.2f}s after the instrumental starts",
        after,
    ]


def _calibrate_origin(mixxx, group: str, cue_seconds: float, grid_bpm: float) -> float:
    """Mixxx grid origin from beat_distance at a known, stopped position."""
    period = 60.0 / grid_bpm
    fraction = mixxx.get(group, "beat_distance")
    return cue_seconds - fraction * period


class _Clock:
    """Source seconds of one deck: the audio-callback clock when Mixxx has a
    grid for it, else the 15 Hz position (plus elapsed time) as a fallback."""

    def __init__(self, mixxx, group: str, cue: float, clock) -> None:
        self.mixxx, self.group, self.clock = mixxx, group, clock
        self.duration = mixxx.get(group, "duration")
        self.grid_bpm = mixxx.get(group, "file_bpm")
        self.origin = _calibrate_origin(mixxx, group, cue, self.grid_bpm) if self.grid_bpm > 0 else None

    def read(self) -> tuple[float, float]:
        from hands.run_mix_plan import CueVerificationError, read_source_clock

        if self.origin is not None:
            try:
                return read_source_clock(self.mixxx, self.group, self.duration,
                                         {"grid_bpm": self.grid_bpm, "first_beat_seconds": self.origin})
            except CueVerificationError:
                pass
        at = self.clock()
        return self.mixxx.get(self.group, "playposition") * self.duration, at


class _Speed:
    """Sets a deck's playback speed through its rate slider (orientation probed)."""

    def __init__(self, mixxx, group: str, sleep, rate_range: float = RATE_RANGE) -> None:
        self.mixxx, self.group, self.range = mixxx, group, rate_range
        cue = mixxx.get(group, "playposition") if rate_range != RATE_RANGE else None
        mixxx.set(group, "rateRange", rate_range)
        mixxx.set(group, "rate", 0.5)
        sleep(0.1)
        file_bpm = mixxx.get(group, "file_bpm")
        self.sign = 1.0 if file_bpm <= 0 or mixxx.get(group, "bpm") >= file_bpm else -1.0
        mixxx.set(group, "rate", 0.0)
        if cue is not None:        # a widened range can move a stopped deck off its cue
            mixxx.set(group, "playposition", cue)
        self.current = 1.0

    @classmethod
    def taking_over(cls, mixxx, group: str, sleep, needed_range: float) -> "_Speed":
        """A deck that is already sounding: its speed is read, never auditioned.

        The slider's direction comes from the deck's own rate and BPM when it is off
        zero, else from a 2% nudge of the slider (about 0.2% of tempo for 80 ms). The
        range is only ever widened, with the slider moved in the same instant so the
        speed does not step.
        """
        self = cls.__new__(cls)
        self.mixxx, self.group = mixxx, group
        self.range = float(mixxx.get(group, "rateRange")) or RATE_RANGE
        rate = float(mixxx.get(group, "rate"))
        file_bpm, bpm = float(mixxx.get(group, "file_bpm")), float(mixxx.get(group, "bpm"))
        if abs(rate) > 0.02 and file_bpm > 0 and abs(bpm / file_bpm - 1.0) > 1e-4:
            self.sign = 1.0 if (bpm / file_bpm - 1.0) * rate > 0 else -1.0
        else:
            probe = max(-1.0, min(1.0, rate + (0.02 if rate <= 0.9 else -0.02)))
            mixxx.set(group, "rate", probe)
            sleep(0.08)
            moved = float(mixxx.get(group, "bpm")) - bpm
            mixxx.set(group, "rate", rate)
            self.sign = 1.0 if moved * (probe - rate) >= 0 else -1.0
        self.current = 1.0 + self.sign * rate * self.range
        self.original_range = self.range
        if needed_range > self.range:
            self.range = needed_range
            mixxx.set(group, "rateRange", self.range)
            mixxx.set(group, "rate", max(-1.0, min(1.0, (self.current - 1.0) / (self.sign * self.range))))
        return self

    def set(self, speed: float) -> None:
        slider = max(-1.0, min(1.0, (speed - 1.0) / (self.sign * self.range)))
        if abs(speed - self.current) >= 0.0002:
            self.mixxx.set(self.group, "rate", slider)
            self.current = speed

    def step_towards(self, speed: float, most: float) -> None:
        """Move at most `most` (a fraction of tempo) towards `speed`."""
        self.set(self.current + max(-most, min(most, speed - self.current)))


def _range_for(speed: float, headroom: float) -> float:
    """The deck's tempo-slider range: Mixxx's usual 8%, widened only when this layer needs more."""
    need = abs(speed - 1.0) + headroom
    return RATE_RANGE if need <= RATE_RANGE else min(1.0, math.ceil(need * 100) / 100)


def _held_speed(recent, now: float) -> float | None:
    """Time-weighted average of the speeds the instrumental was given over the last
    HOLD_AVERAGE_S. The follower rides a drifting record beat by beat, so any one
    instant's speed can sit a percent off the tempo it has actually been running at."""
    since = now - HOLD_AVERAGE_S
    spans = [(max(at, since), value) for at, value in recent]
    spans = [span for i, span in enumerate(spans) if i + 1 == len(spans) or recent[i + 1][0] > since]
    if not spans or now <= spans[0][0]:
        return spans[-1][1] if spans else None
    ends = [at for at, _ in spans[1:]] + [now]
    return sum(value * (end - at) for (at, value), end in zip(spans, ends)) / (now - spans[0][0])


def run_layer(plan: dict, *, port: int = DEFAULT_PORT, dry_run: bool = False, take_over: bool = False,
              control_factory=MixxxControl, clock=time.monotonic, sleep=time.sleep,
              ps_output: str | None = None, validate=None) -> dict:
    from brain.stem_layer_plan import describe
    from hands.audition_transition import playing_decks, running_mix_processes
    from hands.run_mix_plan import deck_group, eq_group, load_deck, reset_instrument

    timing = schedule(plan)
    for line in [*describe(plan), *describe_schedule(plan, timing)]:
        print(line)
    # A separated side is checked against the stem cache before Mixxx is touched at all.
    validate = validate or _validate_separated
    for side in (plan["bed"], plan["vocal"]):
        validate(side)
    summary = {key: timing[key] for key in ("ending", "resolved_vocal_level_db", "vocal_level_source",
                                             "vocal_measurement_seconds", "tempo_mode", "playback_bpm",
                                             "vocal_tempo_movement_percent", "bed_tempo_movement_percent")}
    if dry_run:
        print("dry-run: no Mixxx connection")
        return {"plan": plan, "schedule": timing, **summary, "held_snares_within": None}
    others = running_mix_processes(ps_output=ps_output)
    if others:
        raise LayerRefused("mix_running", "a live mix or audition is driving Mixxx (" + others[0] + "); stop it first")
    bed_map, vocal_map = _maps(plan)
    bed_g, vocal_g = deck_group(BED_DECK), deck_group(VOCAL_DECK)
    report: dict = {"plan": plan, "schedule": timing, "errors_ms": [], **summary, "held_snares_within": None}
    vocal_rate = timing["vocal_rate"]
    first_word = float(plan["vocal"].get("first_word_seconds", plan["vocal"]["cue_seconds"]))
    last_word = float(plan["vocal"].get("last_word_seconds", vocal_map.time_at(plan["vocal"]["end_index"])))
    play_out = timing["ending"] == "play_out"
    with control_factory(port=port, timeout_s=40.0) as mixxx:
        busy = playing_decks(mixxx)
        if busy and not take_over:
            raise LayerRefused("decks_playing", f"Mixxx deck {', '.join(map(str, busy))} is playing; stop it first")
        keylock = {group: mixxx.get(group, "keylock") for group in (bed_g, vocal_g)}   # put back afterwards
        # Each deck's stem mutes and volumes as they were, taken before the stem file loads.
        stems_before = {deck: _stem_snapshot(mixxx, deck)
                        for deck, side in ((BED_DECK, plan["bed"]), (VOCAL_DECK, plan["vocal"])) if side.get("separated")}
        try:
            print("[layer] phase: loading")
            reset_instrument(mixxx)
            for group in (bed_g, vocal_g):
                mixxx.set(group, "keylock", 1)       # a deck moved off its own speed keeps its pitch
            mixxx.set("[Master]", "crossfader", 0.0)
            # A side separated from a full song plays from its stem file, which Mixxx has
            # not analyzed under the song's name, so no BPM is expected of it.
            load_deck(mixxx, BED_DECK, plan["bed"].get("stem_file") or plan["bed"]["track_id"],
                      cue_seconds=plan["bed"]["cue_seconds"],
                      expected_bpm=None if plan["bed"].get("separated") else plan["bed"].get("mixxx_bpm"))
            load_deck(mixxx, VOCAL_DECK, plan["vocal"].get("stem_file") or plan["vocal"]["track_id"],
                      cue_seconds=plan["vocal"]["cue_seconds"])
            for deck, side in ((BED_DECK, plan["bed"]), (VOCAL_DECK, plan["vocal"])):
                _apply_stem_mask(mixxx, deck, side, sleep)
            for group in (bed_g, vocal_g):
                mixxx.set(group, "quantize", 0)        # no snapping to Mixxx's acapella grid
                mixxx.set(group, "sync_enabled", 0)
            mixxx.set(vocal_g, "rate", 0.0)
            speed = _Speed(mixxx, bed_g, sleep, _range_for(timing["bed_rate"], MAX_CORRECTION))
            if abs(vocal_rate - 1.0) > 1e-6:      # only when the vocal's tempo is not the one matched
                _Speed(mixxx, vocal_g, sleep, _range_for(vocal_rate, 0.0)).set(vocal_rate)
            levels = plan["levels"]
            mixxx.set(vocal_g, "pregain", float(levels["vocal_pregain"]))
            mixxx.set(bed_g, "pregain", float(levels["bed_pregain"]))
            for band, value in levels["bed_eq"].items():
                mixxx.set(eq_group(BED_DECK), EQ_KEYS[band], float(value))
            bed_clock = _Clock(mixxx, bed_g, plan["bed"]["cue_seconds"], clock)
            vocal_clock = _Clock(mixxx, vocal_g, plan["vocal"]["cue_seconds"], clock)
            speed.set(follow_speed(plan, bed_map, vocal_map, bed_map.index_at(plan["bed"]["cue_seconds"]), None))

            for side in (plan["bed"], plan["vocal"]):     # once more, immediately before anything sounds
                validate(side)
            print("[layer] phase: instrumental")
            mixxx.set(bed_g, "play", 1)
            started = clock()
            start_index = timing["vocal_start_bed_index"]
            vocal_on = False
            vocal_started = started
            fading_from = None
            last_print = -1
            recent: deque = deque()          # (time, speed) given to the instrumental while it followed
            held = None                      # the instrumental's speed once nothing is left to follow
            # A whole vocal track has nothing to follow after its last word; a chosen section
            # still sounds until it is faded, so it is followed to the end of its file.
            follow_until = last_word if plan["vocal"].get("to_seconds") is None else vocal_clock.duration - 0.5
            follow_seconds = (follow_until - plan["vocal"]["cue_seconds"]) / vocal_rate
            vocal_index = plan["vocal"]["anchor_index"]

            def hold(now: float) -> float:
                value = _held_speed(recent, now) or speed.current
                speed.set(value)
                print("[layer] the vocal has ended: the instrumental holds its tempo")
                return value

            while True:
                bed_s, bed_at = bed_clock.read()
                bed_index = bed_map.index_at(bed_s)
                if not vocal_on:
                    beats_left = start_index - bed_index
                    seconds_left = beats_left * bed_map.period_at(bed_index) / max(speed.current, 1e-6) - (clock() - bed_at)
                    if seconds_left <= 0.004:
                        mixxx.set(vocal_g, "play", 1)
                        vocal_on = True
                        vocal_started = clock()
                        print("[layer] phase: vocal")
                        continue
                    speed.set(follow_speed(plan, bed_map, vocal_map, bed_index, None))
                    sleep(min(FOLLOW_INTERVAL_S, max(0.0, seconds_left - 0.004)))
                    continue
                now = clock()
                if held is None:
                    vocal_s, vocal_at = vocal_clock.read()
                    # both clocks at one instant
                    common = max(bed_at, vocal_at)
                    bed_index = bed_map.index_at(bed_s + (common - bed_at) * speed.current)
                    vocal_now = vocal_s + (common - vocal_at) * vocal_rate
                    if vocal_now >= follow_until or now - vocal_started >= follow_seconds + 0.25:
                        held = hold(now)
                    else:
                        vocal_index = vocal_map.index_at(vocal_now)
                        error = lock_error_beats(plan, bed_index, vocal_index)
                        error_ms = error * vocal_map.period_at(vocal_index) * 1000 / vocal_rate
                        if first_word <= vocal_now <= last_word:      # only while the vocal is sounding
                            report["errors_ms"].append(round(error_ms, 1))
                        bar = int((vocal_index - plan["vocal"]["anchor_index"]) // 4)
                        if bar != last_print and bar >= 0 and bar % 8 == 0 and vocal_now <= last_word:
                            print(f"  bar {bar + 1}: instrumental {error_ms:+.0f} ms against the vocal")
                            last_print = bar
                        wanted = follow_speed(plan, bed_map, vocal_map, bed_index, vocal_index)
                        speed.set(wanted)
                        recent.append((now, wanted))
                        while len(recent) > 1 and recent[1][0] <= now - HOLD_AVERAGE_S:
                            recent.popleft()
                if fading_from is None and (now - started >= timing["layer_end_after_s"]
                                            or (held is None and vocal_index >= plan["vocal"]["end_index"])):
                    print("[layer] phase: " + ("vocal-out" if play_out else "fade"))
                    fading_from = clock()
                if fading_from is not None:
                    level = max(0.0, 1.0 - (clock() - fading_from) / timing["fade_seconds"])
                    if not play_out:
                        mixxx.set(bed_g, "volume", level)
                    mixxx.set(vocal_g, "volume", level)
                    if level <= 0.0:
                        break
                sleep(FOLLOW_INTERVAL_S)
            settled = report["errors_ms"][int(4 / FOLLOW_INTERVAL_S):] or report["errors_ms"]
            if settled:
                worst = sorted(abs(e) for e in settled)[int(0.95 * (len(settled) - 1))]
                report["held_within_ms"] = report["held_snares_within"] = round(worst, 1)
                print(f"  held the snares within {worst:.0f} ms (95% of the time the vocal was sounding)")
            if play_out:
                if held is None:
                    held = hold(clock())
                mixxx.set(vocal_g, "play", 0)
                print("[layer] phase: play-out")
                duration = bed_clock.duration
                while mixxx.get(bed_g, "play") >= 0.5 and \
                        mixxx.get(bed_g, "playposition") * duration < duration - PLAY_OUT_TAIL_S:
                    sleep(0.25)
            print("[layer] phase: finished")
        except KeyboardInterrupt:
            print("\n[layer] stopped — fading both decks")
            try:
                _fade(mixxx, [bed_g, vocal_g], 1.5, sleep)
            except Exception:
                pass
            report["stopped"] = True
        finally:
            _restore(mixxx, keylock, stems_before)
    return report


def playing_grid_origin(mixxx, group: str, sleep, samples: int = 15) -> float | None:
    """Mixxx's grid origin (source seconds of some beat) for a deck that is playing.

    beat_distance is exact; the position slider updates 15 times a second and so
    always reads a little old. Every sample therefore gives the origin minus its
    own lag, and the freshest sample (the latest origin) is the one to keep.
    """
    grid_bpm = float(mixxx.get(group, "file_bpm"))
    duration = float(mixxx.get(group, "duration"))
    if grid_bpm <= 0 or duration <= 0:
        return None
    period = 60.0 / grid_bpm
    found = []
    for _ in range(samples):
        position = float(mixxx.get(group, "playposition")) * duration
        found.append(position - float(mixxx.get(group, "beat_distance")) * period)
        sleep(0.023)
    first = found[0]
    return first + max(((value - first + period / 2) % period) - period / 2 for value in found)


def stopped_grid_origin(mixxx, group: str) -> float | None:
    """The same origin read from a loaded, stopped deck, where the position is exact."""
    grid_bpm = float(mixxx.get(group, "file_bpm"))
    duration = float(mixxx.get(group, "duration"))
    if grid_bpm <= 0 or duration <= 0:
        return None
    return _calibrate_origin(mixxx, group, float(mixxx.get(group, "playposition")) * duration, grid_bpm)


def in_mix_entry(plan: dict, bed_index_now: float) -> int:
    """The instrumental beat the vocal's count 1 lands on: the planned one, or whole
    bars later when the mix reaches the layer after it has already gone by."""
    _, vocal_map = _maps(plan)
    preroll = plan["vocal"]["anchor_index"] - vocal_map.index_at(plan["vocal"]["cue_seconds"])
    entry = int(plan["bed"]["entry_index"])
    while entry - preroll < bed_index_now + IN_MIX_SETUP_BEATS:
        entry += 4
    return entry


def _ramp(mixxx, moves: list[tuple[str, str, float, float]], seconds: float, sleep, clock, tick=None) -> None:
    """Move several controls together from one value to another, steadily."""
    moves = [move for move in moves if abs(move[3] - move[2]) > 1e-6]
    if not moves and tick is None:
        return
    started = clock()
    while True:
        progress = min(1.0, (clock() - started) / max(seconds, 1e-6))
        for group, key, start, end in moves:
            mixxx.set(group, key, start + (end - start) * progress)
        if tick is not None:
            tick()
        if progress >= 1.0:
            return
        sleep(FOLLOW_INTERVAL_S)


def run_layer_in_mix(mixxx, plan: dict, *, bed_deck: int, vocal_deck: int, bed_origin: float | None = None,
                     reserve_beats: float = IN_MIX_RESERVE_BEATS, clock=time.monotonic, sleep=time.sleep,
                     validate=None) -> dict:
    """The Stems layer inside a running mix (hands.run_mix_plan's vocal_over_bed).

    The instrumental is already sounding on `bed_deck`, wherever the mix has
    brought it, and keeps sounding afterwards for the blend into the next song.
    So, unlike `run_layer`, nothing is reset and neither deck is stopped at the
    end except the vocal's. The vocal is loaded on `vocal_deck` at the plan's
    cue, starts off the instrumental's audio-callback clock one bar before its
    first word, and the instrumental's tempo slider is then ridden beat by beat
    from both beat maps exactly as on the Stems page. Whatever the instrumental
    has to change while it is sounding changes gently: its tempo 1% a second,
    its gain and mids over four seconds. After the last word the vocal deck
    stops, the instrumental returns to its own tempo, level and EQ, and the
    crossfader goes back to its side.
    """
    from brain.stem_layer_plan import describe
    from hands.run_mix_plan import crossfader_target, deck_group, eq_group, load_deck

    plan = copy.deepcopy(plan)
    validate = validate or _validate_separated
    for side in (plan["bed"], plan["vocal"]):
        validate(side)
    bed_map, vocal_map = _maps(plan)
    bed_g, vocal_g = deck_group(bed_deck), deck_group(vocal_deck)
    timing = schedule(plan)
    vocal_rate = timing["vocal_rate"]
    first_word = float(plan["vocal"].get("first_word_seconds", plan["vocal"]["cue_seconds"]))
    last_word = float(plan["vocal"].get("last_word_seconds", vocal_map.time_at(plan["vocal"]["end_index"])))
    levels = plan["levels"]
    report: dict = {"errors_ms": [], "held_snares_within": None, "in_mix": True,
                    "resolved_vocal_level_db": timing["resolved_vocal_level_db"],
                    "tempo_mode": timing["tempo_mode"], "playback_bpm": timing["playback_bpm"]}
    for line in describe(plan)[:4] + describe(plan)[7:]:
        print("  " + line)
    vocal_keylock = mixxx.get(vocal_g, "keylock")
    bed_before = {"pregain": float(mixxx.get(bed_g, "pregain")),
                  **{band: float(mixxx.get(eq_group(bed_deck), key)) for band, key in EQ_KEYS.items()}}
    crossfader_before = float(mixxx.get("[Master]", "crossfader"))
    stems_before = {vocal_deck: _stem_snapshot(mixxx, vocal_deck)} if plan["vocal"].get("separated") else {}
    speed = None
    try:
        print("  [layer] loading the vocal")
        load_deck(mixxx, vocal_deck, plan["vocal"].get("stem_file") or plan["vocal"]["track_id"],
                  cue_seconds=plan["vocal"]["cue_seconds"])
        _apply_stem_mask(mixxx, vocal_deck, plan["vocal"], sleep)
        for group in (bed_g, vocal_g):
            mixxx.set(group, "keylock", 1)
            mixxx.set(group, "quantize", 0)        # no snapping to Mixxx's acapella grid
            mixxx.set(group, "sync_enabled", 0)
        mixxx.set(vocal_g, "rate", 0.0)
        if abs(vocal_rate - 1.0) > 1e-6:
            _Speed(mixxx, vocal_g, sleep, _range_for(vocal_rate, 0.0)).set(vocal_rate)
        mixxx.set(vocal_g, "pregain", float(levels["vocal_pregain"]))
        mixxx.set(vocal_g, "volume", 1.0)
        speed = _Speed.taking_over(mixxx, bed_g, sleep, _range_for(timing["bed_rate"], MAX_CORRECTION))
        # The clock: Mixxx's own grid for the instrumental, read each audio callback.
        bed_clock = _Clock.__new__(_Clock)
        bed_clock.mixxx, bed_clock.group, bed_clock.clock = mixxx, bed_g, clock
        bed_clock.duration = mixxx.get(bed_g, "duration")
        bed_clock.grid_bpm = mixxx.get(bed_g, "file_bpm")
        bed_clock.origin = bed_origin if bed_origin is not None else playing_grid_origin(mixxx, bed_g, sleep)
        vocal_clock = _Clock(mixxx, vocal_g, plan["vocal"]["cue_seconds"], clock)

        bed_s, _ = bed_clock.read()
        entry = in_mix_entry(plan, bed_map.index_at(bed_s))
        if entry != plan["bed"]["entry_index"]:
            print(f"  [layer] the vocal comes in {(entry - plan['bed']['entry_index']) // 4} bar(s) later than planned: "
                  "the mix reached the layer after its planned start")
        plan["bed"]["entry_index"] = entry
        cue_index = vocal_map.index_at(plan["vocal"]["cue_seconds"])
        start_index = entry - (plan["vocal"]["anchor_index"] - cue_index)
        last_bed_index = len(bed_map.beats) - 1 - float(reserve_beats)
        print(f"  [layer] the vocal's count 1 lands on the instrumental's {bed_map.time_at(entry):.2f}s")

        # Levels and the crossfader move while the instrumental is still alone.
        level_moves = [(bed_g, "pregain", bed_before["pregain"], float(levels["bed_pregain"])),
                       ("[Master]", "crossfader", crossfader_before, 0.0),
                       *[(eq_group(bed_deck), EQ_KEYS[band], bed_before[band], float(value))
                         for band, value in levels["bed_eq"].items()]]
        level_started = clock()
        last_tick = clock()
        vocal_on = False
        vocal_started = None
        fading_from = None
        last_print = -1
        recent: deque = deque()
        held = None
        follow_until = last_word if plan["vocal"].get("to_seconds") is None else vocal_clock.duration - 0.5
        follow_seconds = (follow_until - plan["vocal"]["cue_seconds"]) / vocal_rate
        vocal_index = plan["vocal"]["anchor_index"]

        def move_levels() -> None:
            progress = min(1.0, (clock() - level_started) / IN_MIX_LEVEL_SECONDS)
            for group, key, start, end in level_moves:
                if abs(end - start) > 1e-6:
                    mixxx.set(group, key, start + (end - start) * progress)

        while True:
            bed_s, bed_at = bed_clock.read()
            bed_index = bed_map.index_at(bed_s)
            now = clock()
            if not vocal_on:
                move_levels()
                beats_left = start_index - bed_index
                seconds_left = beats_left * bed_map.period_at(bed_index) / max(speed.current, 1e-6) - (clock() - bed_at)
                if seconds_left <= 0.004:
                    mixxx.set(vocal_g, "play", 1)
                    vocal_on = True
                    vocal_started = clock()
                    print("  [layer] phase: vocal")
                    continue
                speed.step_towards(follow_speed(plan, bed_map, vocal_map, bed_index, None),
                                   IN_MIX_SLEW_PER_S * max(0.0, now - last_tick))
                last_tick = now
                sleep(min(FOLLOW_INTERVAL_S, max(0.0, seconds_left - 0.004)))
                continue
            move_levels()
            if held is None:
                vocal_s, vocal_at = vocal_clock.read()
                common = max(bed_at, vocal_at)
                bed_index = bed_map.index_at(bed_s + (common - bed_at) * speed.current)
                vocal_now = vocal_s + (common - vocal_at) * vocal_rate
                if vocal_now >= follow_until or now - vocal_started >= follow_seconds + 0.25:
                    held = _held_speed(recent, now) or speed.current
                    speed.set(held)
                    print("  [layer] the vocal has ended: the instrumental holds its tempo")
                else:
                    vocal_index = vocal_map.index_at(vocal_now)
                    error = lock_error_beats(plan, bed_index, vocal_index)
                    error_ms = error * vocal_map.period_at(vocal_index) * 1000 / vocal_rate
                    if first_word <= vocal_now <= last_word:
                        report["errors_ms"].append(round(error_ms, 1))
                    bar = int((vocal_index - plan["vocal"]["anchor_index"]) // 4)
                    if bar != last_print and bar >= 0 and bar % 8 == 0 and vocal_now <= last_word:
                        print(f"    bar {bar + 1}: instrumental {error_ms:+.0f} ms against the vocal")
                        last_print = bar
                    wanted = follow_speed(plan, bed_map, vocal_map, bed_index, vocal_index)
                    speed.set(wanted)
                    recent.append((now, wanted))
                    while len(recent) > 1 and recent[1][0] <= now - HOLD_AVERAGE_S:
                        recent.popleft()
            if fading_from is None and (held is not None or vocal_index >= plan["vocal"]["end_index"]
                                        or bed_index >= last_bed_index):
                if held is None and bed_index >= last_bed_index:
                    print("  [layer] the instrumental is near its end: the vocal fades here")
                fading_from = clock()
                # A vocal cut short while still sounding gets the gentle 16-beat fade; one
                # already past its last word has nothing left to fade.
                fade_seconds = 1.0 if held is not None else timing["fade_seconds"]
            if fading_from is not None:
                level = max(0.0, 1.0 - (clock() - fading_from) / fade_seconds)
                mixxx.set(vocal_g, "volume", level)
                if level <= 0.0:
                    break
            sleep(FOLLOW_INTERVAL_S)
        settled = report["errors_ms"][int(4 / FOLLOW_INTERVAL_S):] or report["errors_ms"]
        if settled:
            worst = sorted(abs(e) for e in settled)[int(0.95 * (len(settled) - 1))]
            report["held_within_ms"] = report["held_snares_within"] = round(worst, 1)
            print(f"  held the snares within {worst:.0f} ms (95% of the time the vocal was sounding)")
        mixxx.set(vocal_g, "play", 0)
        # The instrumental carries on alone: back to its own level, EQ and tempo, gently.
        back = [(bed_g, "pregain", float(levels["bed_pregain"]), bed_before["pregain"]),
                ("[Master]", "crossfader", 0.0, crossfader_target(bed_deck)),
                *[(eq_group(bed_deck), EQ_KEYS[band], float(value), bed_before[band])
                  for band, value in levels["bed_eq"].items()]]
        last = [clock()]

        def ease_tempo() -> None:
            now = clock()
            speed.step_towards(1.0, IN_MIX_RETURN_PER_S * max(0.0, now - last[0]))
            last[0] = now

        _ramp(mixxx, back, IN_MIX_LEVEL_SECONDS, sleep, clock, tick=ease_tempo)
        while abs(speed.current - 1.0) >= 0.0002:
            ease_tempo()
            sleep(FOLLOW_INTERVAL_S)
        mixxx.set(bed_g, "rate", 0.0)
        if speed.range != speed.original_range:      # at rate 0 the range can go back unheard
            mixxx.set(bed_g, "rateRange", speed.original_range)
        report["completed"] = True
        print(f"  [layer] finished; the instrumental plays on (deck {bed_deck})")
    finally:
        restore = [(vocal_g, "volume", 1.0), (vocal_g, "pregain", 1.0), (vocal_g, "rate", 0.0),
                   (vocal_g, "quantize", 1), (vocal_g, "keylock", vocal_keylock), (bed_g, "quantize", 1)]
        if not report.get("completed"):      # stopped or failed part-way: leave nothing half-moved
            restore += [(vocal_g, "play", 0), (bed_g, "pregain", bed_before["pregain"]),
                        *[(eq_group(bed_deck), EQ_KEYS[band], bed_before[band]) for band in EQ_KEYS]]
        for group, key, value in restore:
            try:
                mixxx.set(group, key, value)
            except Exception:
                pass
        for lane, values in (stems_before.get(vocal_deck) or {}).items():
            for key, value in values.items():
                try:
                    mixxx.set(stem_group(vocal_deck, lane), key, value)
                except Exception:
                    pass
    return report


class SavedRemixRefused(LayerRefused):
    """A saved remix that cannot be replayed as it stands; raised before Mixxx is touched."""

    def __init__(self, message: str) -> None:
        super().__init__("saved_remix", message)


def run_saved_remix(path: Path, *, port: int = DEFAULT_PORT, dry_run: bool = False, take_over: bool = False,
                    control_factory=MixxxControl, clock=time.monotonic, sleep=time.sleep,
                    ps_output: str | None = None) -> dict:
    """Replay a saved remix (brain.stem_remixes): its stored plan, unchanged.

    Nothing is planned or measured again. The record is read, checked (each
    track's file is there; a separated part's stems still match its song),
    and only then handed to `run_layer`, which keeps every live rule. The
    saved file is never rewritten.
    """
    from brain import stem_remixes

    try:
        record = stem_remixes.read_record(Path(path))
    except (KeyError, ValueError) as error:
        raise SavedRemixRefused(str(error.args[0] if error.args else error)) from error
    check = stem_remixes.validate_replay(record)
    if not check["ok"]:
        raise SavedRemixRefused("; ".join(check["errors"]))
    print(f"saved remix:  {record.get('name')}  (saved {str(record.get('created_at') or '')[:10]}; played as saved, nothing re-measured)")
    report = run_layer(copy.deepcopy(check["plan"]), port=port, dry_run=dry_run, take_over=take_over,
                       control_factory=control_factory, clock=clock, sleep=sleep, ps_output=ps_output)
    return {**report, "saved_remix": True, "saved_remix_path": str(path), "remix_id": record.get("remix_id")}


def stem_group(deck: int, lane: int) -> str:
    """Mixxx's control group for one stem lane: 1 drums, 2 bass, 3 other, 4 vocals."""
    return f"[Channel{deck}_Stem{lane}]"


def _validate_separated(side: dict) -> None:
    """Refuse a separated side whose stem file is missing, damaged, or older than its song."""
    if not side.get("separated"):
        return
    from brain import stem_separation

    try:
        stem_separation.validate_side(side)
    except stem_separation.StaleStems as error:
        raise LayerRefused("stale_stems", str(error)) from error


def _stem_snapshot(mixxx, deck: int) -> dict[int, dict[str, float]]:
    return {lane: {key: mixxx.get(stem_group(deck, lane), key) for key in ("mute", "volume")}
            for lane in range(1, STEM_COUNT + 1)}


def _apply_stem_mask(mixxx, deck: int, side: dict, sleep) -> None:
    """Make only the planned parts of a stem file sound on this deck.

    The mask is the plan's own (lane order drums, bass, other, vocals); the role
    is never guessed from a name. A full song loaded as a "vocal" with its stems
    missing would play the whole record over the instrumental, so a stem file
    that does not come up as four stems refuses the layer before anything plays.
    """
    if not side.get("separated"):
        return                       # an ordinary track has no stems to set
    from brain.stem_separation import STEM_ORDER

    mask = side["stem_mask"]
    deadline = STEM_WAIT_S
    while mixxx.get(f"[Channel{deck}]", "stem_count") < STEM_COUNT and deadline > 0:
        sleep(0.25)
        deadline -= 0.25
    if mixxx.get(f"[Channel{deck}]", "stem_count") < STEM_COUNT:
        raise LayerRefused("stems_not_loaded", f"Mixxx did not load {side.get('label') or 'the song'} as stems "
                           "(the deck shows no stems); its stem file may be damaged: use Make stems for it again")
    for lane, name in enumerate(STEM_ORDER, start=1):
        mixxx.set(stem_group(deck, lane), "mute", 0 if mask[name] else 1)
        mixxx.set(stem_group(deck, lane), "volume", 1.0)


def _fade(mixxx, groups: list[str], seconds: float, sleep) -> None:
    steps = max(1, int(seconds / 0.05))
    starts = {group: mixxx.get(group, "volume") for group in groups}
    for step in range(1, steps + 1):
        level = 1.0 - step / steps
        for group in groups:
            mixxx.set(group, "volume", starts[group] * level)
        sleep(seconds / steps)


def _restore(mixxx, keylock: dict | None = None, stems_before: dict | None = None) -> None:
    from hands.run_mix_plan import deck_group, neutralize_deck_effects

    for deck in (BED_DECK, VOCAL_DECK):
        group = deck_group(deck)
        saved = (("keylock", (keylock or {}).get(group)),) if (keylock or {}).get(group) is not None else ()
        for key, value in (("play", 0), ("volume", 1.0), ("pregain", 1.0), ("rate", 0.0), ("quantize", 1), *saved):
            try:
                mixxx.set(group, key, value)
            except Exception:
                pass
        # Stem mutes and volumes go back to what they were, each deck on its own,
        # so a later track on this deck sounds whole.
        for lane, values in ((stems_before or {}).get(deck) or {}).items():
            for key, value in values.items():
                try:
                    mixxx.set(stem_group(deck, lane), key, value)
                except Exception:
                    pass
    neutralize_deck_effects(mixxx, (BED_DECK, VOCAL_DECK))


# --------------------------------------------------------------------------
# GUI child-process session


_PHASE = re.compile(r"^\[layer\] phase: (\S+)")
_STOPPED = re.compile(r"^\[layer\] stopped")
_REFUSED = re.compile(r"^\[layer\] refused \(([^)]+)\): (.*)$")
_ERROR = re.compile(r"^\[layer\] error: (.*)$")
_LEVEL = re.compile(r"^vocal level:\s+([+-]?\d+(?:\.\d+)?) dB .*\((the level you set|calculated)")
_TEMPO = re.compile(r"^tempo:\s+(\d+(?:\.\d+)?) BPM, .*: the vocal plays (at its own speed|[+-]\d+(?:\.\d+)?%), "
                    r"the instrumental (at its own speed|[+-]\d+(?:\.\d+)?%)")
_WARNING = re.compile(r"^warning: (.*)$")


def _percent(text: str) -> float:
    return 0.0 if text.startswith("at") else float(text.rstrip("%"))


class StemLayerSession:
    """Runs this CLI in a child process so the GUI's Stop always works."""

    def __init__(self, *, popen=subprocess.Popen, python: str | None = None, cwd: Path = REPO_ROOT,
                 log_lines: int = 40) -> None:
        self._popen = popen
        self._python = python or sys.executable
        self._cwd = cwd
        self._lock = threading.Lock()
        self._proc = None
        self._log: deque[str] = deque(maxlen=log_lines)
        self._state: dict = {"playing": False, "phase": "idle"}
        # The last ordinary layer that was planned or played to its end without failing:
        # the only thing "Save this remix" may save. Never set by a client or by a replay.
        self._saveable: dict | None = None
        self._plan_file: Path | None = None

    def saveable(self) -> dict | None:
        """A copy of the last successful ordinary layer plan (with its `result`), or None."""
        with self._lock:
            return copy.deepcopy(self._saveable)

    def clear_saveable(self) -> None:
        with self._lock:
            self._saveable = None
            self._state["saveable"] = False

    def status(self) -> dict:
        with self._lock:
            return {**self._state, "log": list(self._log)}

    def command(self, *, vocal_id: str = "", bed_id: str = "", port: int, options: dict,
                saved_remix: Path | str | None = None) -> list[str]:
        if saved_remix is not None:        # the saved plan as it stands: no planning argument goes with it
            cmd = [self._python, "-u", "-m", "hands.stem_layer", "--saved-remix", str(saved_remix),
                   "--port", str(int(port))]
            if options.get("take_over"):
                cmd.append("--take-over")
            if options.get("dry_run"):
                cmd.append("--dry-run")
            return cmd
        cmd = [self._python, "-u", "-m", "hands.stem_layer", "--vocal", vocal_id, "--bed", bed_id,
               "--port", str(int(port))]
        for flag, key in (("--vocal-from", "vocal_from_seconds"), ("--vocal-to", "vocal_to_seconds"),
                          ("--count-shift", "count_shift_beats"), ("--lead-bars", "lead_bars"),
                          ("--bed-cue", "bed_cue_seconds")):
            if options.get(key) is not None:
                cmd += [flag, str(options[key])]
        for flag, key in (("--vocal-level-db", "vocal_level_db"), ("--ending", "ending"),
                          ("--tempo-mode", "tempo_mode")):
            if options.get(key) is not None:
                cmd.append(f"{flag}={options[key]}")   # one token, so -4 is never read as a flag
        if options.get("take_over"):
            cmd.append("--take-over")
        if options.get("dry_run"):
            cmd.append("--dry-run")
        if options.get("index_path"):
            cmd += ["--index", str(options["index_path"])]
        return cmd

    def start(self, *, vocal_id: str = "", bed_id: str = "", port: int, options: dict | None = None,
              index_path=None, info: dict | None = None, saved_remix: Path | str | None = None) -> dict:
        self.stop()
        self.clear_saveable()              # every new attempt starts with nothing to save
        options = {**(options or {}), "index_path": str(index_path) if index_path else None}
        command = self.command(vocal_id=vocal_id, bed_id=bed_id, port=port, options=options, saved_remix=saved_remix)
        plan_file = None
        if saved_remix is None:            # the child writes its plan here; read back only if it succeeds
            plan_file = Path(tempfile.mkdtemp(prefix="clawdj-layer-")) / "plan.json"
            command += ["--save-plan", str(plan_file)]
        proc = self._popen(command,
                           cwd=str(self._cwd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True, bufsize=1, env={**os.environ, "PYTHONUNBUFFERED": "1"})
        with self._lock:
            self._proc = proc
            self._plan_file = plan_file
            self._log.clear()
            self._state = {**(info or {}), "playing": True, "phase": "planning", "port": int(port),
                           "dry_run": bool(options.get("dry_run")),
                           "vocal_id": vocal_id, "bed_id": bed_id, "options": options,
                           "saved_remix": saved_remix is not None,
                           "saved_remix_path": str(saved_remix) if saved_remix is not None else None,
                           "saveable": False, "default_remix_name": None,
                           "error": None, "refused": None, "returncode": None, "started_at": time.time()}
        threading.Thread(target=self._follow, args=(proc,), daemon=True).start()
        return self.status()

    def _follow(self, proc) -> None:
        for raw in proc.stdout or ():
            line = raw.rstrip("\n")
            with self._lock:
                if proc is not self._proc:
                    continue
                if line.strip():
                    self._log.append(line)
                if (match := _PHASE.match(line)):
                    self._state["phase"] = match.group(1)
                elif (match := _REFUSED.match(line)):
                    self._state.update(refused=match.group(1), error=match.group(2))
                elif (match := _ERROR.match(line)):
                    self._state["error"] = match.group(1)
                elif (match := _TEMPO.match(line)):      # the planner's tempos, signed, not recalculated here
                    self._state.update(playback_bpm=float(match.group(1)),
                                       vocal_tempo_movement_percent=_percent(match.group(2)),
                                       bed_tempo_movement_percent=_percent(match.group(3)))
                elif (match := _WARNING.match(line)):
                    self._state["warnings"] = [*self._state.get("warnings", []), match.group(1)]
                elif (match := _LEVEL.match(line)):      # the level the planner resolved
                    self._state.update(resolved_vocal_level_db=float(match.group(1)),
                                       vocal_level_source="explicit" if "set" in match.group(2) else "calculated")
        returncode = proc.wait()
        with self._lock:
            if proc is not self._proc:
                return
            self._state.update(playing=False, returncode=returncode)
            if self._state.get("phase") == "stopped by user":
                self._discard_plan_file()  # stopped before the end: nothing becomes saveable
                return
            if returncode == 0:
                self._state["phase"] = "finished"
                self._publish_saveable()
            else:
                self._discard_plan_file()
                self._state["phase"] = "refused" if self._state.get("refused") else "failed"
                if not self._state.get("error"):
                    tail = [line for line in self._log if line.strip()][-3:]
                    self._state["error"] = " / ".join(tail) or f"exited with code {returncode}"

    def _discard_plan_file(self) -> None:
        if self._plan_file is not None:
            shutil.rmtree(self._plan_file.parent, ignore_errors=True)
            self._plan_file = None

    def _publish_saveable(self) -> None:
        """Called with the lock held, after an ordinary plan or play ended successfully."""
        from brain import stem_remixes

        if self._plan_file is None:        # a saved remix being replayed is already saved
            return
        try:
            plan = json.loads(self._plan_file.read_text())
        except (OSError, ValueError):
            return
        finally:
            self._discard_plan_file()
        if stem_remixes.check_plan(plan):
            return
        plan["result"] = {"status": "succeeded", "mode": "dry_run" if self._state.get("dry_run") else "live",
                          "completed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
        self._saveable = plan
        self._state.update(saveable=True, default_remix_name=stem_remixes.default_name(plan))

    def stop(self, timeout_s: float = 8.0) -> dict:
        with self._lock:
            proc = self._proc
        if proc is None or proc.poll() is not None:
            return self.status()
        with self._lock:
            self._state["phase"] = "stopped by user"
        proc.send_signal(signal.SIGTERM)
        try:
            proc.wait(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=2.0)
        with self._lock:
            if proc is self._proc:
                self._state.update(playing=False, returncode=proc.returncode)
        return self.status()


def _raise_interrupt(signum, frame) -> None:
    raise KeyboardInterrupt


def main(argv: list[str] | None = None) -> int:
    from brain.stem_layer_plan import DEFAULT_LEAD_BARS, ENDINGS, TEMPO_MODES, LayerPlanError, plan_layer

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--vocal", help="vocals-only track_id (library path), or a separated vocal's id")
    parser.add_argument("--bed", help="instrumental track_id (library path), or a separated instrumental's id")
    parser.add_argument("--saved-remix", type=Path,
                        help="replay a saved remix file (brain/data/remixes/<id>.json) exactly as saved; "
                             "takes only --port, --take-over and --dry-run with it")
    parser.add_argument("--vocal-from", type=float, help="start of the vocal section to use (s; default 0)")
    parser.add_argument("--vocal-to", type=float, help="end of the vocal section (s)")
    parser.add_argument("--count-shift", type=int, help="A/B count 1: a whole snare cycle, e.g. 2 or -2 (default 0)")
    parser.add_argument("--lead-bars", type=int, help=f"bars of instrumental alone (default {DEFAULT_LEAD_BARS})")
    parser.add_argument("--bed-cue", type=float, help="where the instrumental starts (s; default 0)")
    parser.add_argument("--vocal-bpm", type=float, help="the vocal's true BPM if no full mix is analyzed")
    parser.add_argument("--vocal-level-db", type=float,
                        help="the vocal against the instrumental in dB, e.g. -4 (default: the calculated balance)")
    parser.add_argument("--ending", choices=ENDINGS,
                        help="after the vocal: fade the instrumental (default), or let it play to the end of its recording")
    parser.add_argument("--tempo-mode", choices=TEMPO_MODES,
                        help="whose tempo the layer runs at (default: the vocal's, so the voice is never stretched)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--index", type=Path, help="library.sqlite3 (default: the current collection)")
    parser.add_argument("--take-over", action="store_true", help="use decks 1-2 even if one is playing")
    parser.add_argument("--dry-run", action="store_true", help="plan and print; never touch Mixxx")
    parser.add_argument("--save-plan", type=Path, help="also write the layer plan JSON here")
    args = parser.parse_args(argv)
    planning = ("vocal", "bed", "vocal_from", "vocal_to", "count_shift", "lead_bars", "bed_cue", "vocal_bpm",
                "vocal_level_db", "ending", "tempo_mode", "index", "save_plan")
    if args.saved_remix is not None:
        given = [f"--{name.replace('_', '-')}" for name in planning if getattr(args, name) is not None]
        if given:      # a saved remix is replayed as it stands; nothing may re-plan or alter it
            parser.error(f"--saved-remix replays the saved plan unchanged and cannot be combined with {', '.join(given)}")
    elif not args.vocal or not args.bed:
        parser.error("give --vocal and --bed, or --saved-remix FILE")
    signal.signal(signal.SIGTERM, _raise_interrupt)
    try:
        if args.saved_remix is not None:
            run_saved_remix(args.saved_remix, port=args.port, dry_run=args.dry_run, take_over=args.take_over)
            return 0
        try:
            plan = plan_layer(args.vocal, args.bed, vocal_bpm=args.vocal_bpm, bed_cue_seconds=args.bed_cue or 0.0,
                              vocal_from_seconds=args.vocal_from or 0.0, vocal_to_seconds=args.vocal_to,
                              lead_bars=DEFAULT_LEAD_BARS if args.lead_bars is None else args.lead_bars,
                              count_shift_beats=args.count_shift or 0,
                              vocal_level_db=args.vocal_level_db, ending=args.ending or "fade_after_vocal",
                              tempo_mode=args.tempo_mode or "match_vocal", index_path=args.index)
        except (LayerPlanError, OSError, ValueError) as error:
            print(f"[layer] error: {error}")
            return 1
        if args.save_plan:
            args.save_plan.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n")
        run_layer(plan, port=args.port, dry_run=args.dry_run, take_over=args.take_over)
    except LayerRefused as error:
        print(f"[layer] refused ({error.code}): {error}")
        return 2
    except KeyboardInterrupt:
        return 130
    except Exception as error:  # surfaced to the GUI log
        print(f"[layer] error: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
