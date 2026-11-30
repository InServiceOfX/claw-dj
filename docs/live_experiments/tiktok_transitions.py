"""Play one transition demo JSON plan live in patched Mixxx: a tempo ramp, scratch-out,
hook swap, catch and drop, plain or bass-swap blend, or vocal loop chops."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from hashlib import file_digest
import json
import math
from pathlib import Path
import subprocess
import time

from hands.live_kit import GENTLE_FADE_BEATS, Live, Track, check_gentle_fader, fade_out
from hands.mixxx_control import (
    DEFAULT_PORT,
    MixxxControl,
    MixxxControlUnavailable,
    MixxxNotRunning,
    discover_mixxx_control_port,
    validates_mixxx_control,
)
from hands.run_mix_plan import deck_group, eq_group

BAR_BEATS = 4
INTRO_BEATS = 32
BLEND_START = 0.25
EQ_TRADE_BEATS = 8
POLL_SECONDS = 0.005
LAUNCH_LEAD = 0.020
MAX_PHASE_ERROR = 0.030
# Mixxx starts a deck on an audio-buffer boundary (about 46 ms here), so a launch lands
# anywhere in roughly -65..+25 ms. While the deck is still silent it is bent into time.
ALIGN_WITHIN = 0.010
ALIGN_BEND = 0.06                 # tempo bend used to close the gap, inside Mixxx's 8% range
ALIGN_REACH = 0.120               # a bigger miss is relaunched on the next bar
MIXXX_APP = Path("/Applications/Mixxx.app")
STARTUP_TIMEOUT = 45


@dataclass(frozen=True)
class Ramp:
    beats: int
    loop_beats: int
    # Optional rhythmic fader cuts on the loop: eighth notes, "x" open and "." closed,
    # repeated from ramp count `cut_from` to the end of the ramp.
    cut_from: int = 0
    cut_pattern: str = ""


@dataclass(frozen=True)
class Scratch:
    source_beat: float
    accents: tuple[float, ...]
    gain: float
    # Optional first pass: let the incoming intro ride this many counts, spin it back,
    # baby-scratch it in and drop it on the one again before the blend.
    preview_beats: int = 0
    preview_gain: float = 0.0


@dataclass(frozen=True)
class Swap:
    """Bring the incoming song in under the outgoing build; its hook lands on the outgoing hook."""
    mid_cut: float
    mid_swap_beat: int
    low_swap_beat: int


@dataclass(frozen=True)
class Drop:
    """Tease the incoming record's first hit with baby scratches, then drop it on the one."""
    run_up_beats: int                 # silent, phase-checked counts before the drop
    offsets: tuple[float, ...]        # scratch starts, in outgoing counts before the run-up
    gain: float


@dataclass(frozen=True)
class Blend:
    """A plain blend over blend_beats: channel faders only, or with a gradual bass trade."""
    style: str                        # "volume_only" or "bass_swap"


@dataclass(frozen=True)
class Chop:
    """After the blend, loop one beat of the outgoing vocal and cut it in rhythmically."""
    source_beat: float                # outgoing beat where the one-beat loop starts
    at: int                           # incoming count where the chops begin
    beats: int
    pattern: str                      # sixteenth notes, "x" open and "." closed, repeated
    gain: float


@dataclass(frozen=True)
class DemoPlan:
    outgoing: Track
    incoming: Track
    start_beat: int
    handoff_beat: int
    blend_beats: int
    fade_beat: int
    effect: Ramp | Scratch | Swap | Drop | Blend | Chop


def number(name, value, *, minimum=0, maximum=math.inf):
    if type(value) not in (int, float) or not math.isfinite(value) or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be a finite number in [{minimum}, {maximum}]")
    return float(value)


def bar(value, name, minimum=0):
    value = number(name, value, minimum=minimum)
    if value % BAR_BEATS != 0:
        raise ValueError(f"{name} must be a whole-bar beat count")
    return int(value)


def pattern(value) -> str:
    if not isinstance(value, str) or not value or set(value) - {"x", "."} or "x" not in value:
        raise ValueError('A cut pattern is a string of "x" (open) and "." (closed)')
    return value


def read_source(data: dict, music_root: Path) -> Track:
    path = (music_root / data["file"]).resolve(strict=True)
    if not path.is_relative_to(music_root) or not path.is_file():
        raise ValueError("Source file must be in music_root")
    with path.open("rb") as source:
        if file_digest(source, "sha256").hexdigest() != data["sha256"]:
            raise ValueError(f"Source recording fingerprint changed: {path.name}")
    bpm = number("bpm", data["bpm"], minimum=50, maximum=160)
    origin = number("first_beat_seconds", data["first_beat_seconds"])
    track = Track(data["artist"], data["title"], bpm, origin)
    track._path = str(path)
    return track


def read_plan(path: Path) -> DemoPlan:
    data = json.loads(path.read_text())
    fields = {"version", "music_root", "outgoing", "incoming", "start_beat",
              "handoff_beat", "blend_beats", "fade_beat"}
    variant = set(data) - fields
    kinds = ("ramp", "scratch", "swap", "drop", "blend", "chop")
    if data["version"] != 1 or len(variant) != 1 or not variant <= set(kinds):
        raise ValueError(f"Expected a version-1 plan with exactly one of: {', '.join(kinds)}")
    start = bar(data["start_beat"], "start_beat")
    handoff = bar(data["handoff_beat"], "handoff_beat", minimum=start + BAR_BEATS)
    blend = bar(data["blend_beats"], "blend_beats", minimum=GENTLE_FADE_BEATS)
    fade = bar(data["fade_beat"], "fade_beat", minimum=blend + BAR_BEATS)
    if "ramp" in data:
        ramp = data["ramp"]
        loop = bar(ramp["loop_beats"], "loop_beats", minimum=BAR_BEATS)
        beats = bar(ramp["beats"], "ramp beats", minimum=BAR_BEATS)
        if beats % loop:
            raise ValueError("The ramp must settle at a loop boundary")
        cuts = ramp.get("cuts") or {}
        effect = Ramp(beats, loop, bar(cuts["from_beat"], "cuts from_beat", minimum=BAR_BEATS) if cuts else 0,
                      pattern(cuts["pattern"]) if cuts else "")
        if effect.cut_from >= beats:
            raise ValueError("cuts must start inside the ramp")
    elif "blend" in data:
        effect = Blend(data["blend"]["style"])
        if effect.style not in ("volume_only", "bass_swap"):
            raise ValueError("blend style must be volume_only or bass_swap")
        if effect.style == "bass_swap" and blend < 2 * GENTLE_FADE_BEATS:
            raise ValueError(f"A bass swap needs at least {2 * GENTLE_FADE_BEATS} blend_beats")
    elif "chop" in data:
        chop = data["chop"]
        effect = Chop(number("chop source beat", chop["source_beat"]),
                      bar(chop["at"], "chop at", minimum=blend + BAR_BEATS),
                      bar(chop["beats"], "chop beats", minimum=BAR_BEATS), pattern(chop["pattern"]),
                      number("chop gain", chop["gain"], minimum=0.01, maximum=1))
        if effect.at + effect.beats > fade:
            raise ValueError("The chops must end before fade_beat")
    elif "drop" in data:
        entry = data["drop"]
        offsets = tuple(number("scratch offset", value, minimum=start - handoff + 0.25, maximum=-1.25)
                        for value in entry["scratch_offsets"])
        if not offsets or any(b - a < 0.75 for a, b in zip(offsets, offsets[1:])):
            raise ValueError("Scratch offsets need increasing, nonoverlapping counts that end "
                             "at least 1.25 counts before the run-up")
        effect = Drop(bar(entry["run_up_beats"], "run_up_beats", minimum=BAR_BEATS), offsets,
                      number("scratch gain", entry["gain"], minimum=0.01, maximum=1))
        if fade < effect.run_up_beats + blend + BAR_BEATS:
            raise ValueError("fade_beat must leave the incoming song playing after the outgoing fade")
    elif "swap" in data:
        trade = data["swap"]
        if blend < 2 * GENTLE_FADE_BEATS:
            raise ValueError(f"A hook swap needs at least {2 * GENTLE_FADE_BEATS} blend_beats: "
                             "one gentle fade in, then one gentle fade out")
        mids = bar(trade["mid_swap_beat"], "mid_swap_beat", minimum=GENTLE_FADE_BEATS)
        lows = bar(trade["low_swap_beat"], "low_swap_beat", minimum=mids + EQ_TRADE_BEATS)
        if lows >= blend:
            raise ValueError("low_swap_beat must come before the hook at blend_beats")
        effect = Swap(number("mid_cut", trade["mid_cut"], minimum=0.1, maximum=1), mids, lows)
    else:
        scratch = data["scratch"]
        marks = tuple(number("scratch beat", value, minimum=BLEND_START + blend,
                             maximum=min(fade, INTRO_BEATS) - 0.75) for value in scratch["beats"])
        if not marks or any(b - a < 0.75 for a, b in zip(marks, marks[1:])):
            raise ValueError("Scratch accents need increasing, nonoverlapping beats inside the intro")
        preview = scratch.get("preview") or {}
        effect = Scratch(number("scratch source beat", scratch["source_beat"]),
                         marks, number("scratch gain", scratch["gain"], minimum=0.01, maximum=1),
                         bar(preview["beats"], "preview beats", minimum=2 * BAR_BEATS) if preview else 0,
                         number("preview gain", preview["gain"], minimum=0.1, maximum=1) if preview else 0.0)
    root = (path.parent / data["music_root"]).resolve(strict=True)
    return DemoPlan(read_source(data["outgoing"], root), read_source(data["incoming"], root),
                    start, handoff, blend, fade, effect)


class LoopClock:
    """Unwrap a short, verified source loop into a monotonic beat count."""

    def __init__(self, live: Live, track: Track, start: int, beats: int):
        self.live = live
        self.track = track
        self.start = start
        self.beats = beats
        self.previous = 0.0
        self.wraps = 0

    def read(self) -> float:
        beat = self.track.beat_at(self.live.pos(1)) - self.start
        if self.previous - beat > self.beats / 2:
            self.wraps += 1
        self.previous = beat
        return beat + self.wraps * self.beats


def wait_for_clock(clock, target: float, *, timeout: float) -> float:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        beat = clock()
        if beat >= target:
            return beat
        time.sleep(POLL_SECONDS)
    raise TimeoutError(f"Mixxx clock stalled before beat {target:g}")


def ramp_in_loop(live: Live, plan: DemoPlan, ramp: Ramp) -> LoopClock:
    track, start = plan.outgoing, plan.handoff_beat
    mixxx, group = live.m, deck_group(1)
    wait_for_clock(lambda: track.beat_at(live.pos(1)), start - 0.15, timeout=8)
    # Explicit source bounds make the wrap stable across rate writes and
    # independent of Mixxx's detected grid origin on newly imported audio.
    rate = mixxx.get(group, "track_samplerate")
    mixxx.set(group, "loop_start_position", 2 * round(track.at(start) * rate))
    mixxx.set(group, "loop_end_position", 2 * round(track.at(start + ramp.loop_beats) * rate))
    mixxx.set(group, "reloop_toggle", 1)
    if mixxx.get(group, "loop_enabled") < 0.5:
        raise RuntimeError("Mixxx did not engage the outgoing loop")
    clock = LoopClock(live, track, start, ramp.loop_beats)
    wait_for_clock(clock.read, 0, timeout=4)
    target_bpm = plan.incoming.bpm
    print(f"Ramp starts on the drum loop: {track.bpm:.2f} → {target_bpm:.2f} BPM", flush=True)
    for step in range(1, ramp.beats * 8 + 1):
        fraction = step / (ramp.beats * 8)
        wait_for_clock(clock.read, step / 8, timeout=2)
        bpm = track.bpm + fraction * (target_bpm - track.bpm)
        mixxx.set(group, "rate_ratio", bpm / track.bpm)
        if ramp.cut_pattern and step >= ramp.cut_from * 8:
            eighth = (step - ramp.cut_from * 8) // 4      # deliberate rhythmic cuts on the loop
            live.vol(1, 1.0 if step == ramp.beats * 8 or ramp.cut_pattern[eighth % len(ramp.cut_pattern)] == "x" else 0.0)
    print(f"Ramp settled, Mixxx reads {mixxx.get(group, 'bpm'):.2f} BPM", flush=True)
    if abs(mixxx.get(group, "rate_ratio") - target_bpm / track.bpm) > 0.001:
        raise RuntimeError("Mixxx did not retain the outgoing target rate")
    return clock


def launch_offset(live: Live, incoming: Track, outgoing_clock, target: float, entry: float) -> float:
    """Seconds the outgoing deck is ahead of the incoming one: the median of several readings.

    Mixxx reports positions in audio-buffer steps and the two decks are read one after the
    other, so a single pair of readings can be a buffer apart (tens of ms) while the decks
    are in time. Each reading brackets the incoming position between two outgoing ones."""
    readings = []
    for _ in range(5):
        before = outgoing_clock()
        arriving = incoming.beat_at(live.pos(2))
        readings.append((before + outgoing_clock()) / 2 - target - (arriving - entry))
        time.sleep(0.004)
    return sorted(readings)[len(readings) // 2] * 60 / incoming.bpm


def align_silent_deck(live: Live, incoming: Track, outgoing_clock, target: float, entry: float) -> float:
    """Bend the still-silent incoming deck's tempo briefly until it sits on the outgoing
    beat, and return the offset that remains (seconds the outgoing deck is ahead)."""
    arrival = deck_group(2)
    offset = launch_offset(live, incoming, outgoing_clock, target, entry)
    for _ in range(3):
        if abs(offset) <= ALIGN_WITHIN or abs(offset) > ALIGN_REACH:
            break
        # Outgoing ahead means the incoming deck is behind: speed it up, and the reverse.
        live.m.set(arrival, "rate_ratio", 1 + ALIGN_BEND if offset > 0 else 1 - ALIGN_BEND)
        try:
            time.sleep(abs(offset) / ALIGN_BEND)
        finally:
            live.m.set(arrival, "rate_ratio", 1.0)
        time.sleep(0.1)                                   # let the tempo settle before reading again
        offset = launch_offset(live, incoming, outgoing_clock, target, entry)
    return offset


def launch_incoming(live: Live, plan: DemoPlan, outgoing_clock, target: float, *,
                    keep_landing: bool = False) -> float:
    """Start the incoming deck, still silent, on the outgoing beat `target` and check the phase.

    Returns the incoming beat it entered on. After a missed launch the retry is one bar
    later. With keep_landing the incoming deck is then cued one bar later too, so a later
    landing (its hook on the outgoing hook) stays where it was planned."""
    incoming = plan.incoming
    entry = 0.0
    mixxx, outgoing, arrival = live.m, deck_group(1), deck_group(2)
    live.eq(2, low=0.0)
    lead_beats = LAUNCH_LEAD * incoming.bpm / 60
    for attempt in range(2):
        # Allow for the whole lead-in: a long one outlasts any fixed limit.
        lead_in = (target - outgoing_clock()) * 60 / min(plan.outgoing.bpm, incoming.bpm)
        wait_for_clock(outgoing_clock, target - lead_beats, timeout=max(8.0, lead_in + 4.0))
        mixxx.set(arrival, "play", 1)
        wait_for_clock(lambda: incoming.beat_at(live.pos(2)), entry + BLEND_START, timeout=2)
        landed = launch_offset(live, incoming, outgoing_clock, target, entry)
        offset = align_silent_deck(live, incoming, outgoing_clock, target, entry)
        print(f"Beat-1 launch: outgoing ahead by {landed * 1000:+.1f} ms, {offset * 1000:+.1f} ms after "
              "aligning the silent deck", flush=True)
        if abs(offset) <= MAX_PHASE_ERROR:
            break
        mixxx.set(arrival, "play", 0)
        if attempt == 1:
            raise RuntimeError("Audition stopped after two launch phase misses")
        print("Incoming deck still muted, retrying on the next bar", flush=True)
        target += BAR_BEATS
        if keep_landing:
            entry += BAR_BEATS
        mixxx.set(arrival, "playposition", incoming.at(entry) / mixxx.get(arrival, "duration"))
    return entry


def launch_handoff(live: Live, plan: DemoPlan, outgoing_clock, target: float) -> None:
    launch_incoming(live, plan, outgoing_clock, target)
    incoming = plan.incoming
    outgoing, arrival = deck_group(1), deck_group(2)
    # The incoming fader starts a quarter beat into the overlap. Keep the bass with one deck at a time.
    start_beat = BLEND_START
    halfway = start_beat + plan.blend_beats / 2
    for start, end, lanes in (
        (start_beat, halfway, [(outgoing, "volume", 1.0, 0.5), (arrival, "volume", 0.0, 0.5),
                      (eq_group(1), "parameter1", 1.0, 0.0)]),
        (halfway, start_beat + plan.blend_beats, [(outgoing, "volume", 0.5, 0.0), (arrival, "volume", 0.5, 1.0),
                       (eq_group(2), "parameter1", 0.0, 1.0)]),
    ):
        live.automate(2, incoming, start, end, lanes, curve="linear")
    live.stop(1)


def ride_lanes(live: Live, track: Track, lanes, end_beat: float, marks=()) -> None:
    """Move each (group, key, ((beat, value), ...)) lane along its straight segments,
    timed by the incoming deck's beats. A lane holds its first and last value outside them."""
    for group, key, points in lanes:
        for (b0, v0), (b1, v1) in zip(points, points[1:]):
            check_gentle_fader(b1 - b0, [(group, key, v0, v1)])
    marks = sorted(marks)
    while True:
        beat = track.beat_at(live.pos(2))
        for group, key, points in lanes:
            value = points[0][1] if beat <= points[0][0] else points[-1][1]
            for (b0, v0), (b1, v1) in zip(points, points[1:]):
                if b0 <= beat < b1:
                    value = v0 + (v1 - v0) * (beat - b0) / (b1 - b0)
            live.m.set(group, key, value)
        while marks and beat >= marks[0][0]:
            print(marks.pop(0)[1], flush=True)
        if beat >= end_beat:
            return
        if live.m.get(deck_group(2), "play") < 0.5:
            raise RuntimeError("The incoming deck stopped during the swap")
        time.sleep(0.02)


def hook_swap(live: Live, plan: DemoPlan, swap: Swap, entry: float = 0.0) -> None:
    """Under the outgoing build: incoming fader up with no bass and cut mids, trade the
    mids, trade the bass into the hook, and fade the outgoing song out over 16 counts.
    `entry` is the incoming beat the deck started on (one bar in after a launch retry)."""
    outgoing, arrival = deck_group(1), deck_group(2)
    hook, start = plan.blend_beats, entry + BLEND_START
    live.m.set(eq_group(2), "parameter2", swap.mid_cut)
    lanes = [
        (arrival, "volume", ((start, 0.0), (start + GENTLE_FADE_BEATS, 1.0))),
        (eq_group(2), "parameter2", ((swap.mid_swap_beat, swap.mid_cut), (swap.mid_swap_beat + EQ_TRADE_BEATS, 1.0))),
        (eq_group(1), "parameter2", ((swap.mid_swap_beat, 1.0), (swap.mid_swap_beat + EQ_TRADE_BEATS, swap.mid_cut))),
        (eq_group(2), "parameter1", ((swap.low_swap_beat, 0.0), (hook, 1.0))),
        (eq_group(1), "parameter1", ((swap.low_swap_beat, 1.0), (hook, 0.0))),
        (outgoing, "volume", ((hook - GENTLE_FADE_BEATS + BLEND_START, 1.0), (hook + BLEND_START, 0.0))),
    ]
    marks = [(start, "Incoming song comes up under the build: no bass, mids cut"),
             (swap.mid_swap_beat, "Mids swap"), (swap.low_swap_beat, "Bass swap"),
             (hook, "Incoming hook lands where the outgoing hook would")]
    ride_lanes(live, plan.incoming, lanes, hook + BLEND_START, marks)
    live.stop(1)


def scratch_accent(live: Live, plan: DemoPlan, scratch: Scratch, beat: float) -> None:
    outgoing, incoming = plan.outgoing, plan.incoming
    mixxx, group = live.m, deck_group(1)
    # Cue into a short chord and drum hit on the same recording used in the
    # blend. Mixxx's scratch control can scrub that recording while paused.
    mixxx.set(group, "playposition", outgoing.at(scratch.source_beat) / mixxx.get(group, "duration"))
    mixxx.set(group, "scratch2", 0)
    mixxx.set(group, "scratch2_enable", 1)
    try:
        live.wait(2, incoming.at(beat))
        mixxx.set(group, "scratch2", 1.6)
        live.vol(1, scratch.gain)
        live.wait(2, incoming.at(beat + 0.24))
        mixxx.set(group, "scratch2", -1.3)
        live.wait(2, incoming.at(beat + 0.52))
        live.cut([(group, "volume", 0.0)], seconds=0.018)
    finally:
        live.vol(1, 0)
        mixxx.set(group, "scratch2", 0)
        mixxx.set(group, "scratch2_enable", 0)


def plain_blend(live: Live, plan: DemoPlan, blend: Blend) -> None:
    """volume_only: both channel faders cross steadily over the whole blend, no EQ.
    bass_swap: incoming up with no bass, the bass trades gradually around the middle,
    then the outgoing song fades."""
    outgoing, arrival = deck_group(1), deck_group(2)
    length, start = plan.blend_beats, BLEND_START
    if blend.style == "volume_only":
        live.eq(2)                                       # no EQ at all: faders only
        lanes = [(arrival, "volume", ((start, 0.0), (start + length, 1.0))),
                 (outgoing, "volume", ((start, 1.0), (start + length, 0.0)))]
        marks = [(start, f"Faders only, {length} counts"), (length / 2, "Halfway")]
    else:
        middle = length / 2
        lanes = [(arrival, "volume", ((start, 0.0), (start + GENTLE_FADE_BEATS, 1.0))),
                 (eq_group(2), "parameter1", ((middle - EQ_TRADE_BEATS / 2, 0.0), (middle + EQ_TRADE_BEATS / 2, 1.0))),
                 (eq_group(1), "parameter1", ((middle - EQ_TRADE_BEATS / 2, 1.0), (middle + EQ_TRADE_BEATS / 2, 0.0))),
                 (outgoing, "volume", ((length - GENTLE_FADE_BEATS + start, 1.0), (length + start, 0.0)))]
        marks = [(start, "Incoming song up, no bass yet"), (middle - EQ_TRADE_BEATS / 2, "Bass trades gradually"),
                 (middle + EQ_TRADE_BEATS / 2, "Bass is with the incoming song"),
                 (length - GENTLE_FADE_BEATS + start, "Outgoing song fades")]
    ride_lanes(live, plan.incoming, lanes, length + start, marks)
    live.stop(1)


def loop_chops(live: Live, plan: DemoPlan, chop: Chop) -> None:
    """Loop one beat of the outgoing vocal and open its fader on a sixteenth-note pattern
    over the incoming groove. The cuts are a deliberate rhythm, like beat juggling."""
    outgoing, incoming = plan.outgoing, plan.incoming
    mixxx, group = live.m, deck_group(1)
    rate = mixxx.get(group, "track_samplerate")
    mixxx.set(group, "playposition", outgoing.at(chop.source_beat) / mixxx.get(group, "duration"))
    mixxx.set(group, "loop_start_position", 2 * round(outgoing.at(chop.source_beat) * rate))
    mixxx.set(group, "loop_end_position", 2 * round(outgoing.at(chop.source_beat + 1) * rate))
    mixxx.set(group, "reloop_toggle", 1)
    if mixxx.get(group, "loop_enabled") < 0.5:
        raise RuntimeError("Mixxx did not engage the one-beat vocal loop")
    live.eq(1, low=0.0)                                  # the groove's bass stays with the incoming song
    live.vol(1, 0)
    live.wait(2, incoming.at(chop.at), lead=LAUNCH_LEAD)
    mixxx.set(group, "play", 1)
    print("Vocal loop chops over the incoming groove", flush=True)
    try:
        for sixteenth in range(chop.beats * 4):
            live.wait(2, incoming.at(chop.at + sixteenth / 4))
            live.vol(1, chop.gain if chop.pattern[sixteenth % len(chop.pattern)] == "x" else 0.0)
        live.wait(2, incoming.at(chop.at + chop.beats))
    finally:
        live.vol(1, 0)
        live.stop(1)


def catch_and_drop(live: Live, plan: DemoPlan, drop: Drop) -> None:
    """Baby-scratch the incoming record's first hit over the outgoing song, run it up
    silently for a phase check, open it on the one, and fade the outgoing song gently."""
    outgoing, incoming = plan.outgoing, plan.incoming
    mixxx, leaving, arrival = live.m, deck_group(1), deck_group(2)
    duration = mixxx.get(arrival, "duration")
    hit = incoming.at(drop.run_up_beats) / duration            # the sound that will land on the one
    mixxx.set(arrival, "scratch2", 0)
    mixxx.set(arrival, "scratch2_enable", 1)
    try:
        for offset in drop.offsets:
            beat = plan.handoff_beat + offset
            mixxx.set(arrival, "playposition", hit)
            live.wait(1, outgoing.at(beat))
            print("Baby scratch", flush=True)
            mixxx.set(arrival, "scratch2", 1.6)
            live.vol(2, drop.gain)
            live.wait(1, outgoing.at(beat + 0.24))
            mixxx.set(arrival, "scratch2", -1.3)
            live.wait(1, outgoing.at(beat + 0.52))
            live.cut([(arrival, "volume", 0.0)], seconds=0.018)
    finally:
        live.vol(2, 0)
        mixxx.set(arrival, "scratch2", 0)
        mixxx.set(arrival, "scratch2_enable", 0)
    mixxx.set(arrival, "playposition", incoming.at(0) / duration)
    launch_incoming(live, plan, lambda: outgoing.beat_at(live.pos(1)), plan.handoff_beat)   # silent run-up
    live.wait(2, incoming.at(drop.run_up_beats), lead=0.02)
    live.eq(2)                                                 # full range for the drop
    mixxx.set(eq_group(1), "parameter1", 0.0)                   # the bass belongs to the new record
    live.cut([(arrival, "volume", 1.0)], seconds=0.02)          # a deliberate cut-in on the one
    print("Drop on the one; the outgoing song fades over 16 counts", flush=True)
    start = drop.run_up_beats + BLEND_START
    live.automate(2, incoming, start, start + plan.blend_beats, [(leaving, "volume", 1.0, 0.0)], curve="linear")
    live.stop(1)


def preview_and_reset(live: Live, plan: DemoPlan, scratch: Scratch) -> float:
    """Let the incoming intro ride over the outgoing record, spin it back, baby-scratch it
    in, and leave it cued at its first beat. Returns the outgoing beat for the re-drop."""
    outgoing, incoming = plan.outgoing, plan.incoming
    mixxx, arrival = live.m, deck_group(2)
    clock = lambda: outgoing.beat_at(live.pos(1))

    def recue() -> None:
        mixxx.set(arrival, "playposition", incoming.at(0) / mixxx.get(arrival, "duration"))

    launch_incoming(live, plan, clock, plan.handoff_beat)       # silent, bass out, phase checked
    landed = round((clock() - incoming.beat_at(live.pos(2))) / BAR_BEATS) * BAR_BEATS
    print(f"Preview: the incoming beat rides {scratch.preview_beats // BAR_BEATS} bars, bass still with the outgoing record",
          flush=True)
    live.cut([(arrival, "volume", scratch.preview_gain)])       # a deliberate cut-in: "drop it on the one"
    live.wait(2, incoming.at(scratch.preview_beats - 1))
    print("Spin back", flush=True)
    mixxx.set(arrival, "scratch2", -3.0)
    mixxx.set(arrival, "scratch2_enable", 1)
    try:
        live.cut([(arrival, "volume", 0.0)], seconds=0.3)       # the spin-back closes its own fader
    finally:
        mixxx.set(arrival, "play", 0)
        live.vol(2, 0)
        mixxx.set(arrival, "scratch2", 0)
        mixxx.set(arrival, "scratch2_enable", 0)
    recue()
    live.eq(2)
    gap = landed + scratch.preview_beats                         # one bar of the outgoing record alone
    mixxx.set(arrival, "scratch2", 0)
    mixxx.set(arrival, "scratch2_enable", 1)
    try:
        live.wait(1, outgoing.at(gap + 2.5))
        print("Baby scratch back in", flush=True)
        mixxx.set(arrival, "scratch2", 1.6)
        live.vol(2, scratch.gain)
        live.wait(1, outgoing.at(gap + 2.74))
        mixxx.set(arrival, "scratch2", -1.3)
        live.wait(1, outgoing.at(gap + 3.02))
        live.cut([(arrival, "volume", 0.0)], seconds=0.018)
    finally:
        live.vol(2, 0)
        mixxx.set(arrival, "scratch2", 0)
        mixxx.set(arrival, "scratch2_enable", 0)
    recue()
    print("Drop it on the one again", flush=True)
    return gap + BAR_BEATS


def audition(plan: DemoPlan, port: int) -> None:
    outgoing, incoming = plan.outgoing, plan.incoming
    with MixxxControl(port=port) as mixxx:
        if mixxx.get("[Recording]", "status") != 0:
            raise RuntimeError("Stop the active Mixxx recording before starting this audition")
        for deck in (1, 2):
            group = deck_group(deck)
            # A stopped track left by an earlier audition is replaced on load.
            if mixxx.get(group, "play"):
                raise RuntimeError("Stop decks 1 and 2 before the audition")
        live = Live(mixxx)
        try:
            live.prepare((1, 2), master_gain=0.72)
            live.save_set("[Master]", "enabled", 1)
            for deck in (1, 2):
                group = deck_group(deck)
                for key, value in (("sync_enabled", 0), ("quantize", 0), ("keylock", 1), ("rate_ratio", 1)):
                    live.save_set(group, key, value)
            needed = abs(incoming.bpm / outgoing.bpm - 1)       # Mixxx clamps rate_ratio to its tempo range
            if needed > mixxx.get(deck_group(1), "rateRange") - 0.005:
                live.save_set(deck_group(1), "rateRange", next(r for r in (0.16, 0.24, 0.5, 0.9) if r > needed + 0.005))
            live.load(1, outgoing, plan.start_beat)
            live.load(2, incoming, 0)
            for deck in (1, 2):
                mixxx.set(deck_group(deck), "quantize", 0)

            effect = plan.effect
            latest_outgoing = plan.handoff_beat
            if isinstance(effect, Ramp):
                latest_outgoing += effect.loop_beats
            elif isinstance(effect, Swap):
                latest_outgoing += BAR_BEATS + plan.blend_beats + BLEND_START
            elif isinstance(effect, Drop):
                latest_outgoing += BAR_BEATS + effect.run_up_beats + plan.blend_beats + BLEND_START
            elif isinstance(effect, Chop):
                latest_outgoing = max(latest_outgoing + BAR_BEATS + plan.blend_beats + BLEND_START, effect.source_beat + 1)
            elif isinstance(effect, Blend):
                latest_outgoing += BAR_BEATS + plan.blend_beats + BLEND_START
            else:
                latest_outgoing += BAR_BEATS + plan.blend_beats + BLEND_START
                if effect.preview_beats:                 # preview, one bar alone, and a possible retry bar
                    latest_outgoing += effect.preview_beats + 2 * BAR_BEATS
            for deck, end in ((1, outgoing.at(latest_outgoing)),
                              (2, incoming.at(plan.fade_beat + GENTLE_FADE_BEATS))):
                if end >= mixxx.get(deck_group(deck), "duration"):
                    raise ValueError(f"The proposed audition exceeds deck {deck}'s source duration")

            if isinstance(effect, (Scratch, Swap, Drop, Blend, Chop)):
                mixxx.set(deck_group(1), "rate_ratio", incoming.bpm / outgoing.bpm)
            live.vol(1, 1)
            mixxx.set(deck_group(1), "play", 1)
            if isinstance(effect, Ramp):
                clock = ramp_in_loop(live, plan, effect)
                launch_handoff(live, plan, clock.read, effect.beats + effect.loop_beats)
            elif isinstance(effect, Swap):
                entry = launch_incoming(live, plan, lambda: outgoing.beat_at(live.pos(1)), plan.handoff_beat,
                                        keep_landing=True)
                hook_swap(live, plan, effect, entry)
            elif isinstance(effect, Drop):
                catch_and_drop(live, plan, effect)
            elif isinstance(effect, Blend):
                launch_incoming(live, plan, lambda: outgoing.beat_at(live.pos(1)), plan.handoff_beat)
                plain_blend(live, plan, effect)
            elif isinstance(effect, Chop):
                launch_handoff(live, plan, lambda: outgoing.beat_at(live.pos(1)), plan.handoff_beat)
                loop_chops(live, plan, effect)
            else:
                target = preview_and_reset(live, plan, effect) if effect.preview_beats else plan.handoff_beat
                launch_handoff(live, plan, lambda: outgoing.beat_at(live.pos(1)), target)
                print("Scratch window: the incoming deck holds the backbeat", flush=True)
                live.eq(1, low=0.0)
                for beat in effect.accents:
                    scratch_accent(live, plan, effect, beat)
            live.wait(2, incoming.at(plan.fade_beat))
            fade_out(live, deck=2, clock_deck=2, clock_track=incoming, start_beat=plan.fade_beat)
        finally:
            live.restore()
            for deck in live.decks:
                mixxx.set(deck_group(deck), "eject", 1)


def ready_mixxx_port(explicit: int | None) -> int:
    port = explicit if explicit is not None else DEFAULT_PORT
    launch = f"open -a {MIXXX_APP} --args --control-api-port {port}"
    try:
        return discover_mixxx_control_port(explicit=explicit)
    except MixxxControlUnavailable as exc:
        if explicit is not None:
            raise MixxxControlUnavailable(f"{exc}. Use the running API's port or omit --port.") from exc
        raise MixxxControlUnavailable(f"{exc}. Quit Mixxx and reopen the patched app with: {launch}") from exc
    except MixxxNotRunning:
        if not MIXXX_APP.is_dir():
            raise MixxxNotRunning(f"Start the patched Mixxx with --control-api-port {port}.") from None

    print(f"Starting patched Mixxx on port {port}…", flush=True)
    subprocess.run(["open", "-a", str(MIXXX_APP), "--args", "--control-api-port", str(port)], check=True)
    deadline = time.monotonic() + STARTUP_TIMEOUT
    while time.monotonic() < deadline:
        if validates_mixxx_control(port):
            return port
        time.sleep(0.25)
    raise MixxxControlUnavailable(f"Mixxx did not answer on port {port} after {STARTUP_TIMEOUT} seconds. "
                                  "Check its window for a startup or audio-device prompt.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--port", type=int, help="Mixxx control port override (default: auto-discover)")
    run = parser.add_mutually_exclusive_group(required=True)
    run.add_argument("--dry-run", action="store_true")
    run.add_argument("--live", action="store_true")
    args = parser.parse_args()
    if args.port is not None and not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    try:
        plan = read_plan(args.plan)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(f"{args.plan}: {exc}")
    outgoing, incoming = plan.outgoing, plan.incoming
    print(f"Deck 1: {outgoing.artist} — {outgoing.title}, cue {outgoing.at(plan.start_beat):.3f}s")
    print(f"Deck 2: {incoming.artist} — {incoming.title}, cue {incoming.at(0):.3f}s")
    if isinstance(plan.effect, Ramp):
        print(f"{outgoing.bpm:.2f} → {incoming.bpm:.2f} BPM over {plan.effect.beats} beats "
              f"on a {plan.effect.loop_beats}-beat loop, starting at {outgoing.at(plan.handoff_beat):.3f}s.")
        if plan.effect.cut_pattern:
            print(f"Rhythmic cuts \"{plan.effect.cut_pattern}\" (eighth notes) from ramp count {plan.effect.cut_from}.")
    elif isinstance(plan.effect, Blend):
        style = "faders only, no EQ" if plan.effect.style == "volume_only" else "gradual bass trade around the middle"
        print(f"Incoming enters at outgoing {outgoing.at(plan.handoff_beat):.3f}s: {style}.")
    elif isinstance(plan.effect, Chop):
        chop = plan.effect
        print(f"Handoff at {outgoing.at(plan.handoff_beat):.3f}s. One-beat vocal loop from outgoing {outgoing.at(chop.source_beat):.3f}s, "
              f"chopped \"{chop.pattern}\" for {chop.beats} counts from incoming count {chop.at}.")
    elif isinstance(plan.effect, Drop):
        drop = plan.effect
        scratches = ", ".join(f"{outgoing.at(plan.handoff_beat + offset):.2f}s" for offset in drop.offsets)
        print(f"Baby scratches of the incoming hit at outgoing {scratches}. Silent run-up from outgoing "
              f"{outgoing.at(plan.handoff_beat):.3f}s; the drop lands {drop.run_up_beats} counts later "
              f"({incoming.at(drop.run_up_beats):.3f}s of the incoming song). The outgoing song then fades over "
              f"{plan.blend_beats} counts.")
    elif isinstance(plan.effect, Swap):
        print(f"Incoming enters at outgoing {outgoing.at(plan.handoff_beat):.3f}s, {plan.blend_beats} counts before the hook. "
              f"Mids swap at count {plan.effect.mid_swap_beat}, bass at count {plan.effect.low_swap_beat}; "
              f"the incoming hook lands at {incoming.at(plan.blend_beats):.3f}s "
              f"where the outgoing hook ({outgoing.at(plan.handoff_beat + plan.blend_beats):.3f}s) would.")
    else:
        if plan.effect.preview_beats:
            print(f"Preview first: the incoming intro rides {plan.effect.preview_beats} counts from outgoing "
                  f"{outgoing.at(plan.handoff_beat):.3f}s, spins back, and drops again "
                  f"{plan.effect.preview_beats + BAR_BEATS} counts later.")
        print(f"Handoff at {outgoing.at(plan.handoff_beat + (plan.effect.preview_beats + BAR_BEATS if plan.effect.preview_beats else 0)):.3f}s. "
              f"Scratch accents on incoming beat offsets {', '.join(map(str, plan.effect.accents))}.")
    if isinstance(plan.effect, (Swap, Drop)):
        print(f"Final fade at incoming beat offset {plan.fade_beat}.")
    else:
        print(f"Blend for {plan.blend_beats} counts; final fade at incoming beat offset {plan.fade_beat}.")
    if args.live:
        try:
            port = ready_mixxx_port(args.port)
            print(f"Using Mixxx control API on port {port}.", flush=True)
            audition(plan, port)
        except (RuntimeError, OSError, ValueError, subprocess.CalledProcessError) as exc:
            parser.exit(1, f"Mixxx audition stopped: {exc}\n")


if __name__ == "__main__":
    main()
