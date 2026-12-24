"""Did the incoming deck come in on the beat the plan asked for?

A blend is started open loop: wait for a beat on the outgoing deck, press play,
sync, sometimes jump one beat. Nothing read back which beat the incoming deck
had actually landed on, so when a start slipped by a beat the blend played kick
on snare and the log still said everything was fine.

Silent trials on the real decks (2026-12-23, 114 starts, both faders at zero)
found the start sequence itself exact every time. The slips came from the step
before it: about one load in forty left the incoming song parked on Mixxx's
own intro marker instead of our cue, which for many songs is exactly one beat
early (see ``run_mix_plan.cue_deck``).

This module holds the arithmetic and one corrective jump. It reads both decks
on Mixxx's own beat grid, says how many beats the incoming deck is away from
the plan, and jumps it back while its fader is still closed. It never moves a
fader, never stops a deck and never raises into a live mix: when a read fails
it reports "not measured" and the blend carries on as before.
"""
from __future__ import annotations

import math
import os
import time

# Give the engine this long to apply play, sync and any jump before reading.
SETTLE_S = 0.15
# A measured slip must be this close to a whole beat to be believed.
WHOLE_BEAT_TOLERANCE = 0.2
# After sync the two tempos are equal, or one grid counts twice per beat.
TEMPO_RATIOS = (0.5, 1.0, 2.0)
TEMPO_RATIO_TOLERANCE = 0.01
# A cue this far (in beats) from every grid beat has no "beat it should land on".
ON_GRID_BEATS = 0.35
# Never jump further than this many incoming beats to repair a landing.
MAX_CORRECTION_BEATS = 4.0
# The coarse position slider updates at 15 Hz; the fast clock must agree with it.
COARSE_AGREEMENT_S = 0.15
# One read of both decks must be this quick to count as one instant.
MAX_READ_SPAN_S = 0.08

MODES = ("fix", "check", "off")


def mode(value: str | None = None) -> str:
    """fix (default): check and repair. check: report only. off: do nothing."""
    chosen = (value or os.environ.get("CLAWDJ_LANDING") or "fix").strip().lower()
    return chosen if chosen in MODES else "fix"


def deck_clock(mixxx, group: str, *, clock=time.perf_counter) -> dict | None:
    """Where a deck is on Mixxx's own beat grid, at one instant.

    ``beat_prev`` / ``beat_next`` / ``beat_distance`` are written on every audio
    callback, unlike the 15 Hz ``playposition`` slider. Three reads cannot be
    atomic, so the previous beat is read twice: if a beat boundary passed in
    between, read again. Returns None when the deck cannot be read reliably.
    """
    try:
        rate = float(mixxx.get(group, "track_samplerate"))
        duration = float(mixxx.get(group, "duration"))
        if not (math.isfinite(rate) and rate > 0 and math.isfinite(duration) and duration > 0):
            return None
        for _ in range(4):
            prev = float(mixxx.get(group, "beat_prev"))
            before = clock()
            fraction = float(mixxx.get(group, "beat_distance"))
            after = clock()
            nxt = float(mixxx.get(group, "beat_next"))
            again = float(mixxx.get(group, "beat_prev"))
            if prev != again:
                continue
            if not all(math.isfinite(v) for v in (prev, nxt, fraction)):
                return None
            if nxt <= prev or not 0.0 <= fraction <= 1.0:
                return None
            beat_seconds = (nxt - prev) / 2.0 / rate
            seconds = prev / 2.0 / rate + fraction * beat_seconds
            coarse = float(mixxx.get(group, "playposition")) * duration
            if abs(seconds - coarse) > COARSE_AGREEMENT_S + beat_seconds * 0.05:
                continue
            return {
                "seconds": seconds,
                "beat_seconds": beat_seconds,
                # source second of the grid beat just behind the playhead
                "grid_seconds": prev / 2.0 / rate,
                "at": (before + after) / 2.0,
                "bpm": float(mixxx.get(group, "bpm")),
            }
    except Exception:
        return None
    return None


def parked_cue(mixxx, group: str, requested_seconds: float | None) -> dict | None:
    """Describe a stopped, freshly cued deck: where it sits and its grid beat.

    Called once after a load. ``beat_seconds`` and ``grid_beat_seconds`` come
    from Mixxx's live grid, so a plan measured on an older grid is still judged
    on the grid the deck will actually sync with.
    """
    try:
        rate = float(mixxx.get(group, "track_samplerate"))
        duration = float(mixxx.get(group, "duration"))
        if not (rate > 0 and duration > 0):
            return None
        actual = float(mixxx.get(group, "playposition")) * duration
        prev = float(mixxx.get(group, "beat_prev")) / 2.0 / rate
        nxt = float(mixxx.get(group, "beat_next")) / 2.0 / rate
        if not all(math.isfinite(v) for v in (actual, prev, nxt)) or nxt <= prev:
            return None
        beat_seconds = nxt - prev
        wanted = actual if requested_seconds is None else float(requested_seconds)
        # The grid beat the requested cue names, if it names one at all.
        offset = (wanted - prev) / beat_seconds
        nearest = round(offset)
        on_grid = abs(offset - nearest) <= ON_GRID_BEATS
        return {
            "requested_seconds": None if requested_seconds is None else float(requested_seconds),
            "actual_seconds": actual,
            "beat_seconds": beat_seconds,
            "grid_beat_seconds": prev + nearest * beat_seconds if on_grid else None,
            "off_grid_beats": round(offset - nearest, 3),
        }
    except Exception:
        return None


def anchor_seconds(phase_anchor: dict | None) -> float | None:
    """Source second of the planned fade anchor on the outgoing song."""
    if not phase_anchor:
        return None
    try:
        bpm = float(phase_anchor["grid_bpm"])
        first = float(phase_anchor["first_beat_seconds"])
        beat = float(phase_anchor["planned_anchor_beat_index"])
    except (KeyError, TypeError, ValueError):
        return None
    if not all(math.isfinite(v) for v in (bpm, first, beat)) or bpm <= 0:
        return None
    return first + beat * 60.0 / bpm


def tempo_ratio(incoming_bpm: float, outgoing_bpm: float) -> float | None:
    """0.5, 1 or 2 when the decks are tempo locked; None when they are not."""
    if not (incoming_bpm > 0 and outgoing_bpm > 0):
        return None
    raw = incoming_bpm / outgoing_bpm
    for ratio in TEMPO_RATIOS:
        if abs(raw / ratio - 1.0) <= TEMPO_RATIO_TOLERANCE:
            return ratio
    return None


def measure(
    mixxx,
    *,
    out_group: str,
    in_group: str,
    planned_anchor_seconds: float | None,
    cue_grid_seconds: float,
    jump_beats: float = 0.0,
    nudge_ms: float = 0.0,
    anchor_time: float | None = None,
    clock=time.perf_counter,
) -> dict | None:
    """Read both decks once and compare them with the plan. None = not measured.

    All slips are in incoming grid beats. Positive means the incoming deck is
    behind: it has to jump forward by that much.

    ``start_slip``: the incoming deck against the outgoing beat the start was
    actually anchored on. Zero unless sync snapped to the wrong beat, a jump was
    lost or doubled, or the song was parked on the wrong beat.

    ``anchor_slip``: how many outgoing grid beats the real anchor was from the
    planned one. The runtime bar guard keeps this a multiple of four.
    """
    for _ in range(3):
        outgoing = deck_clock(mixxx, out_group, clock=clock)
        incoming = deck_clock(mixxx, in_group, clock=clock)
        if outgoing is None or incoming is None:
            return None
        if abs(incoming["at"] - outgoing["at"]) <= MAX_READ_SPAN_S:
            break
    else:
        return None
    ratio = tempo_ratio(incoming["bpm"], outgoing["bpm"])
    if ratio is None:
        return {"locked": False, "incoming_bpm": incoming["bpm"], "outgoing_bpm": outgoing["bpm"]}
    out_beats_per_second = outgoing["bpm"] / 60.0
    # Incoming grid beats played since its cue beat, with the planned jump and
    # any millisecond nudge taken out, so "as planned" reads zero.
    since_cue = (incoming["seconds"] - cue_grid_seconds) / incoming["beat_seconds"]
    since_cue -= float(jump_beats)
    # a nudge is source milliseconds on the incoming song
    since_cue -= float(nudge_ms or 0.0) / 1000.0 / incoming["beat_seconds"]
    result = {
        "locked": True,
        "ratio": ratio,
        "incoming_seconds": round(incoming["seconds"], 4),
        "outgoing_seconds": round(outgoing["seconds"], 4),
        "anchor_slip": None,
        "anchor_late_beats": None,
        "start_slip": None,
        "total_slip": None,
    }
    # The outgoing deck, moved to the instant the incoming deck was read.
    out_seconds = outgoing["seconds"] + (incoming["at"] - outgoing["at"]) * out_beats_per_second * outgoing["beat_seconds"]
    if anchor_time is not None:
        # Outgoing grid beats played since the anchor wait returned.
        since_anchor_event = (incoming["at"] - anchor_time) * out_beats_per_second
        if planned_anchor_seconds is not None:
            since_planned = (out_seconds - planned_anchor_seconds) / outgoing["beat_seconds"]
            at_event = since_planned - since_anchor_event
            anchor_slip = round(at_event)
            result["anchor_slip"] = int(anchor_slip)
            result["anchor_late_beats"] = round(at_event - anchor_slip, 3)
            # the beat the start was really anchored on
            since_anchor = since_planned - anchor_slip
        else:
            # No planned anchor: the anchor is the outgoing grid beat nearest the event.
            on_grid = (out_seconds - outgoing["grid_seconds"]) / outgoing["beat_seconds"] - since_anchor_event
            since_anchor = since_anchor_event + (on_grid - round(on_grid))
        result["start_slip"] = round(since_anchor * ratio - since_cue, 3)
    if planned_anchor_seconds is not None:
        since_planned = (out_seconds - planned_anchor_seconds) / outgoing["beat_seconds"]
        result["total_slip"] = round(since_planned * ratio - since_cue, 3)
    return result


def _whole(value: float, unit: float) -> tuple[float, float]:
    """(nearest multiple of ``unit``, what is left over)."""
    nearest = round(value / unit) * unit
    return nearest, value - nearest


def judge(measured: dict | None, *, guarded: bool) -> dict:
    """Turn a measurement into a verdict and the one jump that repairs it.

    ``guarded``: the ride before this blend was a plain one under the runtime
    bar guard, so its planned anchor is trustworthy and a missed anchor beat is
    repaired too. Otherwise only the start itself is judged.

    Returns {"status", "correction_beats", "detail"}. Status is one of
    ``on_plan``, ``slipped`` (repairable), ``unclear`` (measured but not a clean
    whole beat, or too far), ``not_locked`` and ``not_measured``.
    """
    if measured is None:
        return {"status": "not_measured", "correction_beats": 0.0, "detail": "decks could not be read"}
    if not measured.get("locked"):
        return {"status": "not_locked", "correction_beats": 0.0, "detail": "tempos are not locked"}
    ratio = float(measured["ratio"])
    # An outgoing double-time grid beat is half an incoming beat.
    unit = 0.5 if ratio == 0.5 else 1.0
    bar = 4.0 * ratio  # incoming grid beats in four outgoing grid beats
    start = measured.get("start_slip")
    total = measured.get("total_slip")
    if guarded and total is not None:
        slip, source = float(total), "planned anchor"
    elif start is not None:
        slip, source = float(start), "start"
    else:
        return {"status": "not_measured", "correction_beats": 0.0, "detail": "no anchor to judge against"}
    whole, left = _whole(slip, unit)
    if abs(left) > WHOLE_BEAT_TOLERANCE * unit:
        return {
            "status": "unclear",
            "correction_beats": 0.0,
            "detail": f"{slip:+.2f} beats from the {source} is not a whole beat",
        }
    if guarded and total is not None:
        # The bar guard keeps the anchor a multiple of four grid beats; whole
        # bars are not a slip.
        whole = (whole + bar / 2.0) % bar - bar / 2.0
        if whole == -bar / 2.0:
            whole = bar / 2.0
    if whole == 0:
        return {"status": "on_plan", "correction_beats": 0.0, "detail": f"on its planned beat ({source})"}
    if abs(whole) > MAX_CORRECTION_BEATS:
        return {
            "status": "unclear",
            "correction_beats": 0.0,
            "detail": f"{whole:+g} beats from the {source} is further than a repair jump goes",
        }
    return {
        "status": "slipped",
        "correction_beats": float(whole),
        "detail": f"{abs(whole):g} beat{'s' if abs(whole) != 1 else ''} "
                  f"{'late' if whole > 0 else 'early'} against the {source}",
    }


_DIRECT_JUMPS = (0.5, 1.0, 2.0, 4.0)


def jump(mixxx, group: str, beats: float, *, sleep=time.sleep) -> None:
    """Jump a playing deck by whole (or half) grid beats, forward when positive."""
    if not beats:
        return
    size, direction = abs(float(beats)), ("forward" if beats > 0 else "backward")
    if size in _DIRECT_JUMPS:
        mixxx.set(group, f"beatjump_{size:g}_{direction}", 1)
        return
    saved = mixxx.get(group, "beatjump_size")
    mixxx.set(group, "beatjump_size", size)
    try:
        mixxx.set(group, f"beatjump_{direction}", 1)
        sleep(SETTLE_S)
    finally:
        mixxx.set(group, "beatjump_size", saved)


def repair_beats(verdict: dict, measured: dict | None, *, incoming_beat_seconds: float, guarded: bool) -> float:
    """The jump to make for a ``slipped`` verdict, or 0 when none is safe.

    A backward jump must not run the deck off the front of the file. Under the
    bar guard the same bar position is one bar further on, so jump forward
    there instead. Without the guard there is no such equivalent: leave it.
    """
    beats = float(verdict.get("correction_beats") or 0.0)
    if verdict.get("status") != "slipped" or not beats or not measured:
        return 0.0
    if beats > 0:
        return beats
    if float(measured.get("incoming_seconds") or 0.0) + beats * incoming_beat_seconds >= 0.0:
        return beats
    if not guarded:
        return 0.0
    forward = beats + 4.0 * float(measured.get("ratio") or 1.0)
    return forward if 0 < forward <= MAX_CORRECTION_BEATS else 0.0


def describe(verdict: dict, *, to_deck: int, repaired: bool | None = None) -> str:
    """One plain line for the run log."""
    status = verdict["status"]
    if status == "on_plan":
        return f"  landing: deck {to_deck} came in on its planned beat"
    if status == "slipped":
        beats = verdict["correction_beats"]
        text = f"  landing: deck {to_deck} came in {verdict['detail']}"
        if repaired is True:
            return text + f"; jumped it {abs(beats):g} beat{'s' if abs(beats) != 1 else ''} {'forward' if beats > 0 else 'back'} before the fade"
        if repaired is False:
            return text + "; the repair jump did not take (WARNING: check this blend)"
        return text + " (not repaired)"
    if status == "unclear":
        return f"  landing: deck {to_deck} not judged: {verdict['detail']}"
    if status == "not_locked":
        return f"  landing: deck {to_deck} not judged: {verdict['detail']}"
    return f"  landing: deck {to_deck} not measured ({verdict['detail']})"
