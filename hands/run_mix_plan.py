"""Execute a continuous mix plan against Mixxx's control API.

Plays Mixxx like an instrument: loads tracks, rides EQ/filter/rate, beat-syncs,
crossfades, effects and beat juggles. With no ``--plan`` argument it runs the
active named plan selected in the GUI; legacy single-plan workspaces still use
``brain/data/mix_plan.json``.

Requires Mixxx launched with the patched control API:
    mixxx --developer --control-api-port 9995

Usage:
    uv run python -m hands.run_mix_plan --dry-run
    uv run python -m hands.run_mix_plan
    uv run python -m hands.run_mix_plan --plan nastribute
    uv run python -m hands.run_mix_plan --plan brain/data/plans/nastribute
    uv run python -m hands.run_mix_plan --plan brain/data/plans/nastribute/mix_plan.json --port 9995
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

from brain import plan_paths
from shared.backbeat import MAX_NUDGE_MS, is_plain_ride
from shared.gentle_faders import GENTLE_BLEND_BEATS, is_gentle_blend
from hands.mixxx_control import DEFAULT_PORT, MixxxControl
from hands.transition import crossfader_target, deck_group, smoothstep, wait_for_beats, wait_for_next_beat

LOAD_TIMEOUT_S = 30.0
# What an FX handoff gets before its start beat. Its last checks take about 1.1 s,
# and 0.2-0.4 s more when both song files must be read from the disk again. With the
# two beats it had (1.3 s) a first try could miss its beat and a second one ran.
COMBO_READY_BEATS = 8.0
# An ordinary blend starts on the next beat edge and needs most of a beat to get ready.
HAND_OVER_BEATS = 0.9

EQ_GROUP = "[EqualizerRack1_{channel}_Effect1]"
FILTER_GROUP = "[QuickEffectRack1_{channel}]"
# Mixxx's deck EQ gains run 0-4 with unity at 1.0 (parameterN_set_default
# reads 1.0 on every band); the QuickEffect filter is neutral at 0.5.
# Verified live 2026-10-03. The runner used 0.5 as "unity" before, i.e.
# about -6 dB on every band, with its boost/dip/bass-swap values scaled to it.
EQ_UNITY = 1.0
# vocal_over_bed over a full mix (bed_loop): its own vocal steps back.
VOCAL_BED_FULL_MIX_MID = 0.35
VOCAL_BED_FULL_MIX_HIGH = 0.7
FILTER_NEUTRAL = 0.5


def check_gentle_blends(events: list[dict]) -> None:
    """Refuse a plan, before anything plays, whose blends move the faders too fast."""
    short = [
        f"event {i} ({event.get('from_track', '?')} -> {event.get('to_track', '?')}): "
        f"{event.get('transition_beats')} beats"
        for i, event in enumerate(events, 1)
        if event.get("op") == "transition" and is_gentle_blend(event)
        and float(event.get("transition_beats", GENTLE_BLEND_BEATS)) < GENTLE_BLEND_BEATS
    ]
    if short:
        raise ValueError(
            f"blends must take at least {GENTLE_BLEND_BEATS} counts (gentle faders); "
            "rebuild the plan or mark a deliberate cut:\n  " + "\n  ".join(short))


# Exits that end the outgoing song abruptly instead of blending it away.
ABRUPT_TECHNIQUES = frozenset({
    "echo_out_exit", "filter_drop_exit", "half_time_or_cut", "key_clash_cut", "beat_drop_entry",
})
ABRUPT_MOVES = frozenset({"echo_out_exit", "filter_drop_exit", "hard_cut", "brake_out", "spinback_out"})


def is_abrupt_exit(event: dict) -> bool:
    return event.get("op") == "transition" and (
        event.get("technique") in ABRUPT_TECHNIQUES
        or bool(ABRUPT_MOVES.intersection(event.get("moves") or []))
    )


def check_no_abrupt_exits(events: list[dict]) -> None:
    """Refuse, before anything plays, an abrupt cut-off nobody asked for.

    Ernest, 2026-10-17, after an agent's 4-beat echo-out "fix": "I hate the
    sharp cut off of Sade's song. DO NOT DO THAT." An echo-out, cut, brake,
    spinback or filter-drop exit plays only when the plan records his
    deliberate request: ``abrupt_exit: {"reason": ...}`` on the transition
    (Build writes it from an ``abrupt_reason="..."`` DJ note).
    """
    abrupt = [
        f"event {i} ({event.get('from_track', '?')} -> {event.get('to_track', '?')}): {event.get('technique')}"
        for i, event in enumerate(events, 1)
        if is_abrupt_exit(event) and not str((event.get("abrupt_exit") or {}).get("reason") or "").strip()
    ]
    if abrupt:
        raise ValueError(
            "abrupt cut-off exits need Ernest's recorded reason (abrupt_exit.reason); "
            "re-pair or blend these instead:\n  " + "\n  ".join(abrupt))


# Rust gesture executor (core-rust) — sub-beat timing loops for slip fills
# and platter moves. Plans may name these gestures; when the binary is
# missing every caller degrades to the plain Python path, so plans stay
# portable across machines.
_CLAWDJ_CANDIDATES = (
    Path(__file__).resolve().parent.parent / "core-rust" / "target" / "release" / "clawdj",
    Path(__file__).resolve().parent.parent / "core-rust" / "target" / "debug" / "clawdj",
)
_clawdj_missing_noted = False


def default_plan_path() -> Path:
    """Return the active GUI plan's artifact, with legacy fallback when applicable."""
    try:
        return plan_paths.resolve().mix_plan
    except plan_paths.PlanNotFound as error:
        raise SystemExit(
            "no active named mix plan — select one in the GUI, build it, or pass "
            "--plan <slug-or-mix_plan.json>"
        ) from error


def resolve_plan_argument(value: str | Path | None) -> Path:
    """Resolve ``--plan`` from slug, plan directory, or mix_plan.json path.

    Named plans are directories under ``brain/data/plans/<slug>/``. The runner
    needs the built executable artifact ``mix_plan.json`` inside that folder —
    not ``plan.json`` (metadata) or ``playlist.json`` (track list).
    """
    if value is None:
        return default_plan_path()

    raw = Path(value).expanduser()
    candidates: list[Path] = []

    # Bare slug: nastribute
    if len(raw.parts) == 1 and not raw.suffix:
        try:
            candidates.append(plan_paths.resolve(raw.name).mix_plan)
        except (plan_paths.PlanNotFound, ValueError):
            pass

    if raw.exists() and raw.is_dir():
        candidates.append(raw / "mix_plan.json")
    else:
        candidates.append(raw)
        # Directory path that does not exist yet still implies mix_plan.json.
        if raw.suffix != ".json":
            candidates.append(raw / "mix_plan.json")

    # Absolute/relative path into plans/<slug>/...
    if raw.name in {"plan.json", "playlist.json", "selection.json", "notes.json", "transitions.json", "bunches.json"}:
        candidates.insert(0, raw.parent / "mix_plan.json")

    seen: set[Path] = set()
    tried: list[Path] = []
    for candidate in candidates:
        resolved = candidate.expanduser()
        try:
            resolved = resolved.resolve()
        except OSError:
            pass
        if resolved in seen:
            continue
        seen.add(resolved)
        tried.append(resolved)
        if resolved.exists() and resolved.is_file():
            return resolved

    # Prefer the most helpful missing-path message.
    preferred = tried[0] if tried else raw
    slug_hint = raw.name if len(Path(value).parts) == 1 else preferred.parent.name
    if preferred.name == "mix_plan.json" or preferred.suffix != ".json":
        raise SystemExit(
            f"missing built mix plan at {preferred}\n"
            f"  The GUI playlist for '{slug_hint}' can exist without an executable mix.\n"
            f"  Build it first, then run:\n"
            f"    uv run python -m brain.plan_cli build --plan {slug_hint}\n"
            f"    uv run python ./hands/run_mix_plan.py --plan {slug_hint}\n"
            f"  Or open the plan in the GUI and click Build mix plan.\n"
            f"  --plan accepts: slug | plan-directory | path/to/mix_plan.json"
        )
    raise SystemExit(
        f"missing {preferred} — pass a built mix_plan.json, a plan directory, or a plan slug"
    )


def load_executable_plan(plan_path: Path) -> dict:
    """Load and validate a built mix_plan.json artifact."""
    try:
        payload = json.loads(plan_path.read_text())
    except IsADirectoryError as error:
        raise SystemExit(
            f"{plan_path} is a directory. Pass the plan slug, the plan directory, "
            "or .../mix_plan.json — not a folder via a path that failed resolution."
        ) from error
    except json.JSONDecodeError as error:
        raise SystemExit(f"{plan_path} is not valid JSON: {error}") from error

    if isinstance(payload, list):
        raise SystemExit(
            f"{plan_path} looks like playlist.json (a JSON list), not a built mix plan.\n"
            "Use mix_plan.json after Build, e.g.:\n"
            "  uv run python ./hands/run_mix_plan.py --plan <slug>"
        )
    if not isinstance(payload, dict):
        raise SystemExit(f"{plan_path} must be a JSON object with an 'events' list")
    if "events" not in payload:
        name = plan_path.name
        if name == "plan.json":
            raise SystemExit(
                f"{plan_path} is plan metadata, not the executable mix.\n"
                "Build the plan, then run mix_plan.json:\n"
                f"  uv run python -m brain.plan_cli build --plan {plan_path.parent.name}\n"
                f"  uv run python ./hands/run_mix_plan.py --plan {plan_path.parent.name}"
            )
        raise SystemExit(
            f"{plan_path} has no 'events' key — that file is not a built mix_plan.json artifact"
        )
    if not isinstance(payload.get("events"), list):
        raise SystemExit(f"{plan_path}: 'events' must be a list")
    return payload


def clawdj_binary() -> Path | None:
    for candidate in _CLAWDJ_CANDIDATES:
        if candidate.exists():
            return candidate
    return None


def rust_gesture(*args: str, port: int) -> bool:
    """Run one `clawdj gesture …`; True on success, False to fall back."""
    global _clawdj_missing_noted
    import subprocess

    binary = clawdj_binary()
    if binary is None:
        if not _clawdj_missing_noted:
            print("  (clawdj binary not built — Rust gestures degrade to plain blends;"
                  " build: cd core-rust && cargo build --release -p clawdj-cli)")
            _clawdj_missing_noted = True
        return False
    # clap parses parent-level flags (--port) only before the subcommand.
    result = subprocess.run(
        [str(binary), "gesture", "--port", str(port), *args],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(f"  (gesture {args[0]} failed: {(result.stderr or result.stdout).strip()[:200]})")
        return False
    return True


def _wait_for(mixxx: MixxxControl, group: str, key: str, predicate, timeout_s: float) -> float:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        value = mixxx.get(group, key)
        if predicate(value):
            return value
        time.sleep(0.1)
    raise TimeoutError(f"{group},{key} not ready within {timeout_s:.1f}s")


def eq_group(deck: int) -> str:
    return EQ_GROUP.format(channel=f"[Channel{deck}]")


def filter_group(deck: int) -> str:
    return FILTER_GROUP.format(channel=f"[Channel{deck}]")


def perform_same_song_handoff(mixxx: MixxxControl, from_deck: int, to_deck: int, blend_beats: float) -> None:
    """Hand a song from from_deck to a second copy on to_deck (already cued).

    The copy takes the playing deck's tempo and phase (beatsync) and its pitch
    hold, starts with its bass cut, and the crossfader moves over the blend with
    the bass swapped halfway; then the original stops. Zero beats is a cut.
    story__skip_a_section_by_handing_off_to_the_same_song_on_another_deck.md
    """
    out_g, in_g = deck_group(from_deck), deck_group(to_deck)
    bpm = mixxx.get(out_g, "bpm") or 120.0
    mixxx.set(in_g, "pitch_adjust", mixxx.get(out_g, "pitch_adjust"))
    mixxx.set(in_g, "volume", 1.0)
    mixxx.set(eq_group(to_deck), "parameter1", 0.0)
    mixxx.set(in_g, "play", 1)
    mixxx.set(in_g, "beatsync", 1)
    start_cf, end_cf = crossfader_target(from_deck), crossfader_target(to_deck)
    seconds = max(0.0, float(blend_beats)) * 60.0 / bpm
    swapped = False
    t0 = time.monotonic()
    while seconds > 0 and (progress := (time.monotonic() - t0) / seconds) < 1.0:
        mixxx.set("[Master]", "crossfader", start_cf + (end_cf - start_cf) * smoothstep(progress))
        if not swapped and progress >= 0.5:
            mixxx.set(eq_group(to_deck), "parameter1", EQ_UNITY)
            mixxx.set(eq_group(from_deck), "parameter1", 0.0)
            swapped = True
        time.sleep(0.02)
    mixxx.set("[Master]", "crossfader", end_cf)
    mixxx.set(eq_group(to_deck), "parameter1", EQ_UNITY)
    mixxx.set(out_g, "play", 0)
    mixxx.set(eq_group(from_deck), "parameter1", EQ_UNITY)
    print(f"  same-song handoff: deck {from_deck} -> deck {to_deck} ({blend_beats:g}-beat blend)")


def neutralize_deck_effects(mixxx: MixxxControl, decks) -> None:
    """Open each deck's QuickEffect filter and set its EQ back to unity."""
    for deck in decks:
        for group, key, value in (
            (filter_group(deck), "super1", FILTER_NEUTRAL),
            (eq_group(deck), "parameter1", EQ_UNITY),
            (eq_group(deck), "parameter2", EQ_UNITY),
            (eq_group(deck), "parameter3", EQ_UNITY),
        ):
            try:
                mixxx.set(group, key, value)
            except Exception:
                pass


def reset_instrument(mixxx: MixxxControl) -> None:
    mixxx.set("[Master]", "crossfader", -1.0)
    mixxx.set("[Master]", "gain", 1.0)
    mixxx.set("[Master]", "volume", 1.0)
    for deck in (1, 2):
        group = deck_group(deck)
        mixxx.set(group, "volume", 1.0)
        mixxx.set(group, "pregain", 1.0)
        mixxx.set(group, "rate", 0.0)
        mixxx.set(group, "pitch_adjust", 0.0)
        mixxx.set(group, "keylock", 1)
        mixxx.set(group, "quantize", 1)
        mixxx.set(group, "mute", 0)
        try:
            eg = eq_group(deck)
            mixxx.set(eg, "parameter1", EQ_UNITY)
            mixxx.set(eg, "parameter2", EQ_UNITY)
            mixxx.set(eg, "parameter3", EQ_UNITY)
        except Exception:
            pass
        try:
            mixxx.set(filter_group(deck), "super1", 0.5)
        except Exception:
            pass


def settle_rate(
    mixxx: MixxxControl,
    deck: int,
    steps: int = 8,
    *,
    settle_bpm: float | None = None,
    native_bpm: float | None = None,
) -> None:
    """Glide the deck back down after a beatsync landing.

    Without this, sync chains the first track's tempo through the whole set
    (observed live: every transition anchored at 101 BPM). Riding the pitch
    back to 0 lets each track keep its own energy, and makes the planner's
    tempo-direction choices audible. Keylock is on, so pitch is unaffected.

    `settle_bpm` stops the glide part-way instead of at the track's own
    tempo. A track can be worth entering matched to a much faster outgoing
    deck and then riding somewhere between the two -- fully sped up loses
    the song's feel, but dropping all the way home throws away the lift the
    blend just built (Ernest, 2026-08-04, Camp Lo's Luchini instrumental
    entering at Keni Burke's 94 against its own 83). Entering matched is
    what keeps the overlap drift-free; where it settles afterwards is a
    separate, purely musical choice.

    The rate slider is linear in tempo, so the rate that yields `settle_bpm`
    is interpolated from the deck's live (rate, bpm) pair against its native
    tempo. Interpolating beats reading the slider's configured range, which
    is orientation- and skin-dependent.
    """
    group = deck_group(deck)
    try:
        current = mixxx.get(group, "rate")
    except Exception:
        return
    target = 0.0
    label = "native tempo"
    if settle_bpm and native_bpm and abs(current) > 1e-6:
        live = mixxx.get(group, "bpm") or 0.0
        if live > 0 and abs(live - native_bpm) > 1e-6:
            fraction = (float(settle_bpm) - native_bpm) / (live - native_bpm)
            # Never glide the wrong way or past where the blend already was.
            target = current * max(0.0, min(1.0, fraction))
            label = f"{float(settle_bpm):.2f} BPM"
    if abs(current) < 0.01:
        mixxx.set(group, "rate", target)
        return
    bpm = mixxx.get(group, "bpm") or 100.0
    period = 60.0 / max(60.0, min(200.0, bpm))
    for i in range(1, steps + 1):
        mixxx.set(group, "rate", current + (target - current) * (i / steps))
        time.sleep(period)
    print(f"  rate settled to {label} on deck {deck}")


def center_hold_fraction(event: dict) -> float:
    """Share of a blend spent with the crossfader parked at center.

    Ernest, 2026-10-21, on SWV remix -> "I'm So Into You": "allow for blend to
    last longer and since the snares line up ... both songs for a short while
    can be at similar 'relatively high' levels". In Mixxx's additive
    crossfader mode both decks play at full gain at center, so a blend with
    ``center_hold_beats`` ramps the incoming deck up, holds both at center,
    then ramps the outgoing deck down. The two ramps together still take at
    least GENTLE_BLEND_BEATS (gentle faders), so the hold is clamped.
    """
    beats = float(event.get("transition_beats", 16))
    hold = float(event.get("center_hold_beats") or 0.0)
    if beats <= 0 or hold <= 0:
        return 0.0
    return max(0.0, min(hold, beats - GENTLE_BLEND_BEATS)) / beats


def held_fader_position(progress: float, start_cf: float, end_cf: float, hold_fraction: float) -> float:
    """Crossfader position at `progress` (0-1) of a blend: a steady ramp from
    start to end, or with a center hold, start -> 0 (center), hold, 0 -> end."""
    progress = min(1.0, max(0.0, progress))
    if hold_fraction <= 0:
        return start_cf + (end_cf - start_cf) * progress
    ramp = (1.0 - hold_fraction) / 2.0
    if progress < ramp:
        return start_cf * (1.0 - progress / ramp)
    if progress <= ramp + hold_fraction:
        return 0.0
    return end_cf * min(1.0, (progress - ramp - hold_fraction) / ramp)


# Mixxx applies control writes on its engine thread a buffer or two later.
SEEK_SETTLE_S = 0.08
NUDGE_TOLERANCE_MS = 12.0
# How far a parked cue may sit from its request, in seconds of audio. A cue
# names a beat; anything looser can accept a deck parked on the beat next door.
CUE_PARK_TOLERANCE_S = 0.012


def phase_lead_ms(mixxx: MixxxControl, out_deck: int, in_deck: int) -> float | None:
    """How far the incoming deck's grid phase leads the outgoing deck's, in ms.

    Read from Mixxx's beat_distance (how far each deck is toward its next
    grid beat). 0 = ticks together, as beatsync leaves them; positive = the
    incoming ticks arrive earlier. None when the outgoing deck has no BPM.
    Where one grid counts twice per beat, both are counted in its beats.
    """
    out_group, in_group = deck_group(out_deck), deck_group(in_deck)
    bpm = mixxx.get(out_group, "bpm")
    if bpm <= 0:
        return None
    out_step, in_step = _grid_steps(bpm, mixxx.get(in_group, "bpm"))
    lead = mixxx.get(in_group, "beat_distance") * in_step - mixxx.get(out_group, "beat_distance") * out_step
    return ((lead + 0.5) % 1.0 - 0.5) * 60000.0 / (bpm * out_step)


def _grid_steps(out_bpm: float, in_bpm: float) -> tuple[int, int]:
    """Beats of the finer grid in one beat of the outgoing and of the incoming grid."""
    from hands.landing import tempo_ratio

    ratio = tempo_ratio(in_bpm, out_bpm)
    return (2, 1) if ratio == 2.0 else (1, 2) if ratio == 0.5 else (1, 1)


def nudge_incoming(mixxx: MixxxControl, deck: int, nudge_ms: float, *, from_deck: int | None = None) -> float | None:
    """Move the incoming deck by a few milliseconds after sync.

    Mixxx syncs grid ticks; when a record's hits sit off its grid (Prince's
    intro hits land ~112 ms after his ticks, 2026-10-15) the ear needs a
    millisecond nudge, not a whole beat. Positive = the incoming deck jumps
    ahead, so its hits arrive earlier. brain.backbeat_check measures it.

    The move is Mixxx's own beat jump, by part of a beat: it counts from where
    the deck is at that instant and leaves quantize out of it. Until 2026-12-25
    it was a seek from the slider position, which Mixxx refreshes only 15 times
    a second. On the decks five of six such nudges landed about 60 ms short, and
    so did the correction. With `from_deck`, the deck phase is measured after
    the jump, corrected once if it missed, and the measured lead is printed and
    returned.
    """
    if abs(nudge_ms) > MAX_NUDGE_MS:
        raise ValueError(f"unsafe nudge {nudge_ms:+g} ms; plan limit is ±{MAX_NUDGE_MS:g} ms")
    group = deck_group(deck)
    bpm = mixxx.get(group, "bpm")
    if bpm <= 0:
        print(f"  (no tempo on deck {deck}; {nudge_ms:+g} ms nudge skipped)")
        return None

    def jump(ms: float) -> None:
        mixxx.set(group, "beatjump", ms * bpm / 60000.0)
        time.sleep(SEEK_SETTLE_S)

    before = phase_lead_ms(mixxx, from_deck, deck) if from_deck else None
    jump(nudge_ms)
    after = phase_lead_ms(mixxx, from_deck, deck) if from_deck else None
    if before is not None and after is not None:
        # beatsync leaves the ticks together, so the target lead is the nudge;
        # the lead wraps at half a beat, so compare modulo one beat
        out_bpm = mixxx.get(deck_group(from_deck), "bpm")
        beat_ms = 60000.0 / (out_bpm * _grid_steps(out_bpm, bpm)[0])
        miss = (nudge_ms - after + beat_ms / 2) % beat_ms - beat_ms / 2
        if NUDGE_TOLERANCE_MS < abs(miss) <= MAX_NUDGE_MS:
            jump(miss)
            after = phase_lead_ms(mixxx, from_deck, deck)
    if after is None:
        print(f"  nudged deck {deck} {nudge_ms:+g} ms (plan incoming_nudge_ms)")
    else:
        print(
            f"  nudged deck {deck} {nudge_ms:+g} ms (plan incoming_nudge_ms); "
            f"measured lead {before:+.0f} ms after sync -> {after:+.0f} ms"
        )
    return after


def set_bpm_target(mixxx: MixxxControl, deck: int, target_bpm: float) -> None:
    """Set a deliberate bridge tempo and verify the perceived BPM.

    ``rate`` is orientation-dependent in Mixxx skins/configurations, so try
    both slider directions and retain the one whose BPM readback is closest.
    The widened range is local to this deck and keylock remains enabled.
    """
    if target_bpm <= 0:
        raise ValueError(f"invalid BPM target {target_bpm}")
    group = deck_group(deck)
    cue_position = mixxx.get(group, "playposition")
    mixxx.set(group, "rate", 0.0)
    native_bpm = _wait_for(mixxx, group, "bpm", lambda value: value > 0, 2.0)
    delta = target_bpm / native_bpm - 1.0
    if abs(delta) < 0.002:
        return
    rate_range = max(0.08, min(1.0, abs(delta) * 1.25))
    mixxx.set(group, "rateRange", rate_range)
    magnitude = min(1.0, abs(delta) / rate_range)
    candidates: list[tuple[float, float]] = []
    for slider in (magnitude, -magnitude):
        mixxx.set(group, "rate", slider)
        time.sleep(0.1)
        candidates.append((abs(mixxx.get(group, "bpm") - target_bpm), slider))
    _, best_slider = min(candidates)
    mixxx.set(group, "rate", best_slider)
    actual_bpm = _wait_for(
        mixxx,
        group,
        "bpm",
        lambda value: abs(value - target_bpm) <= max(0.5, target_bpm * 0.01),
        2.0,
    )
    # Changing the rate range can make a newly loaded, stopped deck report a
    # transient position near zero. Reassert and verify the planned cue after
    # the tempo control has settled so tempo shaping cannot undo cue shaping.
    mixxx.set(group, "playposition", cue_position)
    _wait_for(
        mixxx,
        group,
        "playposition",
        lambda value: abs(value - cue_position) <= 0.002,
        2.0,
    )
    print(
        f"  deck {deck} bridge tempo: {native_bpm:.2f} -> "
        f"{actual_bpm:.2f} BPM (target {target_bpm:.2f})"
    )


def ramp_bpm_target(
    mixxx: MixxxControl,
    deck: int,
    *,
    native_bpm: float,
    target_bpm: float,
    beats: int,
) -> None:
    """Glide a playing deck to ``target_bpm`` over whole musical beats.

    Unlike ``set_bpm_target``, this never reasserts playposition and never
    auditions the full target in both slider directions. It makes one tiny
    orientation probe, then advances the rate once per beat so a substantial
    tempo bridge sounds intentional instead of jumping at the transition.
    """
    if native_bpm <= 0 or target_bpm <= 0 or beats <= 0:
        raise ValueError("tempo ramp requires positive BPMs and beat count")
    group = deck_group(deck)
    start_bpm = mixxx.get(group, "bpm") or native_bpm
    start_rate = mixxx.get(group, "rate")
    if abs(start_bpm - target_bpm) <= 0.2:
        return

    delta = target_bpm / native_bpm - 1.0
    rate_range = max(0.08, min(1.0, abs(delta) * 1.25))
    mixxx.set(group, "rateRange", rate_range)

    # Mixxx rate-slider orientation can differ by configuration. A 2% knob
    # probe is only about 0.2 BPM at this range and establishes direction
    # without the audible full-speed trials used by set_bpm_target().
    probe_rate = max(-1.0, min(1.0, start_rate + 0.02))
    mixxx.set(group, "rate", probe_rate)
    time.sleep(0.08)
    probe_bpm = mixxx.get(group, "bpm")
    orientation = 1.0 if probe_bpm >= start_bpm else -1.0
    mixxx.set(group, "rate", start_rate)

    target_rate = orientation * delta / rate_range
    target_rate = max(-1.0, min(1.0, target_rate))
    for step in range(1, beats + 1):
        progress = smoothstep(step / beats)
        rate = start_rate + (target_rate - start_rate) * progress
        mixxx.set(group, "rate", rate)
        expected_bpm = start_bpm + (target_bpm - start_bpm) * progress
        time.sleep(60.0 / max(60.0, min(200.0, expected_bpm)))

    actual_bpm = mixxx.get(group, "bpm")
    print(
        f"  deck {deck} tempo ramp: {start_bpm:.2f} -> {actual_bpm:.2f} BPM "
        f"over {beats} beats (target {target_bpm:.2f})"
    )


class CueVerificationError(TimeoutError):
    """An explicitly strict cue could not be verified; do not start it."""

    def __init__(self, message='', *, phase_ms=None):
        super().__init__(message)
        self.phase_ms = phase_ms


# Half of a fast quantize write does not predict a slower Play. One silent
# relaunch may add this much lead. A wider miss still stops the mix.
_MEASURED_LEAD_MIN_S = -0.02
_MEASURED_LEAD_MAX_S = 0.08
_MEASURED_RELAUNCH_MS = 80.0


def _stored_measured_lead(mixxx) -> float:
    """Extra Play lead learned earlier in this run. Zero when unset or junk."""
    raw = getattr(mixxx, 'measured_start_lead_s', 0.0)
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(value):
        return 0.0
    return max(_MEASURED_LEAD_MIN_S, min(_MEASURED_LEAD_MAX_S, value))


def cue_options(event: dict) -> dict:
    """Opt-in only: legacy event calls retain their original arguments."""
    value = event.get("cue_tolerance_ms")
    if value is None:
        return {}
    if isinstance(value, bool):
        raise ValueError("cue_tolerance_ms must be a number, not a boolean")
    value = float(value)
    if not math.isfinite(value) or not 0 < value <= 250:
        raise ValueError("cue_tolerance_ms must be finite and within (0, 250]")
    return {"cue_tolerance_ms": value}


def planned_nudge_ms(event: dict) -> float:
    """The part of a beat a blend moves its incoming song by. Checked before anything plays: refused halfway, it ends a mix."""
    value = event.get("incoming_nudge_ms")
    if value is None:
        return 0.0
    if (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or abs(value) > MAX_NUDGE_MS):
        raise ValueError(f"incoming_nudge_ms of {event.get('from_track')} -> {event.get('to_track')} must be a number "
                         f"within ±{MAX_NUDGE_MS:g}, not {value!r}")
    return float(value)


def backbeat_options(event: dict) -> dict | None:
    """Only explicitly measured seams opt in; heard legacy recipes are unchanged."""
    if 'backbeat_start' not in event:
        return None
    from shared.backbeat import validate_backbeat_start

    if event.get('op') != 'transition' or not is_gentle_blend(event):
        raise ValueError('measured backbeat starts require a gentle transition')
    if ('sync' not in (event.get('moves') or [])
            or 'snare_align' in event['moves'] or event.get('incoming_nudge_ms')
            or event.get('incoming_bpm_target') or event.get('keep_outgoing_live')):
        raise ValueError('measured backbeat start cannot also seek, nudge, or hold another tempo')
    return validate_backbeat_start(event['backbeat_start'])


def source_clock_anchor(event: dict) -> float | None:
    """Opt-in absolute source anchor: preloads must not add unpaid ride counts."""
    if not event.get('source_clock_anchor'):
        if event.get('source_clock_ready_beats') is not None:
            raise ValueError('source_clock_ready_beats needs source_clock_anchor')
        return None
    if event['source_clock_anchor'] is not True:
        raise ValueError('source_clock_anchor must be boolean true')
    if (event.get('op') != 'play_body' or event.get('handoff')
            or event.get('skip_beats') or event.get('tempo_ramp_beats')):
        raise ValueError('source-clock body requires an ordinary, non-skipping ride')
    anchor = event.get('phase_anchor') or {}
    try:
        bpm = float(anchor['grid_bpm'])
        first = float(anchor['first_beat_seconds'])
        beat = float(anchor['planned_anchor_beat_index'])
        target = first + beat * 60 / bpm
    except (KeyError, TypeError, ValueError, ZeroDivisionError) as error:
        raise ValueError('source-clock body requires a valid planned phase anchor') from error
    if not all(math.isfinite(v) for v in (bpm, first, beat, target)) or min(bpm, target) <= 0 or beat < 0:
        raise ValueError('source-clock anchor must be finite and within the source')
    source_clock_ready_beats(event)
    return target


def source_clock_ready_beats(event: dict) -> float | None:
    """Optional: how many beats before its anchor a source-clock ride hands over.

    The default .35 suits a start that is timed off the source clock itself. An
    ordinary blend starts on the next beat edge and needs most of a beat to get
    ready, as it has after a counted ride: such a ride says about .9. A ride
    that sets this also lets the landing check hold the blend to its anchor.
    """
    value = event.get('source_clock_ready_beats')
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not .35 <= value <= 4:
        raise ValueError('source_clock_ready_beats must be a number from .35 to 4')
    if not event.get('source_clock_anchor'):
        raise ValueError('source_clock_ready_beats needs source_clock_anchor')
    return float(value)


def read_source_clock(mixxx: MixxxControl, group: str, duration: float, grid: dict) -> tuple[float, float]:
    """Unwrap audio-callback beat phase using the coarse position's beat number.

    Mixxx's playposition slider updates at 15 Hz, too slowly for a 30 ms guard.
    beat_distance updates each audio callback. Its fractional phase, combined
    with the exact grid origin, resolves the current source time. The coarse
    slider locates only the containing beat, never the millisecond deadline.
    """
    bpm = float(grid['grid_bpm'])
    first = float(grid['first_beat_seconds'])
    coarse = mixxx.get(group, 'playposition') * duration
    before = time.monotonic()
    fraction = mixxx.get(group, 'beat_distance')
    after = time.monotonic()
    if (not all(math.isfinite(v) for v in (bpm, first, coarse, fraction))
            or bpm <= 0 or not 0 <= coarse <= duration or not 0 <= fraction <= 1):
        raise CueVerificationError(f'{group}: invalid audio-callback source clock')
    period = 60 / bpm
    index = round((coarse-first)/period - fraction)
    seconds = first + (index+fraction)*period
    # A 15 Hz slider may lag, but must still identify the same nearby grid beat.
    # Refuse a stale/mismatched origin instead of selecting a different count.
    if not 0 <= seconds <= duration or not -.015 <= seconds-coarse <= .12:
        raise CueVerificationError(f'{group}: fast phase and coarse source position disagree')
    if after-before > .04:
        raise CueVerificationError(f'{group}: source-clock read too slow for a 30 ms start check')
    return seconds, (before+after)/2


def wait_for_source_anchor(mixxx: MixxxControl, event: dict, *, ready_beats: float = .35) -> None:
    """Wait on original source time, irrespective of earlier load/counter delays."""
    try:
        _wait_for_source_anchor(mixxx, event, ready_beats=ready_beats)
    except CueVerificationError:
        raise
    except Exception as error:
        raise CueVerificationError(f'source-clock read failed: {error}') from error


def _wait_for_source_anchor(mixxx: MixxxControl, event: dict, *, ready_beats: float = .35) -> None:
    target = source_clock_anchor(event)
    if target is None:
        raise ValueError('missing source-clock anchor')
    group = deck_group(event['deck'])
    grid = event['phase_anchor']
    duration = mixxx.get(group, 'duration')
    if not math.isfinite(duration) or duration <= target:
        raise CueVerificationError('source-clock anchor lies outside the loaded recording')
    if abs(mixxx.get(group, 'file_bpm') - float(grid['grid_bpm'])) > .01:
        raise CueVerificationError('source-clock grid changed since the blend was measured')
    # Return shortly before the desired beat, for the existing next-edge gate.
    if not math.isfinite(ready_beats) or not .35 <= ready_beats <= COMBO_READY_BEATS:
        raise ValueError(f'source-clock preparation lead must be .35..{COMBO_READY_BEATS:g} beats')
    ready = target - ready_beats * 60 / float(grid['grid_bpm'])
    start = mixxx.get(group, 'playposition') * duration
    if not math.isfinite(start) or not 0 <= start < target:
        raise CueVerificationError('source-clock fade anchor already missed; no rewind attempted')
    bpm = mixxx.get(group, 'bpm')
    if not math.isfinite(bpm) or bpm <= 0:
        raise CueVerificationError('source clock has no valid live tempo')
    rate = bpm / float(grid['grid_bpm'])
    deadline = time.monotonic() + max(0., ready-start) / rate + 2.
    while True:
        current = mixxx.get(group, 'playposition') * duration
        if mixxx.get(group, 'play') < .5 or not math.isfinite(current):
            raise CueVerificationError('outgoing source stopped during the measured ride')
        if current >= ready:
            if current >= target:
                raise CueVerificationError('source clock passed its fade anchor; no guessed count repair')
            break
        if time.monotonic() > deadline:
            raise CueVerificationError('source clock stalled before its fade anchor')
        # Far from the beat a look every half second is enough; close to it, one every 25 ms.
        time.sleep(min(.5, max(.025, (ready - current) / rate / 2)))
    print(f'  source-clock ride: fade anchor {target:.4f}s; ready at {current:.4f}s')


def ride_by_the_songs_clock(mixxx: MixxxControl, event: dict, *, next_transition_beats: int) -> dict | None:
    """The same ride by the song's own clock, when the plan wants its very beat (``land_on_planned_beat``).

    A counted ride starts counting once the last blend has settled (8 beats) and
    the next song is loaded (1 to 5 more); the plan counts from the end of that
    blend. The bar guard corrects the count, not the bar. So on the decks a blend
    came in two bars late, or a bar early where the end-of-song guard then cut
    the ride (2026-12-25). An audition, which loads nothing on the way, mostly
    played it as planned.

    None means: count this ride as before. That is so without the mark, for
    every ride that is more than a count, when the beat is too close or already
    gone, and when the song could not carry the blend from there.
    """
    if event.get("land_on_planned_beat") is not True or not is_plain_ride(event):
        return None
    ride = {**event, "source_clock_anchor": True, "source_clock_ready_beats": HAND_OVER_BEATS}
    anchor = event["phase_anchor"]
    try:
        target = source_clock_anchor(ride)
        beat = 60.0 / float(anchor["grid_bpm"])
        if int(anchor.get("target_beat_mod4", anchor["planned_anchor_beat_index"])) % 4 != int(anchor["planned_anchor_beat_index"]) % 4:
            return None  # edited since: the place in the bar outranks the beat number
        group = deck_group(int(event["deck"]))
        duration = mixxx.get(group, "duration")
        position = mixxx.get(group, "playposition") * duration
    except (TypeError, ValueError):
        return None
    if not math.isfinite(position) or duration <= 0:
        return None
    if position > target - (HAND_OVER_BEATS + 2) * beat or target + next_transition_beats * beat > duration:
        return None
    return ride


def ride_to_source_anchor(
    mixxx: MixxxControl, event: dict, *, port: int, ready_beats: float = .35, carry_on: bool = False,
) -> bool:
    """Ride a song to its planned source beat; a long set never ends over the read.

    ``carry_on`` is the full-mix rule: when the source clock cannot be kept, the
    beats still left to the anchor are counted the ordinary way, under the bar
    guard, so the next blend still starts on its bar. Without it the error is
    raised, as an audition or a test must see it.

    Returns whether the ride ended just before its planned anchor, give or take
    whole bars: False only when the anchor had already gone by.
    """
    try:
        wait_for_source_anchor(mixxx, event, ready_beats=ready_beats)
        return True
    except CueVerificationError as error:
        if not carry_on:
            raise
        print(f"  WARNING: source-clock ride not kept ({error}); counting the beats that are left")
    group = deck_group(int(event["deck"]))
    anchor = event.get("phase_anchor") or {}
    try:
        position = mixxx.get(group, "playposition") * mixxx.get(group, "duration")
        left = int((source_clock_anchor(event) - position) * float(anchor["grid_bpm"]) / 60.0)
    except Exception:
        left = 0
    if left > 0:
        ensure_deck_playing(mixxx, int(event["deck"]))      # a stopped deck is one reason why the clock was not kept
        wait_for_beats(port, group, left, timeout_s=max(90.0, left * 1.5), phase_anchor=anchor)
    return left > 0


def start_on_measured_backbeat(mixxx: MixxxControl, event: dict, *, outgoing_bpm: float) -> None:
    """Tempo-sync while stopped; start the untouched cue on a measured snare phase.

    beatsync after play can change the source beat, including a preserved 0:00
    intro. This path waits on the OUTGOING source clock instead. It verifies
    both real musical tempo and post-start phase before opening the fader.
    No corrective jump, guessed count one, or successful-sounding fallback.
    """
    try:
        _start_on_measured_backbeat(mixxx, event, outgoing_bpm=outgoing_bpm)
    except CueVerificationError:
        raise
    except Exception as error:
        raise CueVerificationError(f'measured-start preflight failed: {error}') from error


def _start_on_measured_backbeat(mixxx: MixxxControl, event: dict, *, outgoing_bpm: float) -> None:
    from shared.backbeat import next_start_source, phase_error_ms, target_grid_bpm

    spec = backbeat_options(event)
    if spec is None:
        raise ValueError('missing measured backbeat start')
    out_g, in_g = deck_group(event['from_deck']), deck_group(event['to_deck'])
    if mixxx.get(out_g, 'play') < .5 or mixxx.get(in_g, 'play') >= .5:
        raise CueVerificationError('measured start requires outgoing playing, incoming stopped')
    if mixxx.get(in_g, 'sync_enabled') >= .5 or mixxx.get('[AutoDJ]', 'enabled') >= .5:
        raise CueVerificationError('disable persistent Sync/AutoDJ before a measured start')
    crossfader = mixxx.get('[Master]', 'crossfader')
    if not math.isfinite(crossfader) or abs(crossfader - crossfader_target(event['from_deck'])) > .02:
        raise CueVerificationError('incoming deck must remain inaudible during measured start')
    for group, model in [(out_g, spec['outgoing']), (in_g, spec['incoming'])]:
        actual = mixxx.get(group, 'file_bpm')
        if not math.isfinite(actual) or abs(actual - model['grid_bpm']) > .01:
            raise CueVerificationError(f'{group}: measured grid no longer matches the loaded track')
    out_duration, in_duration = mixxx.get(out_g, 'duration'), mixxx.get(in_g, 'duration')
    if not all(math.isfinite(d) and d > 0 for d in (out_duration, in_duration)):
        raise CueVerificationError('measured start requires valid source durations')
    if spec['cue_seconds'] > .95 * in_duration:
        raise CueVerificationError('measured cue is outside the seekable source')
    quantize = mixxx.get(in_g, 'quantize')
    if not math.isfinite(quantize) or not 0 <= quantize <= 1:
        raise CueVerificationError('incoming quantize state is unavailable')
    def sample(group, duration):
        model = spec['outgoing'] if group == out_g else spec['incoming']
        return read_source_clock(mixxx, group, duration, model)
    def check_phase():
        target = target_grid_bpm(spec, outgoing_bpm)
        if (mixxx.get(out_g, 'play') < .5 or mixxx.get(in_g, 'play') < .5
                or abs(mixxx.get(in_g, 'bpm') - target) > .1):
            raise CueVerificationError('tempo or transport changed during measured start')
        out_seconds, out_time = sample(out_g, out_duration)
        in_seconds, in_time = sample(in_g, in_duration)
        # The two requests are sequential. Compare both decks at one instant,
        # accounting for their different native source rates on doubled grids.
        common = max(out_time, in_time)
        out_seconds += (common-out_time) * outgoing_bpm/spec['outgoing']['grid_bpm']
        in_seconds += (common-in_time) * target/spec['incoming']['grid_bpm']
        error = phase_error_ms(spec, out_seconds, in_seconds, outgoing_bpm)
        if abs(error) > spec['tolerance_ms']:
            raise CueVerificationError(
                f'measured backbeat miss {error:+.1f} ms; incoming stopped before fade '
                f'(Play request {play_rtt*1000:.1f} ms; '
                f'sent {(play_sent_at-launch_at)*1000:+.1f} ms from launch deadline)',
                phase_ms=error)
        return error
    try:
        command_before = time.monotonic()
        mixxx.set(in_g, 'quantize', 0)
        command_rtt = time.monotonic() - command_before
        if not 0 <= command_rtt <= .04:
            raise CueVerificationError('control write too slow for a 30 ms start check')
        # Tempo-only sync has no source seek. Verify the double-time multiplier
        # rather than assuming that matching displayed BPM means matching beats.
        target = target_grid_bpm(spec, outgoing_bpm)
        mixxx.set(in_g, 'beatsync_tempo', 1)
        _wait_for(mixxx, in_g, 'bpm', lambda b: math.isfinite(b) and abs(b-target) <= .1, 2.)
        _strict_cue_position(mixxx, in_g, spec['cue_seconds']/in_duration,
                             in_duration, 20., 0., 2.)
        source_rate = outgoing_bpm / spec['outgoing']['grid_bpm']
        fade_source = float(event.get('transition_beats', 32)) * 60 / spec['outgoing']['real_bpm']
        # A poll that first reports source >= launch is already late. Convert
        # the timestamped phase to a host deadline, accounting for time spent
        # receiving the sample. Refresh well before it, then send Play without
        # another blocking TCP read in the critical final interval.
        # Half the quantize write estimates delivery. A learned Play lead from
        # an earlier silent miss in this run is added on top of that.
        base_lead = command_rtt / 2
        extra_lead = _stored_measured_lead(mixxx)
        command_lead = base_lead + extra_lead

        def prepare_launch(*, relaunch=False):
            current, sampled_at = sample(out_g, out_duration)
            current += max(0., time.monotonic()-sampled_at) * source_rate
            launch = next_start_source(spec, current, spec['cue_seconds'])
            # The 40 ms floor in next_start_source is enough for a fast write.
            # A slower Play needs the next legal snare, or the deadline is
            # already gone when Play is sent.
            room = (command_lead + 0.02) * source_rate
            if launch - current < room:
                later = next_start_source(spec, launch, spec['cue_seconds'])
                if later > launch:
                    launch = later
            if launch + fade_source > out_duration - .25:
                raise CueVerificationError('not enough outgoing audio for the complete measured blend')
            window = spec['outgoing']
            # A 30s measurement often ends within one snare of a 32-beat fade.
            # The silent retry lands on the next snare, one real cycle later.
            # That tail may leave the window. Anything further still stops.
            window_slack = .05
            if relaunch:
                window_slack += 2 * 60 / spec['outgoing']['real_bpm']
            if (current < float(window.get('window_start_seconds', 0)) - .05
                    or launch + fade_source > float(window.get('window_end_seconds', out_duration)) + window_slack):
                raise CueVerificationError('blend left the measured source window; remeasure before playback')
            timeout = time.monotonic() + (launch-current) / source_rate + 2.
            return launch, timeout

        def send_play(launch, timeout):
            while True:
                seconds, sampled_at = sample(out_g, out_duration)
                launch_at = sampled_at + (launch-seconds) / source_rate
                remaining = launch_at - time.monotonic() - command_lead
                if remaining <= .08:
                    break
                if mixxx.get(out_g, 'play') < .5 or time.monotonic() > timeout:
                    raise CueVerificationError('outgoing source clock stopped before measured start')
                time.sleep(min(.025, remaining-.06))
            remaining = launch_at - time.monotonic() - command_lead
            if remaining < -.01:
                raise CueVerificationError('missed measured launch deadline before play')
            if remaining > 0:
                time.sleep(remaining)
            if time.monotonic() - (launch_at-command_lead) > .01:
                raise CueVerificationError('launch scheduling stalled before play')
            sent_at = time.monotonic()
            mixxx.set(in_g, 'play', 1)
            return sent_at, time.monotonic() - sent_at, launch_at

        relaunched = False
        while True:
            launch, timeout = prepare_launch(relaunch=relaunched)
            play_sent_at, play_rtt, launch_at = send_play(launch, timeout)
            # beat_distance is undefined before the first grid tick. Preserve the
            # source head; let that brief pre-grid lead-in run, never seek past it.
            initial_phase_wait = max(SEEK_SETTLE_S,
                (max(0., spec['incoming']['first_beat_seconds']-spec['cue_seconds'])+.04)
                / (target/spec['incoming']['grid_bpm']))
            time.sleep(initial_phase_wait)
            if mixxx.get(in_g, 'play') < .5:
                raise CueVerificationError('incoming transport did not start')
            try:
                error = check_phase()
            except CueVerificationError as miss:
                phase = miss.phase_ms
                # Only the first check, before quantize comes back. A later
                # engine jump, a miss over 80 ms, or a second miss still stops.
                if (relaunched or phase is None or not math.isfinite(phase)
                        or abs(phase) > _MEASURED_RELAUNCH_MS):
                    raise
                mixxx.set(in_g, 'play', 0)
                if mixxx.get(in_g, 'play') >= .5:
                    raise CueVerificationError('incoming kept playing after a measured miss') from miss
                heard = mixxx.get('[Master]', 'crossfader')
                if (not math.isfinite(heard)
                        or abs(heard - crossfader_target(event['from_deck'])) > .02):
                    raise CueVerificationError(
                        'incoming deck must remain inaudible during measured start') from miss
                _strict_cue_position(mixxx, in_g, spec['cue_seconds']/in_duration,
                                     in_duration, 20., 0., 2.)
                extra_lead = max(_MEASURED_LEAD_MIN_S,
                                 min(_MEASURED_LEAD_MAX_S, extra_lead + phase/1000.))
                command_lead = base_lead + extra_lead
                relaunched = True
                print(f'  measured start late {phase:+.1f} ms; incoming still silent, '
                      f'relaunching once on the next snare')
                continue
            break
        mixxx.set(in_g, 'quantize', quantize)
        time.sleep(SEEK_SETTLE_S)
        error = check_phase()  # engine settlement must not undo the phase
        if relaunched:
            mixxx.measured_start_lead_s = extra_lead
        if spec.get('approved_launch_delay'):
            print(f'  human-approved launch: +1 musical beat; original cue {spec["cue_seconds"]:.4f}s; '
                  f'error vs heard target {error:+.1f} ms (limit {spec["tolerance_ms"]:g} ms)')
        else:
            print(f'  measured backbeat: tempo-only sync; original cue {spec["cue_seconds"]:.4f}s; '
                  f'snare phase {error:+.1f} ms (limit {spec["tolerance_ms"]:g} ms)')
    except Exception as error:
        try:
            mixxx.set(in_g, 'play', 0)
        except Exception:
            pass
        if isinstance(error, CueVerificationError):
            raise
        raise CueVerificationError(f'measured backbeat start failed: {error}') from error
    finally:
        try:
            mixxx.set(in_g, 'quantize', quantize)
        except Exception as error:
            raise CueVerificationError('could not restore incoming quantize; manual stop may be required') from error


def _strict_cue_position(mixxx, group, position, duration, tolerance_ms, settle_s, timeout_s):
    tolerance = tolerance_ms / 1000.0 / duration
    held = False
    try:
        playing = mixxx.get(group, "play")
        if not math.isfinite(playing) or playing >= .5:
            raise CueVerificationError(f"{group}: strict cue requires a stopped deck")
        quantize = mixxx.get(group, "quantize")
        try:
            mixxx.set(group, "quantize", 0)
            mixxx.set(group, "playposition", position)
            deadline = time.monotonic() + max(0., timeout_s)
            stable_since = None
            while time.monotonic() < deadline:
                actual = mixxx.get(group, "playposition")
                if not math.isfinite(actual) or abs(actual - position) > tolerance:
                    mixxx.set(group, "playposition", position)
                    stable_since = None
                elif settle_s <= 0:
                    held = True
                    break
                elif stable_since is None:
                    stable_since = time.monotonic()
                elif time.monotonic() - stable_since >= .5:
                    held = True
                    break
                time.sleep(.05)
        finally:
            mixxx.set(group, "quantize", quantize)
        # Do not restore quantize and immediately pronounce success: let the
        # engine apply it, then check the actual source position once more.
        time.sleep(SEEK_SETTLE_S)
        actual = mixxx.get(group, "playposition")
        if not held or not math.isfinite(actual) or abs(actual - position) > tolerance:
            raise CueVerificationError(
                f"{group}: strict cue {position * duration:.4f}s not held within "
                f"{tolerance_ms:g} ms (observed {actual * duration:.4f}s)"
            )
        return actual
    except CueVerificationError:
        raise
    except Exception as error:
        raise CueVerificationError(f"{group}: strict cue verification failed: {error}") from error


def cue_deck(
    mixxx: MixxxControl,
    deck: int,
    *,
    cue_fraction: float = 0.1,
    cue_seconds: float | None = None,
    duration: float | None = None,
    settle_s: float = 1.5,
    timeout_s: float = 8.0,
    cue_tolerance_ms: float | None = None,
) -> tuple[float, str]:
    """Seek a stopped deck and verify Mixxx accepted the requested cue.

    cue_tolerance_ms opts into fail-closed, millisecond-scale verification.
    Omission preserves the existing heard legacy cue behavior unchanged.

    Setting `playposition` once is not enough. Mixxx's `[Controls] CueRecall`
    preference (here: 3 = IntroStart) makes every freshly loaded deck
    auto-seek to its own detected intro-start marker — and that seek fires
    on a DELAY after `track_loaded` flips true, racing our manual seek
    rather than preceding it. Discovered 2026-07-14 live: a deck manually
    seeked to 19.65s (skipping Regulate's spoken intro per a dj_notes
    directive, verified exact against the synced lyrics) would hold for
    tens of milliseconds, then silently jump to ~0.24s (the track's
    auto-detected intro-start) on its own — sometimes before `play`, so
    the wrong content was already cued and playing before a transition
    even reached it. Writing Mixxx's `cue_point`/`cue_set` controls
    directly does NOT help: `cue_point` is a read-only mirror of the
    track's real persisted cue object, refreshed from
    `loadCuesFromTrack()`, not a target you can just set (verified: it
    silently reverts too). The only mechanism that reliably wins the race
    is polling: keep re-asserting `playposition` until it holds steady
    through the deferred auto-seek's actual firing window, then it's safe.
    """
    strict = cue_options({"cue_tolerance_ms": cue_tolerance_ms})
    group = deck_group(deck)
    duration = duration or _wait_for(
        mixxx, group, "duration", lambda value: value > 0, LOAD_TIMEOUT_S
    )
    if strict and (not math.isfinite(duration) or duration <= 0):
        raise ValueError("strict cue requires a positive finite duration")
    from brain.phrase_analysis import seekable_cue_seconds

    if cue_seconds is not None:
        # A wrapped Mixxx first-beat (2**64-77 frames / 44100) is far past
        # duration. The old min(0.95, cue/duration) seeked to the last 5%
        # of the file, then the next 32-beat transition ran off the end.
        safe_cue = seekable_cue_seconds(cue_seconds, duration)
        position = safe_cue / duration
    else:
        position = cue_fraction
    if strict:
        if not math.isfinite(position) or not 0 <= position <= .95:
            raise ValueError("strict cue must be within the seekable first 95% of the source")
        actual = _strict_cue_position(
            mixxx, group, position, duration, strict["cue_tolerance_ms"], settle_s, timeout_s
        )
        return actual, (f"{position * duration:.4f}s strictly verified at "
                        f"{actual * duration:.4f}s (±{strict['cue_tolerance_ms']:g} ms)")
    position = min(0.95, max(0.0, position))
    # A cue in seconds names a beat, so it has to be parked exactly. Until
    # 2026-12-23 any position within a full second counted as "verified".
    # Mixxx re-seeks a freshly loaded deck to its own intro marker when its
    # analysis reports in, and if that lands between our seek and the next
    # audio callback, our seek is lost. The marker is snapped to a beat and
    # sits within a second of most of our cues, so the old slack accepted it:
    # the song then came in exactly one beat early, about one load in forty
    # (silent trials, 2026-12-23). The re-assert loop below was written for
    # this race and only needed a tolerance small enough to see it.
    if cue_seconds is not None:
        tolerance = CUE_PARK_TOLERANCE_S / duration
    else:
        tolerance = max(0.002, 1.0 / duration)

    # Do not fail-closed on the first poll. Mixxx CueRecall (IntroStart)
    # fires on a delay after load, and a deck that just hit end-of-track
    # (Back Down ~4:00 of a 4:03 file) can ignore the first seek. Keep
    # re-asserting until the position holds, same as the 2026-07-14 race.
    mixxx.set(group, "playposition", position)
    hold_s = 0.5 if settle_s > 0 else 0.0
    deadline = time.monotonic() + max(0.0, timeout_s)
    stable_since: float | None = None
    reasserted = 0
    while time.monotonic() < deadline:
        actual = mixxx.get(group, "playposition")
        if abs(actual - position) > tolerance:
            mixxx.set(group, "playposition", position)
            stable_since = None
            reasserted += 1
        elif hold_s <= 0:
            break
        elif stable_since is None:
            stable_since = time.monotonic()
        elif time.monotonic() - stable_since >= hold_s:
            break
        time.sleep(0.05)
    actual_position = mixxx.get(group, "playposition")
    if abs(actual_position - position) > tolerance:
        # Never kill a live mix over a cue; the landing check before the fade
        # still measures which beat the deck comes in on.
        print(
            f"  WARNING: {group} is parked at {actual_position * duration:.3f}s, not its cue "
            f"{position * duration:.3f}s. It never held there. Proceeding so the mix does not die"
        )
    elif reasserted and cue_seconds is not None:
        print(f"  (deck {deck} had moved off its cue after loading; put back at {position * duration:.3f}s)")
    actual_seconds = actual_position * duration
    cue_label = (
        f"{cue_seconds:.2f}s verified at {actual_seconds:.2f}s"
        if cue_seconds is not None
        else f"{position:.1%} verified at {actual_position:.1%}"
    )
    return actual_position, cue_label


def load_deck(
    mixxx: MixxxControl,
    deck: int,
    path: str,
    cue_fraction: float = 0.1,
    cue_seconds: float | None = None,
    expected_bpm: float | None = None,
    *,
    cue_tolerance_ms: float | None = None,
) -> None:
    strict = cue_options({"cue_tolerance_ms": cue_tolerance_ms})
    group = deck_group(deck)
    mixxx.set(group, "play", 0)
    # A freed deck can still carry the previous track's deliberate tempo or
    # key bridge. BPM is a *rate-adjusted* Mixxx readback, so neutralize those
    # controls before loading and before using BPM as the new-track identity
    # barrier. Otherwise a valid new track can wait forever for its native BPM.
    mixxx.set(group, "rate", 0.0)
    mixxx.set(group, "pitch_adjust", 0.0)
    # End-of-track decks (playposition ≈ 1) sometimes refuse the next seek
    # until they are walked off the end marker.
    mixxx.set(group, "playposition", 0.0)
    try:
        mixxx.set(group, "eject", 1)
        _wait_for(mixxx, group, "track_loaded", lambda v: v < 0.5, 5.0)
    except TimeoutError:
        pass
    mixxx.load(deck, path)
    mixxx.set(group, "rate", 0.0)
    mixxx.set(group, "pitch_adjust", 0.0)
    _wait_for(mixxx, group, "track_loaded", lambda v: v >= 0.5, LOAD_TIMEOUT_S)
    # track_loaded may remain true across a replacement. Waiting only for a
    # positive BPM/duration can therefore accept the previous track's stale
    # values and cue the wrong file. The plan knows the intended analyzed BPM,
    # so use it as the load-identity barrier before touching playposition.
    tolerance = max(0.35, (expected_bpm or 0.0) * 0.01)
    try:
        bpm = _wait_for(
            mixxx,
            group,
            "bpm",
            lambda v: v > 0 and (
                expected_bpm is None or abs(v - expected_bpm) <= tolerance
            ),
            LOAD_TIMEOUT_S,
        )
    except TimeoutError:
        # A newly-added track whose analysis hasn't settled into Mixxx's own
        # cache yet (seen live, 2026-07-16, on a track added earlier the
        # same session) can miss this identity-barrier check indefinitely.
        # One track's slow/flaky analysis must not crash the whole live
        # set -- fall back to whatever Mixxx currently reports (or the
        # plan's own expected value if Mixxx still reports nothing) and
        # keep going, loudly, rather than raising.
        bpm = mixxx.get(group, "bpm")
        if bpm <= 0:
            bpm = expected_bpm or 0.0
        print(
            f"  WARNING: {group} bpm never confirmed near expected "
            f"{expected_bpm} within {LOAD_TIMEOUT_S:.0f}s (reads {bpm:.2f}) "
            "-- proceeding anyway, cue timing may be slightly off"
        )
    duration = _wait_for(mixxx, group, "duration", lambda v: v > 0, LOAD_TIMEOUT_S)
    _, cue_label = cue_deck(
        mixxx,
        deck,
        cue_fraction=cue_fraction,
        cue_seconds=cue_seconds,
        duration=duration,
        **strict,
    )
    mixxx.set(group, "volume", 1.0)
    mixxx.set(group, "keylock", 1)
    if not strict:
        mixxx.set(group, "quantize", 1)
    mixxx.set(group, "rate", 0.0)
    mixxx.set(group, "pitch_adjust", 0.0)
    remember_parked_cue(mixxx, deck, path, cue_seconds)
    print(
        f"[load] deck {deck}: {Path(path).name}  "
        f"({duration:.0f}s, {bpm:.2f} BPM, cue {cue_label})"
    )


def remember_parked_cue(mixxx: MixxxControl, deck: int, path: str, cue_seconds: float | None) -> None:
    """Note where a freshly loaded deck sits, for the landing check at its blend.

    Kept on the control object, like the measured-start lead, so the audition
    and the full runner share it. A read that fails simply leaves no note.
    """
    from hands import landing

    parked = getattr(mixxx, "parked_cues", None)
    if not isinstance(parked, dict):
        parked = {}
        try:
            mixxx.parked_cues = parked
        except Exception:  # a control object that takes no attributes
            return
    note = landing.parked_cue(mixxx, deck_group(deck), cue_seconds)
    if note is None:
        parked.pop(deck, None)
        return
    note["track_id"] = path
    parked[deck] = note


def ensure_deck_playing(mixxx: MixxxControl, deck: int) -> None:
    """Recover a live deck whose play control was lost during a preload."""
    group = deck_group(deck)
    if mixxx.get(group, "play") >= 0.5:
        return
    print(f"  (deck {deck} was stopped unexpectedly; resuming at its current cue)")
    mixxx.set(group, "play", 1)
    _wait_for(mixxx, group, "play", lambda value: value >= 0.5, 3.0)


def _safe_body_beats(
    mixxx: MixxxControl,
    deck: int,
    requested_beats: int,
    *,
    next_transition_beats: int,
    safety_beats: int = 4,
    skip_beats: int = 0,
) -> int:
    """Clamp a body ride so the file cannot end before its transition.

    Live playposition already includes the incoming overlap consumed before
    this body. Reserve the next anchor, the complete outgoing transition, any
    in-play skip jump (those beats consume audio without counting as live
    wait), and a small margin. Preserve mod-4 count when shortening.
    """
    requested = max(0, int(requested_beats))
    group = deck_group(deck)
    duration = mixxx.get(group, "duration")
    position = mixxx.get(group, "playposition")
    bpm = mixxx.get(group, "bpm")
    if duration <= 0 or bpm <= 0 or not 0.0 <= position <= 1.0:
        return requested
    remaining_seconds = max(0.0, duration * (1.0 - position))
    available_beats = int(remaining_seconds * bpm / 60.0)
    reserved = (
        max(0, int(next_transition_beats))
        + 1
        + max(0, int(safety_beats))
        + max(0, int(skip_beats))
    )
    max_body = max(0, available_beats - reserved)
    if requested <= max_body:
        return requested
    reduction = ((requested - max_body + 3) // 4) * 4
    return max(0, requested - reduction)


def _wait_for_anchor_or_continue(
    mixxx: MixxxControl,
    *,
    port: int,
    out_group: str,
    in_group: str,
    to_deck: int,
) -> bool:
    """Anchor normally, or continue on the cued deck instead of crashing."""
    try:
        wait_for_next_beat(port, out_group)
        return True
    except TimeoutError as error:
        mixxx.set(in_group, "play", 1)
        mixxx.set("[Master]", "crossfader", crossfader_target(to_deck))
        mixxx.set(out_group, "play", 0)
        print(
            f"  WARNING: {out_group} could not provide a live beat anchor "
            f"({error}); emergency continuation on deck {to_deck}"
        )
        return False


def apply_moves(mixxx: MixxxControl, from_deck: int, to_deck: int, moves: list[str]) -> None:
    """Pre-transition instrument gestures (EQ/filter/rate)."""
    out_g, in_g = deck_group(from_deck), deck_group(to_deck)
    for move in moves:
        if move == "eq_kill_out_low":
            try:
                mixxx.set(eq_group(from_deck), "parameter1", 0.0)
            except Exception:
                pass
        elif move == "eq_boost_in_mid":
            try:
                mixxx.set(eq_group(to_deck), "parameter2", EQ_UNITY * 1.4)
            except Exception:
                pass
        elif move == "eq_dip_out_mid":
            try:
                mixxx.set(eq_group(from_deck), "parameter2", EQ_UNITY * 0.5)
            except Exception:
                pass
        elif move == "eq_kill_out_high":
            try:
                mixxx.set(eq_group(from_deck), "parameter3", 0.0)
            except Exception:
                pass
        elif move == "eq_restore":
            for deck in (from_deck, to_deck):
                try:
                    eg = eq_group(deck)
                    mixxx.set(eg, "parameter1", EQ_UNITY)
                    mixxx.set(eg, "parameter2", EQ_UNITY)
                    mixxx.set(eg, "parameter3", EQ_UNITY)
                except Exception:
                    pass
        elif move == "filter_open_in":
            try:
                mixxx.set(filter_group(to_deck), "super1", 0.65)
            except Exception:
                pass
        elif move == "filter_sweep_out":
            try:
                # sweep filter closed on outgoing
                for value in (0.5, 0.35, 0.2, 0.1):
                    mixxx.set(filter_group(from_deck), "super1", value)
                    time.sleep(0.05)
            except Exception:
                pass
        elif move == "filter_reset":
            for deck in (from_deck, to_deck):
                try:
                    mixxx.set(filter_group(deck), "super1", 0.5)
                except Exception:
                    pass
        elif move == "rate_nudge_in":
            mixxx.set(in_g, "rate", 0.05)
        elif move == "optional_loop_roll_out":
            try:
                mixxx.set(out_g, "beatloop_4_activate", 1)
                time.sleep(0.4)
                mixxx.set(out_g, "reloop_toggle", 1)
            except Exception:
                pass
        elif move == "echo_out_exit":
            echo_out_exit(mixxx, from_deck)
        # sync / crossfade handled by transition()


# Convention, not a runtime lookup: Mixxx exposes no load-by-name control
# (EffectSlot's `loaded_effect` only takes a 1-indexed position in the
# visible-effects list, which isn't stable across machines/plugin sets —
# see docs/MIXXX_CONTROL_SURFACE.md). So one unit+slot is reserved by
# convention for Echo, loaded ONCE by hand via the Mixxx GUI. On this
# machine's skin that ended up being Unit 2 / slot 3 (the compact 4-DECKS
# effects strips don't label unit numbers, so match whatever's actually
# loaded rather than fight the GUI for a specific slot). Everything after
# that load is name-stable (enabled/mix/routing) — no further GUI
# interaction or index guessing is ever needed.
ECHO_UNIT = "[EffectRack1_EffectUnit2]"
ECHO_SLOT = "[EffectRack1_EffectUnit2_Effect3]"
ECHO_DELAY_BEATS = 0.5
ECHO_FEEDBACK = 0.68
ECHO_SEND = 0.75
ECHO_WET_MIX = 0.5
ECHO_TAIL_BEATS = 4.0


def echo_ready(mixxx: MixxxControl) -> bool:
    try:
        return mixxx.get(ECHO_SLOT, "loaded") > 0.5
    except Exception:
        return False


def echo_out_exit(mixxx: MixxxControl, deck: int, *, to_deck: int | None = None) -> None:
    """Perform a post-fader, beat-synced echo throw into the next track.

    Feed a quantized half-beat Echo for one beat, pull the outgoing dry
    signal on the next beat, and keep the routed effect alive while four
    beats of repeats decay. The previous implementation immediately
    unrouted the effect after its volume ramp, which killed Mixxx's delay
    buffer and made an "echo out" sound like a plain cut.

    No-ops (with a one-time note) if Echo hasn't been loaded into the
    configured unit/slot — see ECHO_UNIT/ECHO_SLOT above.
    """
    global _echo_missing_noted
    if not echo_ready(mixxx):
        if not _echo_missing_noted:
            print(f"  (Echo not loaded into {ECHO_SLOT} — echo_out_exit skipped;"
                  " one-time GUI step, see docs/MIXXX_CONTROL_SURFACE.md)")
            _echo_missing_noted = True
        return
    group = deck_group(deck)
    route_key = f"group_{group}_enable"
    bpm = mixxx.get(group, "bpm") or 100.0
    beat_seconds = 60.0 / max(60.0, min(200.0, bpm))

    # Echo's knob order is fixed by its Mixxx manifest:
    # Time, Feedback, Ping Pong, Send; Quantize is button parameter 1.
    mixxx.set(ECHO_SLOT, "parameter1", ECHO_DELAY_BEATS)
    mixxx.set(ECHO_SLOT, "parameter2", ECHO_FEEDBACK)
    mixxx.set(ECHO_SLOT, "parameter3", 0.0)
    mixxx.set(ECHO_SLOT, "parameter4", ECHO_SEND)
    mixxx.set(ECHO_SLOT, "button_parameter1", 1)
    mixxx.set(ECHO_SLOT, "button_parameter2", 0)
    mixxx.set(ECHO_SLOT, "enabled", 1)
    mixxx.set(ECHO_UNIT, route_key, 1)
    mixxx.set(ECHO_UNIT, "mix", ECHO_WET_MIX)

    # Give the delay buffer one complete beat of musical material before
    # the fader pull. This is the audible "throw", not a volume fade.
    time.sleep(beat_seconds)

    in_group = deck_group(to_deck) if to_deck is not None else None
    start_cf = mixxx.get("[Master]", "crossfader") if in_group else None
    end_cf = crossfader_target(to_deck) if in_group else None
    if in_group:
        mixxx.set(in_group, "play", 1)

    # A quick dry cut on the beat lets the buffered repeats remain distinct.
    # Mixxx processes effects post-fader, so the echo continues after both
    # the channel fader and crossfader have moved away from the source deck.
    steps = 5
    for i in range(steps + 1):
        progress = i / steps
        mixxx.set(group, "volume", 1.0 - progress)
        if in_group:
            mixxx.set("[Master]", "crossfader", start_cf + (end_cf - start_cf) * progress)
        time.sleep(beat_seconds * 0.04)
    mixxx.set(group, "play", 0)

    # Crucially, leave the effect routed while its delay buffer decays.
    tail_beats = ECHO_TAIL_BEATS if in_group else 1.0
    time.sleep(tail_beats * beat_seconds)

    # Clean up only after the tail; the outgoing deck is already stopped,
    # so restoring its fader cannot leak audio before its next load.
    mixxx.set(ECHO_UNIT, route_key, 0)
    mixxx.set(ECHO_UNIT, "mix", 0.0)
    mixxx.set(group, "volume", 1.0)


_echo_missing_noted = False


SEGUE_LIMITS = {
    "outgoing_end_seconds": (1.0, 3600.0),
    "from_seconds": (0.0, 3600.0),
    "feed_until_seconds": (0.0, 3600.0),
    "delay_beats": (0.125, 2.0),       # Mixxx Echo's own range, in the deck's grid beats
    "feedback": (0.0, 0.8),            # above this the repeats stop decaying in a few seconds
    "send": (0.0, 1.0),
    "wet": (0.0, 0.7),
    "tail_seconds": (0.5, 12.0),
    "until_seconds": (0.0, 3600.0),
    "every_seconds": (0.2, 8.0),
    "gain": (0.05, 1.0),
}
REPEAT_EDGE_S = 0.04      # each repeat opens and closes over 40 ms, so it never clicks


def album_segue(event: dict) -> dict | None:
    """The `album_segue` entry of a transition's effects, checked, or None.

    An album segue plays the outgoing record to the end of its music, as an
    album runs one track into the next, and starts the incoming one from its
    cue at that moment. Nothing is cut or faded: past its end the outgoing deck
    is silent. An optional `echo` feeds the outgoing deck's last words, and only
    those, into the reserved Echo; the repeats ring on over the incoming start.
    Ernest, 2026-11-29: "play the intro all the way ... echo the last part where
    Nas says verbally 'It was Written'".
    """
    effects = event.get("effects")
    if not isinstance(effects, dict) or "album_segue" not in effects:
        return None
    segue = effects["album_segue"]
    if not isinstance(segue, dict):
        raise ValueError("album_segue must be an object")

    def number(source: dict, key: str, default=None) -> float:
        value = source.get(key, default)
        low, high = SEGUE_LIMITS[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) \
                or not low <= float(value) <= high:
            raise ValueError(f"album_segue {key} must be a number from {low:g} to {high:g}")
        return float(value)

    checked = {"outgoing_end_seconds": number(segue, "outgoing_end_seconds"), "echo": None}
    echo = segue.get("echo")
    if echo is not None:
        if not isinstance(echo, dict):
            raise ValueError("album_segue echo must be an object")
        checked["echo"] = {
            "from_seconds": number(echo, "from_seconds"),
            "feed_until_seconds": number(echo, "feed_until_seconds"),
            "delay_beats": number(echo, "delay_beats", 1.0),
            "feedback": number(echo, "feedback", 0.55),
            "send": number(echo, "send", ECHO_SEND),
            "wet": number(echo, "wet", ECHO_WET_MIX),
            "tail_seconds": number(echo, "tail_seconds", 6.0),
        }
        e = checked["echo"]
        if not e["from_seconds"] < e["feed_until_seconds"] <= checked["outgoing_end_seconds"]:
            raise ValueError("album_segue echo must feed from before feed_until_seconds, which is at "
                             "or before the outgoing end")
    repeat = segue.get("repeat")
    checked["repeat"] = None
    if repeat is not None:
        if not isinstance(repeat, dict):
            raise ValueError("album_segue repeat must be an object")
        gains = repeat.get("gains")
        if not isinstance(gains, list) or not 1 <= len(gains) <= 8:
            raise ValueError("album_segue repeat gains must list 1 to 8 levels, one per repeat")
        checked["repeat"] = {
            "from_seconds": number(repeat, "from_seconds"),
            "until_seconds": number(repeat, "until_seconds"),
            "every_seconds": number(repeat, "every_seconds"),
            "gains": [number({"gain": g}, "gain") for g in gains],
        }
        r = checked["repeat"]
        if not r["from_seconds"] < r["until_seconds"] <= checked["outgoing_end_seconds"]:
            raise ValueError("album_segue repeat must run from before until_seconds, at or before the outgoing end")
        if r["every_seconds"] < r["until_seconds"] - r["from_seconds"]:
            raise ValueError("album_segue repeat every_seconds must be at least the repeated words' length")
    if event.get("op") != "transition":
        raise ValueError("album_segue is only valid on a transition")
    return checked


# Where Mixxx keeps its list of effects, newest layout first. Mixxx has no
# load-by-name control: a slot's `loaded_effect` takes a 1-based position in
# this list (docs/MIXXX_CONTROL_SURFACE.md), so the position is read from the
# list on this machine every time, never hard-coded.
MIXXX_EFFECTS_XML = (
    "~/Library/Containers/org.mixxx.mixxx/Data/Library/Application Support/Mixxx/effects.xml",
    "~/Library/Application Support/Mixxx/effects.xml",
    "~/.mixxx/effects.xml",
)
ECHO_EFFECT = ("org.mixxx.effects.echo", "Built-In")


def echo_list_position(paths=MIXXX_EFFECTS_XML) -> int | None:
    """Echo's 1-based place in this machine's Mixxx effect list, or None if it cannot be read."""
    import os
    import xml.etree.ElementTree as ET

    override = os.environ.get("CLAWDJ_MIXXX_EFFECTS_XML")
    for candidate in ([override] if override else list(paths)):
        path = Path(candidate).expanduser()
        if not path.is_file():
            continue
        try:
            visible = [(e.findtext("Id"), e.findtext("BackendType"))
                       for e in ET.parse(path).getroot().findall("./VisibleEffects/Effect")]
            return visible.index(ECHO_EFFECT) + 1
        except (ET.ParseError, ValueError, OSError):
            return None
    return None


def ensure_echo(mixxx: MixxxControl, *, sleep=time.sleep) -> tuple[bool, bool]:
    """(ready, loaded_here): make sure the reserved slot holds Echo.

    An empty slot gets Echo by its list position and is emptied again by the
    caller afterwards. A slot that already holds Echo is used as it is. A slot
    holding anything else is left alone and reported as not ready: another
    effect is never replaced, and never mistaken for an echo.
    """
    position = echo_list_position()
    try:
        if mixxx.get(ECHO_SLOT, "loaded") > 0.5:
            return (position is None or int(mixxx.get(ECHO_SLOT, "loaded_effect")) == position), False
        if position is None:
            return False, False
        mixxx.set(ECHO_SLOT, "loaded_effect", position)
        for _ in range(20):
            if mixxx.get(ECHO_SLOT, "loaded") > 0.5 and int(mixxx.get(ECHO_SLOT, "loaded_effect")) == position:
                return True, True
            sleep(0.05)
        return False, True
    except Exception:
        return False, False


def _source_seconds(mixxx: MixxxControl, group: str, duration: float) -> float:
    return mixxx.get(group, "playposition") * duration


def perform_album_segue(mixxx: MixxxControl, event: dict, *, clock=time.monotonic, sleep=time.sleep) -> None:
    """Play the outgoing deck to its chosen end, echo or repeat its last words, start the next record.

    The outgoing deck stays at full level until `outgoing_end_seconds`. There
    its dry signal is closed over 40 ms and, unless its last words are being
    cue-repeated, the deck is stopped, so nothing recorded after that point can
    sound (a skit, a second song on the same file). An echo keeps ringing
    after the close: Mixxx's effects sit after the channel fader.
    """
    segue = album_segue(event)
    from_deck, to_deck = int(event["from_deck"]), int(event["to_deck"])
    out_g, in_g = deck_group(from_deck), deck_group(to_deck)
    duration = mixxx.get(out_g, "duration")
    if duration <= 0:
        raise RuntimeError(f"{out_g} reports no duration for the album segue")
    end = min(segue["outgoing_end_seconds"], duration)
    if event.get("incoming_bpm_target") is not None:
        set_bpm_target(mixxx, to_deck, float(event["incoming_bpm_target"]))
    else:
        mixxx.set(in_g, "rate", 0.0)
    mixxx.set(in_g, "volume", 1.0)

    def wait_until(seconds: float) -> None:
        deadline = clock() + max(0.0, seconds - _source_seconds(mixxx, out_g, duration)) + 5.0
        while _source_seconds(mixxx, out_g, duration) < seconds and mixxx.get(out_g, "play") >= 0.5:
            if clock() > deadline:
                raise CueVerificationError(f"{out_g} did not reach {seconds:.2f}s for the album segue")
            sleep(0.01)

    echo = segue["echo"]
    repeat = segue["repeat"]
    routes = [f"group_{deck_group(deck)}_enable" for deck in (1, 2, 3, 4)]
    route_key = f"group_{out_g}_enable"
    unit_before: dict[str, float] = {}
    slot_enabled_before = 0.0
    loaded_here = False
    owned = False
    if echo:
        # Taken before anything is loaded: with the unit's wet level at zero and no deck
        # routed, nothing can sound through it until the throw.
        try:
            unit_before = {key: mixxx.get(ECHO_UNIT, key) for key in ("mix", "mix_mode", "enabled", *routes)}
            mixxx.set(ECHO_UNIT, "mix", 0.0)
            for key in routes:
                mixxx.set(ECHO_UNIT, key, 0)
            owned = True
            ready, loaded_here = ensure_echo(mixxx, sleep=sleep)
            slot_enabled_before = mixxx.get(ECHO_SLOT, "enabled") if ready else 0.0
        except Exception:
            ready = False
        if not ready:
            print(f"  (no Echo could be put in {ECHO_SLOT}: the album segue plays without its echo)")
            echo = None
    try:
        if echo:
            wait_until(echo["from_seconds"])
            mixxx.set(ECHO_SLOT, "parameter1", echo["delay_beats"])
            mixxx.set(ECHO_SLOT, "parameter2", echo["feedback"])
            mixxx.set(ECHO_SLOT, "parameter3", 0.0)
            mixxx.set(ECHO_SLOT, "parameter4", echo["send"])
            mixxx.set(ECHO_SLOT, "button_parameter1", 1)
            mixxx.set(ECHO_SLOT, "button_parameter2", 0)
            mixxx.set(ECHO_SLOT, "enabled", 1)
            mixxx.set(ECHO_UNIT, "mix_mode", 0)
            mixxx.set(ECHO_UNIT, "enabled", 1)
            mixxx.set(ECHO_UNIT, route_key, 1)
            mixxx.set(ECHO_UNIT, "mix", echo["wet"])
            print(f"  echo on deck {from_deck} from {echo['from_seconds']:.2f}s"
                  + (" (Echo loaded for this move)" if loaded_here else ""))
            wait_until(echo["feed_until_seconds"])
            mixxx.set(ECHO_SLOT, "parameter4", 0.0)      # nothing more goes in; the repeats ring on
            print(f"  echo feed closed at {echo['feed_until_seconds']:.2f}s; repeats continue")
        wait_until(end)
        # The outgoing record has reached its end: the next one starts from its cue, as on the
        # album. The crossfader goes to centre first so the repeats are heard whatever the
        # effect routing, and only to the incoming side once they have died away.
        mixxx.set(in_g, "play", 1)
        mixxx.set("[Master]", "crossfader", 0.0)
        for step in range(1, 5):                      # close the outgoing dry signal over 40 ms
            mixxx.set(out_g, "volume", 1 - step / 4)
            sleep(REPEAT_EDGE_S / 4)
        print(f"  album segue at {end:.2f}s -> deck {to_deck} from its cue")
        if repeat:
            # A cue repeat of the last words: the outgoing deck jumps back to them and plays
            # them once more at each level, opening and closing over 40 ms, while the incoming
            # record carries on underneath.
            started = clock()
            for index, gain in enumerate(repeat["gains"]):
                sleep(max(0.0, started + index * repeat["every_seconds"] - clock()))
                mixxx.set(out_g, "playposition", repeat["from_seconds"] / duration)
                if mixxx.get(out_g, "play") < 0.5:
                    mixxx.set(out_g, "play", 1)
                mixxx.set(out_g, "volume", gain)
                print(f"  cue repeat {index + 1}: {repeat['from_seconds']:.2f}-{repeat['until_seconds']:.2f}s at {gain:g}")
                deadline = clock() + (repeat["until_seconds"] - repeat["from_seconds"]) + 2.0
                while _source_seconds(mixxx, out_g, duration) < repeat["until_seconds"] - REPEAT_EDGE_S \
                        and clock() < deadline:
                    sleep(0.005)
                for step in range(1, 5):
                    mixxx.set(out_g, "volume", gain * (1 - step / 4))
                    sleep(REPEAT_EDGE_S / 4)
        mixxx.set(out_g, "play", 0)                   # nothing after the chosen end can sound
        if echo:
            sleep(max(0.0, echo["tail_seconds"] - 1.5))
            steps = 30
            for step in range(1, steps + 1):          # the last repeats go down over 1.5 s
                mixxx.set(ECHO_UNIT, "mix", echo["wet"] * (1 - step / steps))
                sleep(1.5 / steps)
    finally:
        if owned:
            # The unit goes back exactly as it was found; an Echo loaded here is taken out again.
            for group, key, value in [(ECHO_UNIT, "mix", 0.0), (ECHO_UNIT, route_key, 0),
                                      (ECHO_SLOT, "enabled", slot_enabled_before)]:
                try:
                    mixxx.set(group, key, value)
                except Exception:
                    pass
            if loaded_here:
                for value in (1, 0):
                    try:
                        mixxx.set(ECHO_SLOT, "clear", value)
                    except Exception:
                        pass
            for key, value in unit_before.items():
                try:
                    mixxx.set(ECHO_UNIT, key, value)
                except Exception:
                    pass
    mixxx.set("[Master]", "crossfader", crossfader_target(to_deck))
    mixxx.set(out_g, "play", 0)
    mixxx.set(out_g, "volume", 1.0)


def perform_juggle_intro(mixxx: MixxxControl, event: dict) -> None:
    """Beat-juggle the opener cue between two copies of the same track.

    Each chop is a fresh cue drop. The idle copy is recued *while* the
    live copy plays, then started before the live copy is stopped, so
    there is no hole between repeats. Quantize is off for the juggle:
    Mixxx would otherwise hold play=1 until the next beat, which is the
    audible lag between cue hits.

    If the last chop is already on the opener deck, it continues into the
    song — no extra stop/rewind. The other deck is borrowed; the plan's
    following `load` reloads the real second track onto it.
    """
    deck = int(event["deck"])
    other = 2 if deck == 1 else 1
    group, other_group = deck_group(deck), deck_group(other)
    track_id = event.get("track_id")
    if not track_id:
        print("  juggle_intro: no track_id on this event, falling back to a plain start")
        mixxx.set("[Master]", "crossfader", crossfader_target(deck))
        mixxx.set(group, "play", 1)
        return

    bpm = mixxx.get(group, "bpm") or 95.0
    period = 60.0 / max(60.0, min(200.0, bpm))
    cue_position = mixxx.get(group, "playposition")

    load_deck(
        mixxx,
        other,
        track_id,
        cue_fraction=float(event.get("cue_fraction", cue_position)),
        cue_seconds=event.get("cue_seconds"),
        expected_bpm=bpm,
    )
    mixxx.set(group, "volume", 1.0)
    mixxx.set(other_group, "volume", 1.0)
    for candidate in (group, other_group):
        mixxx.set(candidate, "quantize", 0)
        mixxx.set(candidate, "play", 0)
        mixxx.set(candidate, "playposition", cue_position)

    chops = max(2, int(event.get("juggle_chops", 6)))
    hold_beats = float(event.get("juggle_hold_beats", 1.0))
    hold_s = hold_beats * period
    print(f"  juggle_intro: {chops} repeated cue drops between deck {deck} and deck {other} "
          f"on {event.get('track')}")

    mixxx.set("[Master]", "crossfader", crossfader_target(deck))
    mixxx.set(group, "play", 1)
    for i in range(chops):
        active = deck if i % 2 == 0 else other
        nxt = other if active == deck else deck
        if i < chops - 1:
            idle = deck_group(nxt)
            mixxx.set(idle, "play", 0)
            mixxx.set(idle, "playposition", cue_position)
            time.sleep(hold_s)
            mixxx.set(idle, "play", 1)
            mixxx.set("[Master]", "crossfader", crossfader_target(nxt))
            mixxx.set(deck_group(active), "play", 0)
        else:
            time.sleep(hold_s)
            if active != deck:
                mixxx.set(group, "playposition", cue_position)
                mixxx.set(group, "play", 1)
                mixxx.set("[Master]", "crossfader", crossfader_target(deck))
                mixxx.set(other_group, "play", 0)

    mixxx.set(other_group, "play", 0)
    mixxx.set("[Master]", "crossfader", crossfader_target(deck))
    for candidate in (group, other_group):
        mixxx.set(candidate, "quantize", 1)
    print(f"  juggle landed on deck {deck}; last cue drop continues into the song")


def perform_juggle_brake_intro(mixxx: MixxxControl, event: dict, *, port: int) -> None:
    """Juggle the opener against a second copy of itself over its
    instrumental intro (same beat-anchored chop as juggle_intro), then
    brake the platter to a hard, abrupt stop -- vinyl pulled to a halt by
    hand -- rewind to the original cue, and resume playing immediately,
    right here. Deliberately does NOT leave it paused for the plan's
    following `start` event to pick up later (unlike echo_tease_drop) --
    that event fires after the next `load` (reloading deck 2 with the real
    second track), which takes real wall-clock time and would leave a dead
    silent gap between the brake and the replay. cue_position is already a
    beat-aligned cue (dj_notes cue_seconds or the lyric-snapped default),
    so resuming the instant the rewind lands is already "on the beat" --
    no extra beat-wait needed, and none is available anyway while stopped
    (wait_for_next_beat needs the deck already playing to see beat edges).

    Ernest, 2026-07-16: "start from beginning... do an interesting intro
    with just the instrumental part... juggle... play with even the abrupt
    vinyl end... and play the cue again." Then: "after the abrupt end,
    don't pause that long, keep on the beat to play it again."
    """
    deck = int(event["deck"])
    other = 2 if deck == 1 else 1
    group, other_group = deck_group(deck), deck_group(other)
    track_id = event.get("track_id")
    cue_position = mixxx.get(group, "playposition")

    mixxx.set(group, "volume", 1.0)
    mixxx.set(group, "play", 1)

    if track_id:
        bpm = mixxx.get(group, "bpm") or 95.0
        period = 60.0 / max(60.0, min(200.0, bpm))
        load_deck(mixxx, other, track_id, cue_seconds=0.0, expected_bpm=bpm)
        mixxx.set(other_group, "volume", 1.0)
        mixxx.set(other_group, "play", 1)

        chops = max(2, int(event.get("juggle_chops", 6)))
        hold_beats = float(event.get("juggle_hold_beats", 1.0))
        print(f"  juggle_brake_intro: {chops} chops between deck {deck} and deck {other} "
              f"on {event.get('track')}")
        for i in range(chops):
            active = deck if i % 2 == 0 else other
            mixxx.set("[Master]", "crossfader", crossfader_target(active))
            time.sleep(hold_beats * period)

        mixxx.set("[Master]", "crossfader", crossfader_target(deck))
        mixxx.set(other_group, "play", 0)
    else:
        print("  juggle_brake_intro: no track_id on this event, skipping the juggle")
        mixxx.set("[Master]", "crossfader", crossfader_target(deck))

    # Shorter than perform_transition's brake_out (1.4s, tuned for a
    # mid-mix hand-off with room to breathe): this is a tease-and-replay,
    # so a snappier stop keeps the gap before Me&U resumes tight rather
    # than dragging out the deceleration. Ernest, 2026-07-16: "less of a
    # gap from the abrupt end... to playing Me&U again."
    brake_seconds = float(event.get("brake_seconds", 0.7))
    if rust_gesture("brake", "--deck", str(deck), "--seconds", str(brake_seconds), port=port):
        print(f"  brake ({brake_seconds:.1f}s) -> abrupt vinyl stop on deck {deck}")
    else:
        # Portable fallback when the clawdj binary is missing: quick fade +
        # stop, same time budget as the rust brake gesture above.
        fade_steps = 10
        for step in range(fade_steps, -1, -1):
            mixxx.set(group, "volume", step / fade_steps)
            time.sleep(brake_seconds / fade_steps)
        mixxx.set(group, "play", 0)
        print(f"  brake unavailable (no clawdj binary) -> plain stop on deck {deck}")

    mixxx.set(group, "rate", 0.0)
    mixxx.set(group, "pitch_adjust", 0.0)
    mixxx.set(group, "playposition", cue_position)
    _wait_for(
        mixxx, group, "playposition",
        lambda value: abs(value - cue_position) <= 0.002, 2.0,
    )
    mixxx.set(group, "volume", 1.0)
    mixxx.set(group, "play", 1)
    print("  cue replayed on the beat -- no dead pause before riding forward")


def perform_opener_effect(mixxx: MixxxControl, event: dict, *, port: int) -> None:
    """Tease the opener, echo/fade it out, rewind, and arm a clean first drop."""
    deck = int(event["deck"])
    group = deck_group(deck)
    style = str(event.get("style") or "echo_tease_drop")

    if style == "juggle_intro":
        perform_juggle_intro(mixxx, event)
        return
    if style == "juggle_brake_intro":
        perform_juggle_brake_intro(mixxx, event, port=port)
        return

    cue_position = mixxx.get(group, "playposition")
    mixxx.set("[Master]", "crossfader", crossfader_target(deck))
    mixxx.set(group, "volume", 1.0)
    mixxx.set(group, "play", 1)
    tease_beats = max(1, int(event.get("tease_beats", 4)))
    print(f"  {style}: teasing {event.get('track')} for {tease_beats} beats")
    wait_for_beats(port, group, tease_beats, timeout_s=15.0)
    if style == "echo_tease_drop" and echo_ready(mixxx):
        echo_out_exit(mixxx, deck)
    else:
        # Portable fallback when the reserved Echo slot is not loaded.
        for step in range(10, -1, -1):
            mixxx.set(group, "volume", step / 10.0)
            time.sleep(0.04)
    mixxx.set(group, "play", 0)
    mixxx.set(group, "rate", 0.0)
    mixxx.set(group, "pitch_adjust", 0.0)
    mixxx.set(group, "playposition", cue_position)
    _wait_for(
        mixxx,
        group,
        "playposition",
        lambda value: abs(value - cue_position) <= 0.002,
        2.0,
    )
    mixxx.set(group, "volume", 1.0)
    print("  opener rewound; clean drop armed")


def combo_failure_mode(value: str | None = None) -> str:
    """What a failed FX handoff does to the run: ``stop`` or ``continue``.

    ``stop`` is the rule everywhere this is not asked for: an audition, a test
    or any direct call must show a failed combo as a failure, not hide it
    behind a blend. Only the full-mix command asks for ``continue``, because a
    seven-hour stream should not end over one effect.
    """
    import os

    chosen = (value or os.environ.get("CLAWDJ_COMBO_FAILURE") or "stop").strip().lower()
    return chosen if chosen in {"continue", "stop"} else "stop"


def carry_on_after_failed_combo(
    mixxx: MixxxControl, event: dict, error: Exception, *, port: int, context: dict | None = None
) -> None:
    """Keep the set going when an FX handoff refuses or fails.

    The handoff is strict on purpose: it will not perform its effect on a late
    beat or with anything unverified, and it cleans up after itself. Until
    2026-12-23 that refusal also ended the whole run, so a combo could not be
    trusted inside a long set. The combo is still abandoned, never retried and
    never performed at a guessed time. Only the mix carries on:

    * nothing was touched yet (outgoing still playing, incoming still parked):
      an ordinary gentle synced blend, at least 16 counts;
    * the handoff had already stopped both decks: the incoming song starts
      from where it is parked, so the gap is as short as it can be.

    If this fails too, the original error is raised and the run stops as before.
    """
    from_deck, to_deck = int(event["from_deck"]), int(event["to_deck"])
    out_g, in_g = deck_group(from_deck), deck_group(to_deck)
    print(f"  WARNING: FX handoff not performed ({error}). Carrying on without the effect")
    try:
        out_playing = mixxx.get(out_g, "play") >= 0.5
        in_playing = mixxx.get(in_g, "play") >= 0.5
        if out_playing and not in_playing:
            saved = event.get("fx_combo_fallback")
            anchor = event.get("outgoing_phase_anchor")
            if isinstance(saved, dict) and saved.get("moves") and "fx_combo" not in saved:
                # The blend this transition was before the effect was added: the
                # same recipe, started on the beat it was planned for.
                plain = {k: v for k, v in saved.items() if k != "phase_anchor"}
                for key in ("op", "from_deck", "to_deck", "from_track", "to_track"):
                    plain.setdefault(key, event.get(key))
                plain["transition_beats"] = max(GENTLE_BLEND_BEATS, int(plain.get("transition_beats", GENTLE_BLEND_BEATS)))
                anchor = saved.get("phase_anchor")
                print(f"  its original {plain['transition_beats']}-count blend instead")
            else:
                plain = {k: v for k, v in event.items() if k not in ("fx_combo", "fx_combo_fallback")}
                plain.update(
                    technique="standard_blend",
                    moves=["sync", "crossfade"],
                    transition_beats=max(GENTLE_BLEND_BEATS, int(event.get("transition_beats", GENTLE_BLEND_BEATS))),
                )
                for key in ("backbeat_start", "incoming_bpm_target", "incoming_nudge_ms"):
                    plain.pop(key, None)
                print(f"  plain {plain['transition_beats']}-count blend instead")
            if isinstance(anchor, dict):
                # The handoff got ready some beats early. Wait for the planned beat, and judge
                # the start against it, so a late start is put back on its bar.
                context = {**(context or {}), "ride": {"phase_anchor": anchor, "guarded": True}}
                try:
                    wait_for_source_anchor(mixxx, {
                        "op": "play_body", "deck": from_deck, "source_clock_anchor": True, "phase_anchor": anchor,
                    })
                except Exception as late:
                    print(f"  (not waiting for the planned beat: {late})")
            perform_transition(mixxx, plain, port=port, context=context)
            return
        if in_playing:
            # The handoff got as far as starting the incoming song: let it run.
            mixxx.set("[Master]", "crossfader", crossfader_target(to_deck))
            mixxx.set(in_g, "mute", 0)
            mixxx.set(in_g, "volume", 1.0)
            if out_playing:
                mixxx.set(out_g, "play", 0)
            print(f"  deck {to_deck} is already playing; the mix continues on it")
            return
        for group in (out_g, in_g):
            mixxx.set(group, "mute", 0)
        mixxx.set(in_g, "volume", 1.0)
        mixxx.set("[Master]", "crossfader", crossfader_target(to_deck))
        mixxx.set(in_g, "play", 1)
        print(f"  both decks had been stopped; started deck {to_deck} so the mix continues")
    except Exception as second:
        print(f"  could not carry on after the failed handoff ({second}); stopping the run")
        raise error from second


# Flourishes that play out extra beats before the fade anchor: after one of
# these the planned anchor beat no longer says where the blend starts.
ANCHOR_SHIFTING_MOVES = frozenset({"stutter_fill", "censor_fill"})


def landing_cue(mixxx: MixxxControl, deck: int) -> dict | None:
    """The grid beat the incoming deck is meant to start on, read while it is parked.

    Uses the note `load_deck` left, as long as the deck still sits where it
    was parked. A deck that something else moved since then is judged from
    where it is now: its old cue no longer applies.
    """
    from hands import landing

    group = deck_group(deck)
    notes = getattr(mixxx, "parked_cues", None)
    note = notes.get(deck) if isinstance(notes, dict) else None
    try:
        if note and note.get("requested_seconds") is not None:
            now = landing.parked_cue(mixxx, group, note["requested_seconds"])
            if now and abs(now["actual_seconds"] - note["actual_seconds"]) <= 2 * CUE_PARK_TOLERANCE_S:
                return now
        return landing.parked_cue(mixxx, group, None)
    except Exception:
        return None


def check_landing(
    mixxx: MixxxControl,
    event: dict,
    *,
    from_deck: int,
    to_deck: int,
    cue: dict | None,
    ride: dict | None,
    anchor_time: float,
    sleep=time.sleep,
) -> dict | None:
    """Read back which beat the incoming deck came in on; repair it before the fade.

    Called after play, sync and any planned jump, while the crossfader is still
    fully on the outgoing side, so a repair jump is not heard. It reports and
    carries on whatever happens: a landing check must never stop a live mix.
    """
    from hands import landing

    try:
        chosen = landing.mode(event.get("landing"))
        if chosen == "off" or not cue:
            return None
        if cue.get("grid_beat_seconds") is None:
            print(f"  landing: deck {to_deck} not judged: its cue is not on a grid beat")
            return {"status": "off_grid", "cue": cue}
        moves = set(event.get("moves") or [])
        jump_beats = 1.0 if "snare_align" in moves else 0.0
        guarded = bool(ride and ride.get("guarded")) and not (ANCHOR_SHIFTING_MOVES & moves)
        planned = landing.anchor_seconds((ride or {}).get("phase_anchor"))
        if ANCHOR_SHIFTING_MOVES & moves:
            planned = None

        def read() -> dict | None:
            return landing.measure(
                mixxx,
                out_group=deck_group(from_deck),
                in_group=deck_group(to_deck),
                planned_anchor_seconds=planned,
                cue_grid_seconds=float(cue["grid_beat_seconds"]),
                jump_beats=jump_beats,
                nudge_ms=planned_nudge_ms(event),
                anchor_time=anchor_time,
                clock=time.perf_counter,  # the clock anchor_time was taken on
            )

        sleep(landing.SETTLE_S)
        measured = read()
        verdict = landing.judge(measured, guarded=guarded)
        repaired = None
        after = None
        if verdict["status"] == "slipped" and chosen == "fix":
            beats = landing.repair_beats(
                verdict, measured, incoming_beat_seconds=float(cue["beat_seconds"]), guarded=guarded
            )
            if beats:
                landing.jump(mixxx, deck_group(to_deck), beats, sleep=sleep)
                sleep(landing.SETTLE_S)
                after = read()
                repaired = landing.judge(after, guarded=guarded)["status"] == "on_plan"
        print(landing.describe(verdict, to_deck=to_deck, repaired=repaired))
        if cue.get("requested_seconds") is not None and abs(
            float(cue["actual_seconds"]) - float(cue["requested_seconds"])
        ) > 2 * CUE_PARK_TOLERANCE_S:
            print(
                f"    (it was parked at {cue['actual_seconds']:.3f}s, "
                f"not its cue {cue['requested_seconds']:.3f}s)"
            )
        return {
            "status": verdict["status"],
            "detail": verdict["detail"],
            "correction_beats": verdict["correction_beats"],
            "repaired": repaired,
            "guarded": guarded,
            "planned_jump_beats": jump_beats,
            "measured": measured,
            "after_repair": after,
            "cue": cue,
        }
    except Exception as error:
        print(f"  landing: deck {to_deck} not measured ({error})")
        return None


def perform_transition(mixxx: MixxxControl, event: dict, *, port: int, context: dict | None = None) -> None:
    """Execute one beat-anchored transition with continuous instrument curves.

    ``context`` carries what the runner knows about the ride before this blend
    (``ride``: its ``phase_anchor`` and whether the bar guard covered it), the
    transition ``number`` and an optional run ``log``. With it, the start is
    checked against the planned anchor before the fade (see ``check_landing``).
    Without it only the start itself is checked.
    """
    if "fx_combo" in event:
        from hands.fx_handoff import perform as perform_fx_handoff

        carry_on = combo_failure_mode((context or {}).get("combo_failure")) == "continue"
        try:
            return perform_fx_handoff(mixxx, event, port, keep_outgoing_on_refusal=carry_on)
        except Exception as error:
            if not carry_on:
                raise
            return carry_on_after_failed_combo(mixxx, event, error, port=port, context=context)
    from_deck = int(event["from_deck"])
    to_deck = int(event["to_deck"])
    beats = int(event.get("transition_beats", 16))
    moves = list(event.get("moves") or [])
    measured_start = backbeat_options(event)
    technique = event.get("technique", "standard_blend")
    if album_segue(event) is not None:
        perform_album_segue(mixxx, event)
        return
    if event.get("stem_layer") and (technique == "vocal_over_bed" or "vocal_over_bed" in moves):
        # A measured vocal-over-instrumental layer (brain.mix_stem_layers): performed
        # as on the Stems page, on the mix's own decks, with the bed left playing.
        from hands.stem_layer import run_layer_in_mix

        run_layer_in_mix(
            mixxx, event["stem_layer"], bed_deck=from_deck, vocal_deck=to_deck,
            bed_origin=event.get("_bed_grid_origin"),
            reserve_beats=float(event.get("stem_layer_reserve_beats") or 48),
        )
        print(f"  vocal-over-bed (measured layer); bed deck {from_deck} still live")
        return
    if is_gentle_blend(event) and beats < GENTLE_BLEND_BEATS:
        raise ValueError(f"{beats}-beat blend is too fast; blends take at least {GENTLE_BLEND_BEATS} counts")
    out_g, in_g = deck_group(from_deck), deck_group(to_deck)
    bpm = mixxx.get(out_g, "bpm")
    if bpm <= 0:
        raise RuntimeError(f"{out_g} reports no BPM")
    # A deliberate incoming_bpm_target (dj_notes play_bpm) sets a specific
    # bridge tempo below via set_bpm_target -- beatsync is a one-shot
    # resync to whatever the outgoing deck is actually playing at, and
    # firing it afterward silently overwrites that target back toward the
    # outgoing tempo. Found 2026-07-16: Tha Shiznit's play_bpm=103 bridge
    # was getting reverted this way, audible as "still sounds slow".
    sync = (
        "sync" in moves
        and technique != "half_time_or_cut"
        and event.get("incoming_bpm_target") is None
    )
    # When a play_bpm hold IS active, ordinary beatsync gets skipped
    # entirely (see above) -- which also means the incoming deck's PHASE
    # never gets locked to the outgoing deck's beat, only its tempo. Found
    # 2026-07-17: half of a mix's transitions using play_bpm holds meant
    # real beat-matching (kick-to-kick, not just tempo-to-tempo) was
    # missing on half the set -- a mix that used real sync almost
    # everywhere else (the West Coast set) beat-matched noticeably better.
    # Mixxx's beatsync_phase snaps phase WITHOUT touching tempo, so it can
    # run alongside a play_bpm hold instead of trading phase-lock away for
    # tempo-accuracy.
    phase_only_sync = (
        "sync" in moves
        and technique != "half_time_or_cut"
        and event.get("incoming_bpm_target") is not None
    )
    # Hard cuts are rare by design — only explicit hard_cut move or the
    # extreme-tempo half_time_or_cut technique (key_clash is now a blend).
    hard = technique in {"key_clash_cut", "half_time_or_cut"} or "hard_cut" in moves

    if event.get("incoming_bpm_target") is not None:
        set_bpm_target(mixxx, to_deck, float(event["incoming_bpm_target"]))

    # A pitch_adjust_semitones DJ note: hold this pitch (keylock on) for the
    # incoming track's whole life on the deck. load_deck resets it to 0 for
    # the next track, so nothing has to release it here.
    pitch_hold = event.get("incoming_pitch_semitones")
    if pitch_hold is not None:
        pitch_hold = float(pitch_hold)
        if abs(pitch_hold) > 2.0:
            raise ValueError(f"unsafe pitch hold {pitch_hold:+g}; plan limit is ±2 semitones")
        mixxx.set(in_g, "pitch_adjust", pitch_hold)
        print(f"  holding deck {to_deck} pitch at {pitch_hold:+g} st (DJ note)")

    key_shift = 0.0
    if "key_blend" in moves:
        key_shift = float(event.get("pitch_adjust_semitones") or 0.0)
        if abs(key_shift) > 2.0:
            raise ValueError(f"unsafe key-blend shift {key_shift:+g}; plan limit is ±2 semitones")
        if key_shift:
            mixxx.set(in_g, "pitch_adjust", key_shift)
            print(
                f"  key bridge {key_shift:+g} st"
                f" -> {event.get('pitch_adjust_target', 'compatible key')}"
            )

    # Slip fills on the outgoing deck right before the landing — Rust
    # gestures, beat-anchored internally. Position keeps advancing under
    # slip, so the transition anchor below still lands on grid.
    if "stutter_fill" in moves and rust_gesture(
            "stutter", "--deck", str(from_deck), "--rolls", "2", "--size", "0.5", port=port):
        print("  stutter fill (slip loop-roll)")
    elif "censor_fill" in moves and rust_gesture(
            "censor", "--deck", str(from_deck), "--beats", "2", port=port):
        print("  censor fill (slip reverse)")
        # The censor gesture waits one beat and reverses for two, and the anchor
        # below waits one more: three beats past the planned anchor. An odd count
        # puts the incoming snare on the outgoing kick. One more beat makes it a
        # whole bar, like the stutter fill (four edges, then the anchor).
        try:
            wait_for_next_beat(port, out_g)
        except TimeoutError:
            pass

    # Large tempo reset without an echo or platter gesture: progressively
    # remove the outgoing track's syncopated drums, then land the incoming
    # track clean on the next phrase. No attempt is made to overlap two
    # incompatible grids or stretch either song to the other's BPM.
    if "filter_drop_exit" in moves:
        sweep_beats = 2.0
        steps = 16
        beat_seconds = 60.0 / bpm
        for step in range(steps + 1):
            progress = smoothstep(step / steps)
            try:
                mixxx.set(filter_group(from_deck), "super1", 0.5 - 0.4 * progress)
            except Exception:
                pass
            time.sleep(sweep_beats * beat_seconds / steps)
        if not _wait_for_anchor_or_continue(
            mixxx, port=port, out_group=out_g, in_group=in_g, to_deck=to_deck
        ):
            return
        mixxx.set(in_g, "play", 1)
        mixxx.set("[Master]", "crossfader", crossfader_target(to_deck))
        mixxx.set(out_g, "play", 0)
        try:
            mixxx.set(filter_group(from_deck), "super1", 0.5)
        except Exception:
            pass
        print(f"  filtered phrase drop -> deck {to_deck} (native tempo)")
        return

    # Echo-out exit (docs/DJ_TRANSITIONS_PLAYBOOK.md #4): throw one beat
    # into a quantized delay, cut the dry deck on the beat, then leave the
    # post-fader tail alive under the incoming track. This is the gentle
    # large-gap exit, with no tempo bridging at all.
    if "echo_out_exit" in moves:
        if not _wait_for_anchor_or_continue(
            mixxx, port=port, out_group=out_g, in_group=in_g, to_deck=to_deck
        ):
            return
        if echo_ready(mixxx):
            # The incoming first beat lands with the fader pull; the effect
            # remains routed for four more beats before cleanup.
            echo_out_exit(mixxx, from_deck, to_deck=to_deck)
        else:
            # No Echo loaded: same fix applies to the plain-fade fallback
            # -- crossfade to the already-playing incoming deck instead of
            # a silent fade-then-switch.
            mixxx.set(deck_group(to_deck), "play", 1)
            start_cf = mixxx.get("[Master]", "crossfader")
            end_cf = crossfader_target(to_deck)
            for step in range(11):
                progress = step / 10.0
                mixxx.set(out_g, "volume", 1.0 - progress)
                mixxx.set("[Master]", "crossfader", start_cf + (end_cf - start_cf) * progress)
                time.sleep(0.05)
            mixxx.set(out_g, "play", 0)
            mixxx.set(out_g, "volume", 1.0)
        print(f"  echo-out exit -> deck {to_deck}")
        return

    # Platter exits: brake/spinback the outgoing deck to silence, THEN the
    # incoming track hits. The moment of quiet is the drama — use sparingly.
    if "brake_out" in moves or "spinback_out" in moves:
        gesture = ("spinback", "--deck", str(from_deck), "--seconds", "1.6") \
            if "spinback_out" in moves else ("brake", "--deck", str(from_deck), "--seconds", "1.4")
        if not _wait_for_anchor_or_continue(
            mixxx, port=port, out_group=out_g, in_group=in_g, to_deck=to_deck
        ):
            return
        if rust_gesture(*gesture, port=port):
            mixxx.set("[Master]", "crossfader", crossfader_target(to_deck))
            mixxx.set(deck_group(to_deck), "play", 1)
            print(f"  {gesture[0]} exit -> deck {to_deck}")
            return
        # No binary: fall through to the anchored hard cut below.

    if technique == "vocal_over_bed" or "vocal_over_bed" in moves:
        # Keep the outgoing instrumental bed. Bring the vocals-only deck in
        # at center xfader, hold the layer, then fade the vocal out. Mixxx
        # already has two decks — no extra Rust gesture required.
        if not _wait_for_anchor_or_continue(
            mixxx, port=port, out_group=out_g, in_group=in_g, to_deck=to_deck
        ):
            return
        mixxx.set(in_g, "volume", 1.0)
        mixxx.set(in_g, "play", 1)
        loop_beats = int(event.get("bed_loop_beats") or 0)
        if loop_beats in {1, 2, 4, 8, 16, 32}:
            mixxx.set(out_g, f"beatloop_{loop_beats}_activate", 1)
            print(f"  bed loop {loop_beats} beats on deck {from_deck}")
        # A full-mix bed still has its own singer: push its mids and highs
        # back under the acapella (Ernest, 2026-10-31). Instrumental-only beds
        # are left exactly as the approved Get Up / Outta Control layer.
        full_mix_bed = "bed_loop" in moves
        if full_mix_bed:
            mixxx.set(eq_group(from_deck), "parameter2", VOCAL_BED_FULL_MIX_MID)
            mixxx.set(eq_group(from_deck), "parameter3", VOCAL_BED_FULL_MIX_HIGH)
            print(f"  full-mix bed on deck {from_deck}: mids {VOCAL_BED_FULL_MIX_MID}, highs {VOCAL_BED_FULL_MIX_HIGH}")
        if sync:
            mixxx.set(in_g, "beatsync", 1)
        elif phase_only_sync:
            mixxx.set(in_g, "beatsync_phase", 1)
        start_cf = mixxx.get("[Master]", "crossfader")
        fade_s = max(0.5, beats * 60.0 / bpm)
        # gentle: open and close over up to GENTLE_BLEND_BEATS, steady ramps
        open_s = min(GENTLE_BLEND_BEATS * 60.0 / bpm, fade_s / 2)
        t0 = time.monotonic()
        while True:
            elapsed = time.monotonic() - t0
            if elapsed >= fade_s:
                break
            if elapsed <= open_s:
                progress = elapsed / open_s
                mixxx.set("[Master]", "crossfader", start_cf + (0.0 - start_cf) * progress)
            elif elapsed >= fade_s - open_s:
                progress = (elapsed - (fade_s - open_s)) / open_s
                mixxx.set(in_g, "volume", 1.0 - progress)
            time.sleep(0.02)
        mixxx.set(in_g, "volume", 0.0)
        mixxx.set("[Master]", "crossfader", crossfader_target(from_deck))
        mixxx.set(in_g, "play", 0)
        mixxx.set(in_g, "volume", 1.0)
        if loop_beats in {1, 2, 4, 8, 16, 32}:
            mixxx.set(out_g, "loop_enabled", 0)
        if full_mix_bed:
            mixxx.set(eq_group(from_deck), "parameter2", EQ_UNITY)
            mixxx.set(eq_group(from_deck), "parameter3", EQ_UNITY)
        print(f"  vocal-over-bed {beats} beats; bed deck {from_deck} still live")
        return

    print(f"  anchoring on {out_g} beat ({bpm:.2f} BPM)")
    looped_intro = "outgoing_intro_loop_8_bars" in moves
    # Only an ordinary synced start has a beat to be checked against: a measured
    # start verifies itself, and a cut or an intro loop is not a beat-locked blend.
    judge_landing = sync and measured_start is None and not hard and not looped_intro
    cue_for_landing = landing_cue(mixxx, to_deck) if judge_landing else None
    if not _wait_for_anchor_or_continue(
            mixxx, port=port, out_group=out_g, in_group=in_g, to_deck=to_deck
        ):
            return
    anchor_time = time.perf_counter()
    if looped_intro:
        duration = mixxx.get(out_g, "duration")
        loop_seconds = float(event["outgoing_loop_seconds"])
        if duration <= 0:
            raise RuntimeError(f"{out_g} reports no duration for intro-loop jump")
        # At Song A's chorus downbeat, jump back to its verified intro beat 1
        # and engage one 32-beat (8-bar) loop. Song B starts immediately on
        # its own verified beat 1 while that loop is active.
        mixxx.set(out_g, "playposition", max(0.0, min(1.0, loop_seconds / duration)))
        mixxx.set(out_g, "beatloop_32_activate", 1)
        print(
            f"  Song A intro loop armed at {loop_seconds:.3f}s "
            f"for {int(event.get('outgoing_loop_beats', 32))} beats"
        )
    if measured_start is not None:
        start_on_measured_backbeat(mixxx, event, outgoing_bpm=bpm)
        bpm = bpm / measured_start['outgoing']['grid_bpm'] * measured_start['outgoing']['real_bpm']
    else:
        mixxx.set(in_g, "play", 1)
    if sync and measured_start is None:
        mixxx.set(in_g, "beatsync", 1)
    elif phase_only_sync and measured_start is None:
        mixxx.set(in_g, "beatsync_phase", 1)
        print(f"  phase-locked deck {to_deck} to {out_g} beat (tempo held at play_bpm)")
    if "snare_align" in moves:
        # beatsync locks ticks; this flips kick-on-snare to snare-on-snare.
        # No wait is needed before the jump: 48 silent starts with waits of
        # 0 to 0.6 s all landed the same (2026-12-23). The 0.6 s pause added on
        # 2026-12-21 was treating a different fault, a song parked one beat
        # before its cue, which cancels this jump exactly. That is now caught
        # where it happens (cue_deck) and again by the landing check below.
        mixxx.set(in_g, "beatjump_1_forward", 1)
        print(f"  snare-align: jumped incoming deck {to_deck} 1 beat")
    if event.get("incoming_nudge_ms"):
        time.sleep(SEEK_SETTLE_S)  # let beatsync land before measuring the phase
        nudge_incoming(mixxx, to_deck, float(event["incoming_nudge_ms"]), from_deck=from_deck)
    if judge_landing:
        landed = check_landing(
            mixxx, event, from_deck=from_deck, to_deck=to_deck, cue=cue_for_landing,
            ride=(context or {}).get("ride"), anchor_time=anchor_time,
        )
        log = (context or {}).get("log")
        if log is not None and landed is not None:
            log.write({
                "kind": "landing",
                "transition": (context or {}).get("number"),
                "from": event.get("from_track"),
                "to": event.get("to_track"),
                "from_deck": from_deck,
                "to_deck": to_deck,
                **landed,
            })

    start_cf = mixxx.get("[Master]", "crossfader")
    end_cf = crossfader_target(to_deck)
    if hard:
        mixxx.set("[Master]", "crossfader", end_cf)
        mixxx.set(out_g, "play", 0)
        print(f"  on-beat cut -> deck {to_deck} ({'sync' if sync else 'native tempo'})")
        return

    fade_s = beats * 60.0 / bpm
    bass_swap = any(move in moves for move in ("eq_kill_out_low", "eq_dip_out_mid", "eq_kill_out_high"))
    # Ernest, 2026-07-14: hip-hop needs bass "front and center" -- do NOT
    # pre-kill the incoming deck's low end at progress=0. The old code did,
    # and for a long transition (e.g. 44 beats ≈ 28s) that left the incoming
    # track fully bassless for ~14s while it was actively growing more
    # prominent on the crossfader (audible on Runnin' Wit No Breaks). The
    # incoming deck now keeps its normal bass throughout; only the outgoing
    # deck's bass is killed, and only right at the handoff (progress>=0.5),
    # by which point it's fading out anyway.
    swapped = False
    # Ernest, 2026-10-18: "make the Babyface volume in the blend just slightly
    # softer". outgoing_level eases the outgoing channel fader down to that
    # level over the first quarter of the blend (a small, gentle ramp), and
    # it is restored once that deck has stopped.
    out_level = event.get("outgoing_level")
    out_level = None if out_level is None else min(1.0, max(0.5, float(out_level)))
    hold_fraction = center_hold_fraction(event)
    if hold_fraction:
        print(f"  both decks full at center for {hold_fraction * beats:g} of {beats} beats")
    t0 = time.monotonic()
    while True:
        progress = min(1.0, (time.monotonic() - t0) / fade_s)
        curve = smoothstep(progress)
        # the fader itself moves on a steady ramp (gentle); the filter keeps its ease
        mixxx.set("[Master]", "crossfader", held_fader_position(progress, start_cf, end_cf, hold_fraction))
        if out_level is not None:
            mixxx.set(out_g, "volume", 1.0 - (1.0 - out_level) * min(1.0, progress / 0.25))
        if bass_swap and progress >= 0.35:
            # GRADUAL bass handover, not an instant kill: ramp the outgoing
            # deck's low EQ from neutral to zero across the middle of the
            # fade (0.35-0.65 progress). An instant kill at the midpoint is
            # audible as a lurch -- the whole point of a bass swap is that
            # it's smooth (docs/DJ_TRANSITIONS_PLAYBOOK.md #2: "gradualness
            # IS the technique"). The incoming deck's bass stays untouched
            # per Ernest's 2026-07-14 note above.
            ramp = smoothstep(min(1.0, (progress - 0.35) / 0.3))
            mixxx.set(eq_group(from_deck), "parameter1", EQ_UNITY * (1.0 - ramp))
            if not swapped and progress >= 0.65:
                mixxx.set(eq_group(to_deck), "parameter1", EQ_UNITY)
                swapped = True
                print("  bass swap (gradual)")
        if "filter_sweep_out" in moves:
            try:
                mixxx.set(filter_group(from_deck), "super1", 0.5 - 0.4 * curve)
            except Exception:
                pass
        if key_shift and progress >= 0.5:
            # The outgoing deck masks the adjusted key during the first half
            # of the overlap. As it disappears, glide the incoming deck back
            # to native so there is no post-landing pitch jump.
            release = min(1.0, (progress - 0.5) / 0.5)
            mixxx.set(in_g, "pitch_adjust", key_shift * (1.0 - smoothstep(release)))
        if "optional_transformer_cuts" in moves and progress > 0.72:
            # Four restrained chops near the landing, still ending on target.
            phase = int((progress - 0.72) / 0.07)
            if phase < 4 and phase % 2 == 0:
                mixxx.set("[Master]", "crossfader", start_cf)
        if progress >= 1.0:
            break
        time.sleep(0.02)

    mixxx.set("[Master]", "crossfader", end_cf)
    if looped_intro:
        # Deactivate the outgoing loop before stopping/freeing that deck.
        try:
            mixxx.set(out_g, "reloop_toggle", 1)
        except Exception:
            pass
    if key_shift:
        mixxx.set(in_g, "pitch_adjust", 0.0)
    mixxx.set(out_g, "play", 0)
    if out_level is not None:
        mixxx.set(out_g, "volume", 1.0)
    if event.get("landing_seconds") is not None:
        duration = mixxx.get(in_g, "duration")
        actual_landing = mixxx.get(in_g, "playposition") * duration
        expected_landing = float(event["landing_seconds"])
        tolerance = float(event.get("landing_tolerance_seconds", 1.0))
        if abs(actual_landing - expected_landing) > tolerance:
            # A missed landing must not kill the whole live set (seen
            # 2026-07-19: a track whose beatgrid Mixxx re-analyzed into a
            # different tempo family made the pre-roll run short and the
            # old hard RuntimeError ended the night mid-mix, twice).
            # Recover instead: snap the deck to the intended landing --
            # one audible jump on ONE transition beats a dead stage.
            if duration > 0:
                mixxx.set(in_g, "playposition", expected_landing / duration)
            print(
                f"  WARNING: verse landing missed (expected "
                f"{expected_landing:.3f}s, Mixxx reported "
                f"{actual_landing:.3f}s) -- snapped to the intended landing "
                "and continuing; check this track's beatgrid/bpm data"
            )
        else:
            print(
                f"  verse landing verified at {actual_landing:.3f}s "
                f"(target {expected_landing:.3f}s)"
            )
    print(f"  {beats}-beat landing -> deck {to_deck}")


def start_recording(mixxx: MixxxControl, *, timeout_s: float = 5.0) -> bool:
    """Toggle Mixxx's [Recording],toggle_recording on. Returns True if this
    call is the one that started it (so the caller knows to stop it later —
    never touch a recording someone else already had running)."""
    if mixxx.get("[Recording]", "status") >= 1.0:
        print("  already recording (started outside this run) — leaving it alone")
        return False
    mixxx.set("[Recording]", "toggle_recording", 1)
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if mixxx.get("[Recording]", "status") >= 1.0:
            print("  recording started (WAV — see Mixxx Preferences > Recording for the directory; "
                  "convert to mp3 afterward with ffmpeg if you want one)")
            return True
        time.sleep(0.1)
    print("  WARNING: asked Mixxx to start recording but status never went high — "
          "check a recording directory is configured in Preferences > Recording")
    return False


def stop_recording(mixxx: MixxxControl, *, timeout_s: float = 5.0) -> None:
    mixxx.set("[Recording]", "toggle_recording", 1)
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if mixxx.get("[Recording]", "status") < 1.0:
            print("  recording stopped")
            return
        time.sleep(0.1)
    print("  WARNING: asked Mixxx to stop recording but status never went low — check Mixxx directly")


def _cue_event_for(events: list[dict], track_id: str) -> dict | None:
    """The last load that cued this track: a load/preload, or a handoff's then_load."""
    for event in reversed(events):
        if event.get("op") in ("load", "preload_after_transition"):
            if event.get("track_id") == track_id and not event.get("handoff_copy"):
                return event
        elif event.get("op") == "play_body":
            then_load = (event.get("handoff") or {}).get("then_load") or {}
            if then_load.get("track_id") == track_id:
                return then_load
    return None


def start_at_transition(events: list[dict], number: int) -> list[dict]:
    """Resume a long plan at transition `number` (1-based, the audition tool's numbering).

    The outgoing song of that transition plays from its usual cue on its usual
    deck, the other deck holds what it would hold by then, and every later
    event runs unchanged. A ride is counted from the end of the blend that
    brought the song in, so that blend's beats are added back: otherwise the
    song would fade out early, off its planned beat.
    """
    transitions = [i for i, event in enumerate(events) if event.get("op") == "transition"]
    if not 1 <= number <= len(transitions):
        raise ValueError(f"--start-at {number}: this plan has transitions 1-{len(transitions)}")
    if number == 1:
        return list(events)
    here, incoming = transitions[number - 1], transitions[number - 2]
    body_index = next(
        (i for i in range(incoming + 1, here) if events[i].get("op") == "play_body"), None
    )
    if body_index is None:
        raise ValueError(f"--start-at {number}: no ride before transition {number}")
    body = dict(events[body_index])
    blend = events[incoming]
    cue = _cue_event_for(events[:incoming], body["track_id"])
    if cue is None:
        raise ValueError(f"--start-at {number}: no cue for {body.get('track')}")
    previous_body = max(i for i in range(incoming) if events[i].get("op") == "play_body")
    other = next(
        (e for e in events[previous_body + 1:incoming] if e.get("op") == "preload_after_transition"),
        None,
    )

    blend_beats = int(blend.get("transition_beats", 16))
    if body.get("beats") is not None:
        body["beats"] = int(body["beats"]) + blend_beats
    if body.get("handoff"):
        handoff = dict(body["handoff"])
        handoff["after_beats"] = int(handoff.get("after_beats") or 0) + blend_beats
        body["handoff"] = handoff
    if body.get("skip_after_beats") is not None:
        body["skip_after_beats"] = int(body["skip_after_beats"]) + blend_beats

    deck = int(body["deck"])
    reset = next((e for e in events if e.get("op") == "reset_instrument"), {"op": "reset_instrument"})
    resumed = [
        dict(reset),
        {**{k: v for k, v in cue.items() if k != "op"}, "op": "load", "deck": deck},
    ]
    if other is not None:
        resumed.append({**other, "op": "load"})
    start = {"op": "start", "deck": deck, "detail": f"resume at transition {number}: {blend.get('to_track')}"}
    if blend.get("incoming_bpm_target") is not None:
        # The full mix holds this song at a bridge tempo from the blend on.
        start["bpm_target"] = blend["incoming_bpm_target"]
    resumed.append(start)
    resumed.append(body)
    resumed.extend(events[body_index + 1:])
    return resumed


def stop_failed_run(mixxx: MixxxControl) -> None:
    """Best-effort legacy failure stop on an independent, unsubscribed stream."""
    from hands.fx_handoff import cleanup_control
    errors = []
    try:
        with cleanup_control(mixxx) as cleanup:
            for deck in (1, 2):
                try:
                    cleanup.set(deck_group(deck), "play", 0)
                except Exception as error:
                    errors.append(str(error))
            try:
                stopped = all(cleanup.get(deck_group(d), "play") == 0 for d in (1, 2))
            except Exception as error:
                errors.append(str(error))
                stopped = False
            if stopped:
                neutralize_deck_effects(cleanup, (1, 2))
            else:
                errors.append("deck stops unverified")
    except Exception as error:
        errors.append(str(error))
    if errors:
        print("WARNING: failed-run cleanup incomplete; stop decks manually: " + "; ".join(errors), flush=True)


def run_plan(
    plan: dict, *, port: int, dry_run: bool, max_events: int | None, record: bool = False,
    source_map: dict | None = None, start_at: int | None = None, run_log=None,
    combo_failure: str | None = None,
) -> None:
    if start_at is not None and (plan.get("execution_mode") == "live_source_tracks" or plan.get("performance")):
        raise ValueError("--start-at works on generated mix plans, not explicit performances")
    if plan.get("execution_mode") == "live_source_tracks":
        from hands.performance_runner import run_performance

        run_performance(plan, port=port, dry_run=dry_run, max_events=max_events, record=record, source_map=source_map)
        return
    if plan.get('performance'):
        raise ValueError('Explicit performances require execution_mode=live_source_tracks; compile the plan again')
    if source_map is not None:
        raise ValueError('--source-map requires an explicit source performance plan')
    from hands.source_cutoffs import prepare_plan

    from hands.callout_overlay import validate_plan as validate_callout_plan
    validate_callout_plan(plan)
    from hands.fx_handoff import validate_events as validate_fx_handoffs
    try:
        validate_fx_handoffs(plan.get("events", []))
    except ValueError as error:
        # A long set must not be refused over an effect: say so and play those
        # transitions as blends. An audition or a direct call still refuses.
        if combo_failure_mode(combo_failure) == "stop":
            raise
        print(f"WARNING: FX handoffs are off for this run ({error}). Those transitions play as plain blends")
    plan = prepare_plan(plan, dry_run=dry_run)
    events = plan["events"]
    check_gentle_blends(events)
    check_no_abrupt_exits(events)
    for event in events:
        album_segue(event)  # a bad segue refuses the plan before anything plays
        cue_options(event)  # validate explicit tolerances before connecting/playing
        planned_nudge_ms(event)
        backbeat_options(event)
        source_clock_anchor(event)
        cue_options((event.get("handoff") or {}).get("then_load") or {})
    if start_at is not None:
        events = start_at_transition(events, start_at)
        print(f"starting at transition {start_at} ({len(events)} events left)")
    if max_events:
        events = events[:max_events]

    if dry_run:
        for i, event in enumerate(events, 1):
            op = event.get("op")
            print(f"{i:03d}  {op:24}  {json.dumps({k: v for k, v in event.items() if k != 'op'})[:140]}")
        print(f"dry-run: {len(events)} events (no Mixxx connection)")
        return

    expected_bpms = {
        track.get("track_id"): track.get("bpm")
        for track in (plan.get("tracks") or [])
        if track.get("track_id")
    }
    with MixxxControl(port=port, timeout_s=LOAD_TIMEOUT_S + 5) as mixxx:
        we_started_recording = False
        if record:
            print("starting recording…")
            we_started_recording = start_recording(mixxx)
        try:
            _run_events(
                mixxx, events, expected_bpms, port=port, run_log=run_log,
                first_transition=start_at or 1, combo_failure=combo_failure,
            )
        except Exception:
            # Any failed live event (including a callout) must not strand an
            # outgoing deck live without its runner. Legacy successful paths stay unchanged.
            stop_failed_run(mixxx)
            raise
        except KeyboardInterrupt:
            # Ctrl-C only kills this script -- Mixxx itself is a separate
            # process and keeps playing whatever was on the decks unless
            # told to stop. Stop both explicitly instead of leaving music
            # running with nothing driving it.
            print("\n\nstopped by user -- stopping both decks")
            stop_failed_run(mixxx)
        finally:
            if we_started_recording:
                print("\nstopping recording…")
                from hands.fx_handoff import cleanup_control
                with cleanup_control(mixxx) as cleanup:
                    stop_recording(cleanup)


def _run_events(
    mixxx: MixxxControl, events: list[dict], expected_bpms: dict, *, port: int,
    run_log=None, first_transition: int = 1, combo_failure: str | None = None,
) -> None:
    from hands.callout_overlay import validate_plan as validate_callout_plan
    validate_callout_plan({"events": events})
    from contextlib import ExitStack

    from hands.fx_handoff import session_for_events
    with ExitStack() as stack:
        try:
            stack.enter_context(session_for_events(mixxx, events, port))
        except Exception as error:
            # The effect unit could not be reserved (Mixxx state, the effect list,
            # a changed source). Only a run that carries on may start without it;
            # each handoff then falls back to its blend when its turn comes.
            if combo_failure_mode(combo_failure) == "stop" or not any("fx_combo" in e for e in events):
                raise
            print(f"WARNING: FX handoffs are off for this run ({error}). Those transitions play as plain blends")
        _run_events_impl(
            mixxx, events, expected_bpms, port=port, run_log=run_log, first_transition=first_transition,
            combo_failure=combo_failure,
        )


def _note_layer_bed(mixxx: MixxxControl, deck: int, track_id: str, beds: set, origins: dict) -> None:
    """Remember Mixxx's grid origin for a deck just loaded with a measured layer's bed.

    Read while the deck is stopped at its cue, where the position is exact; the
    layer then times the vocal off this deck's audio-callback beat phase.
    """
    if track_id not in beds:
        origins.pop(deck, None)
        return
    try:
        from hands.stem_layer import stopped_grid_origin

        origins[deck] = (track_id, stopped_grid_origin(mixxx, deck_group(deck)))
    except Exception:
        origins.pop(deck, None)


def _run_events_impl(
    mixxx: MixxxControl, events: list[dict], expected_bpms: dict, *, port: int,
    run_log=None, first_transition: int = 1, combo_failure: str | None = None,
) -> None:
    pending_preload: dict | None = None
    # The last ride on each deck, for the landing check of the blend out of it:
    # its planned fade anchor, and whether the runtime bar guard covered it.
    last_ride: dict[int, dict] = {}
    transition_number = int(first_transition) - 1
    layer_beds = {
        ((event.get("stem_layer") or {}).get("bed") or {}).get("track_id")
        for event in events if event.get("stem_layer")
    } - {None}
    layer_origins: dict[int, tuple[str, float | None]] = {}
    for i, event in enumerate(events, 1):
        op = event["op"]
        print(f"\n[{i}/{len(events)}] {op}")
        if op == "reset_instrument":
            reset_instrument(mixxx)
        elif op == "opener_effect":
            perform_opener_effect(mixxx, event, port=port)
        elif op == "recue":
            _, cue_label = cue_deck(
                mixxx,
                int(event["deck"]),
                cue_fraction=float(event.get("cue_fraction", 0.1)),
                cue_seconds=event.get("cue_seconds"),
                **cue_options(event),
            )
            remember_parked_cue(mixxx, int(event["deck"]), str(event.get("track_id") or ""), event.get("cue_seconds"))
            print(f"  deck {event['deck']} re-cued: {cue_label}")
        elif op == "load":
            load_deck(
                mixxx,
                event["deck"],
                event["track_id"],
                event.get("cue_fraction", 0.1),
                event.get("cue_seconds"),
                expected_bpms.get(event["track_id"]),
                **cue_options(event),
            )
            _note_layer_bed(mixxx, int(event["deck"]), event["track_id"], layer_beds, layer_origins)
        elif op == "start":
            deck = event["deck"]
            bpm_target = event.get("bpm_target")
            if bpm_target is not None:
                # Applied before play=1 so the deck is already at the target
                # rate for the very first sample, not audibly ramping/jumping
                # mid-playback.
                set_bpm_target(mixxx, deck, float(bpm_target))
            mixxx.set("[Master]", "crossfader", crossfader_target(deck))
            mixxx.set(deck_group(deck), "play", 1)
            print(f"  deck {deck} playing" + (
                f" (bumped to {float(bpm_target):.2f} BPM)" if bpm_target is not None else ""
            ))
        elif op == "play_body":
            last_ride[int(event["deck"])] = {"phase_anchor": event.get("phase_anchor"), "guarded": False}
            upcoming = next((e for e in events[i:] if e.get('op') == 'transition'), {})
            by_clock = ride_by_the_songs_clock(mixxx, event, next_transition_beats=int(upcoming.get("transition_beats", 16)))
            if by_clock:
                ensure_deck_playing(mixxx, int(event["deck"]))
                print(f"  riding {event.get('track')} to its planned beat")
                last_ride[int(event["deck"])]["guarded"] = ride_to_source_anchor(
                    mixxx, by_clock, port=port, ready_beats=HAND_OVER_BEATS, carry_on=True,
                )
                continue
            if event.get('source_clock_anchor'):
                # Preparation is not the fade: an FX handoff gets time for its last
                # checks, then waits on the SAME anchor.
                before_combo = 'fx_combo' in upcoming and upcoming.get('from_deck') == event.get('deck')
                hand_over = source_clock_ready_beats(event)
                on_anchor = ride_to_source_anchor(
                    mixxx, event, port=port, ready_beats=COMBO_READY_BEATS if before_combo else (hand_over or .35),
                    carry_on=combo_failure_mode(combo_failure) == "continue",
                )
                # A ride that hands over to an ordinary blend vouches for its anchor
                # as a counted ride under the bar guard does.
                last_ride[int(event["deck"])]["guarded"] = bool(hand_over and on_anchor and not before_combo)
                continue
            beats = event.get("beats")
            seconds = float(event.get("seconds", 30))
            ensure_deck_playing(mixxx, int(event["deck"]))
            if beats is not None:
                next_transition_beats = 0
                for future in events[i:]:
                    if future.get("op") == "transition":
                        next_transition_beats = int(future.get("transition_beats", 16))
                        break
                requested_beats = int(beats)
                skip_beats = int(event.get("skip_beats") or 0)
                if not event.get("handoff"):
                    # A handoff continues on the copy deck; it is clamped there.
                    beats = _safe_body_beats(
                        mixxx,
                        int(event["deck"]),
                        requested_beats,
                        next_transition_beats=next_transition_beats,
                        skip_beats=skip_beats,
                    )
                if beats < requested_beats:
                    extra = (
                        f" and a {skip_beats}-beat skip"
                        if skip_beats > 0
                        else ""
                    )
                    print(
                        f"  WARNING: shortening body {requested_beats} -> {beats} beats "
                        f"to reserve the next {next_transition_beats}-beat transition"
                        f"{extra} before end-of-track"
                    )
                print(f"  riding {event.get('track')} for {beats} live beats")
            else:
                print(f"  riding {event.get('track')} for {seconds:.0f}s")
            print(f"  hints: {event.get('instrument_hints')}")
            if beats is not None:
                ramp_beats = min(int(beats), int(event.get("tempo_ramp_beats") or 0))
                steady_beats = int(beats) - ramp_beats
                phase_anchor = event.get("phase_anchor")
                if phase_anchor is not None:
                    phase_anchor = dict(phase_anchor)
                    # wait_for_beats guards the parity immediately after its
                    # own count.  A following tempo ramp advances the track by
                    # ramp_beats more grid beats before the transition's next
                    # edge, so ask the steady counter for the complementary
                    # parity here.
                    phase_anchor["target_beat_parity"] = (
                        int(phase_anchor["target_beat_parity"]) - ramp_beats
                    ) % 2
                    if "target_beat_mod4" in phase_anchor:
                        phase_anchor["target_beat_mod4"] = (
                            int(phase_anchor["target_beat_mod4"]) - ramp_beats
                        ) % 4
                # timeout scales with the ride: full verses (verse tour) can outlast
                # the old fixed 90s at slower tempos
                ramp_deck = int(event["deck"])
                handoff = event.get("handoff")
                if steady_beats and handoff:
                    group = deck_group(int(event["deck"]))
                    after = int(handoff.get("after_beats") or 0)
                    blend = float(handoff.get("blend_beats") or 0)
                    copy_deck = int(handoff["to_deck"])
                    if after > 0:
                        wait_for_beats(
                            port,
                            group,
                            after,
                            timeout_s=max(90.0, after * 1.5),
                            phase_anchor=phase_anchor,
                            trust_ride_beats=bool(event.get("trust_ride_beats")),
                        )
                    perform_same_song_handoff(mixxx, int(event["deck"]), copy_deck, blend)
                    print(
                        f"  skipped {handoff.get('skip_from_seconds')}s -> "
                        f"{handoff.get('skip_to_seconds')}s on a second copy"
                    )
                    nxt = handoff.get("then_load")
                    if nxt:
                        load_deck(
                            mixxx,
                            int(event["deck"]),
                            nxt["track_id"],
                            nxt.get("cue_fraction", 0.1),
                            nxt.get("cue_seconds"),
                            expected_bpms.get(nxt["track_id"]),
                            **cue_options(nxt),
                        )
                    remaining = max(0, steady_beats - after - int(round(blend)))
                    remaining = _safe_body_beats(
                        mixxx, copy_deck, remaining, next_transition_beats=next_transition_beats
                    )
                    if remaining:
                        wait_for_beats(
                            port,
                            deck_group(copy_deck),
                            remaining,
                            timeout_s=max(90.0, remaining * 1.5),
                            trust_ride_beats=bool(event.get("trust_ride_beats")),
                        )
                    ramp_deck = copy_deck
                    last_ride[copy_deck] = {"phase_anchor": event.get("phase_anchor"), "guarded": False}
                elif steady_beats:
                    skip_after = int(event.get("skip_after_beats") or 0)
                    skip_beats = int(event.get("skip_beats") or 0)
                    group = deck_group(int(event["deck"]))
                    if skip_beats > 0 and 0 <= skip_after < steady_beats:
                        if skip_after > 0:
                            wait_for_beats(
                                port,
                                group,
                                skip_after,
                                timeout_s=max(90.0, skip_after * 1.5),
                                phase_anchor=phase_anchor,
                                trust_ride_beats=bool(event.get("trust_ride_beats")),
                            )
                        mixxx.set(group, "beatjump_size", float(skip_beats))
                        mixxx.set(group, "beatjump_forward", 1)
                        print(
                            f"  skip {skip_beats} beats "
                            f"({event.get('skip_from_seconds')}s -> "
                            f"{event.get('skip_to_seconds')}s)"
                        )
                        remaining = steady_beats - skip_after
                        # The jump already consumed skip_beats of audio. Re-read
                        # live remaining so a tight file cannot ride off the end.
                        remaining = _safe_body_beats(
                            mixxx,
                            int(event["deck"]),
                            remaining,
                            next_transition_beats=next_transition_beats,
                        )
                        planned_remaining = steady_beats - skip_after
                        if remaining < planned_remaining:
                            print(
                                f"  WARNING: shortening remaining ride after skip "
                                f"{planned_remaining} -> {remaining} beats "
                                f"to reserve the next {next_transition_beats}-beat "
                                "transition before end-of-track"
                            )
                        if remaining:
                            wait_for_beats(
                                port,
                                group,
                                remaining,
                                timeout_s=max(90.0, remaining * 1.5),
                                trust_ride_beats=bool(event.get("trust_ride_beats")),
                            )
                    else:
                        wait_for_beats(
                            port,
                            group,
                            steady_beats,
                            timeout_s=max(90.0, steady_beats * 1.5),
                            phase_anchor=phase_anchor,
                            trust_ride_beats=bool(event.get("trust_ride_beats")),
                        )
                        # A plain ride under the bar guard: its planned anchor
                        # is where the blend should start, give or take whole bars.
                        last_ride[int(event["deck"])]["guarded"] = bool(
                            phase_anchor is not None
                            and "target_beat_mod4" in phase_anchor
                            and not event.get("trust_ride_beats")
                            and not ramp_beats
                        )
                if ramp_beats:
                    ramp_bpm_target(
                        mixxx,
                        ramp_deck,
                        native_bpm=float(event["native_bpm"]),
                        target_bpm=float(event["exit_bpm_target"]),
                        beats=ramp_beats,
                    )
            else:
                time.sleep(seconds)
        elif op == "callout_overlay":
            from hands.callout_overlay import perform as perform_callout_overlay
            perform_callout_overlay(mixxx, event)
        elif op == "preload_after_transition":
            pending_preload = event
        elif op == "transition":
            from_deck = int(event["from_deck"])
            to_deck = int(event["to_deck"])
            beats = int(event.get("transition_beats", 16))
            moves = list(event.get("moves") or [])
            print(f"  {event.get('technique')}: {event.get('from_track')} → {event.get('to_track')}")
            print(f"  moves: {moves}")
            print(f"  notes: {event.get('notes')}")
            # Ensure incoming is loaded (may already be)
            preview_moves = {
                "optional_loop_roll_out",
                "rate_nudge_in",
                "eq_boost_in_mid",
                "filter_open_in",
            }
            apply_moves(mixxx, from_deck, to_deck, [move for move in moves if move in preview_moves])
            if event.get("stem_layer"):
                noted = layer_origins.get(from_deck)
                if noted and noted[0] == event["stem_layer"]["bed"].get("track_id") and noted[1] is not None:
                    event = {**event, "_bed_grid_origin": noted[1]}
            transition_number += 1
            perform_transition(
                mixxx, event, port=port,
                context={"ride": last_ride.get(from_deck), "number": transition_number, "log": run_log,
                         "combo_failure": combo_failure},
            )
            # restore EQ/filter after land
            apply_moves(mixxx, from_deck, to_deck, ["eq_restore", "filter_reset"])
            bed_still_live = bool(
                event.get("keep_outgoing_live")
                or event.get("technique") == "vocal_over_bed"
            )
            if bed_still_live:
                # Vocal deck is done. Tempo settle belongs on the bed, which
                # never left play and is already at its ride rate.
                pass
            elif event.get("incoming_bpm_target") is not None:
                print(
                    f"  holding deck {to_deck} at bridge tempo "
                    f"{float(event['incoming_bpm_target']):.2f} BPM"
                )
            elif event.get("keep_blend_tempo"):
                print(
                    f"  holding deck {to_deck} at blend tempo "
                    "(keep_blend_tempo; not settling to native)"
                )
            else:
                settle_rate(
                    mixxx,
                    to_deck,
                    settle_bpm=event.get("incoming_settle_bpm"),
                    native_bpm=event.get("incoming_native_bpm"),
                )
            freed_deck = to_deck if bed_still_live else from_deck
            if pending_preload and pending_preload.get("deck") == freed_deck:
                print(f"  preload next into freed deck {freed_deck}")
                load_deck(
                    mixxx,
                    freed_deck,
                    pending_preload["track_id"],
                    pending_preload.get("cue_fraction", 0.1),
                    pending_preload.get("cue_seconds"),
                    expected_bpms.get(pending_preload["track_id"]),
                    **cue_options(pending_preload),
                )
                _note_layer_bed(mixxx, freed_deck, pending_preload["track_id"], layer_beds, layer_origins)
                pending_preload = None
        elif op == "finale":
            beats = event.get("beats")
            seconds = float(event.get("seconds", 30))
            if event.get("play_to_end"):
                deck = int(event["deck"])
                group = deck_group(deck)
                print(f"  finale {event.get('track')} (play to end)")
                ensure_deck_playing(mixxx, deck)
                deadline = time.monotonic() + seconds + 30.0
                while time.monotonic() < deadline:
                    if mixxx.get(group, "play") < 0.5 or mixxx.get(group, "playposition") >= 0.999:
                        break
                    time.sleep(0.25)
            elif beats:
                print(f"  finale {event.get('track')} ({beats} beats)")
                ensure_deck_playing(mixxx, int(event["deck"]))
                # timeout scales with the ride: full verses (verse tour) can outlast
                # the old fixed 90s at slower tempos
                wait_for_beats(port, deck_group(int(event["deck"])), int(beats),
                               timeout_s=max(90.0, int(beats) * 1.5))
            else:
                print(f"  finale {event.get('track')} ({seconds:.0f}s)")
                time.sleep(seconds)
        elif op == "stop_all":
            for deck in (1, 2):
                mixxx.set(deck_group(deck), "play", 0)
            print("  stopped")
        else:
            print(f"  (skip unknown op {op})")
    print("\nmix plan complete")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--plan",
        default=None,
        help=(
            "built mix plan: slug (nastribute), plan directory "
            "(brain/data/plans/nastribute), or mix_plan.json path. "
            "Defaults to the active named plan selected in the GUI"
        ),
    )
    parser.add_argument(
        "--port", type=int, default=None,
        help="explicit override; otherwise use plan metadata, then validated discovery",
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--source-map", help="JSON mapping source identities to original audio paths on this machine")
    parser.add_argument("--max-events", type=int, default=None, help="execute only the first N events")
    parser.add_argument(
        "--start-at", type=int, default=None, metavar="N",
        help="resume at transition N (audition numbering): its outgoing song plays from its cue, "
             "then the plan continues",
    )
    parser.add_argument(
        "--record", action="store_true",
        help="record the set via Mixxx's own recorder (WAV by default — this build has no mp3 "
             "encoder; convert afterward with ffmpeg, or rebuild Mixxx with -DFFMPEG=ON for "
             "native mp3). Starts/stops automatically around the plan; never touches a recording "
             "that was already running.",
    )
    parser.add_argument(
        "--combo-failure", choices=("continue", "stop"), default=None,
        help="when an FX handoff refuses or fails in this full run: continue (default) with a "
             "plain blend, or stop the run as before 2026-12-23. An audition always stops.",
    )
    parser.add_argument(
        "--landing", choices=("fix", "check", "off"), default=None,
        help="after each synced start, read back which beat the incoming deck came in on. "
             "fix (default): jump it back onto the planned beat before the fade. "
             "check: report only. off: do not read. Also set by CLAWDJ_LANDING.",
    )
    args = parser.parse_args()
    if args.landing:
        import os

        os.environ["CLAWDJ_LANDING"] = args.landing
    plan_path = resolve_plan_argument(args.plan)
    plan = load_executable_plan(plan_path)
    if args.dry_run:
        port = args.port or DEFAULT_PORT
    else:
        from hands.mixxx_control import discover_mixxx_control_port, plan_control_port

        preserved = plan_control_port(plan)
        port = discover_mixxx_control_port(
            preferred=preserved or DEFAULT_PORT,
            explicit=args.port,
        )
    print(f"using plan artifact: {plan_path}")
    options = {}
    if args.source_map:
        options['source_map'] = json.loads(Path(args.source_map).read_text())
    if not args.dry_run:
        from hands.run_log import open_run_log

        options['run_log'] = open_run_log(plan)
        # A whole mix carries on past a failed combo; anything shorter stops on it.
        options['combo_failure'] = args.combo_failure or "continue"
    try:
        run_plan(
            plan, port=port, dry_run=args.dry_run, max_events=args.max_events, record=args.record,
            start_at=args.start_at, **options,
        )
    except CueVerificationError as error:
        raise SystemExit(f'[mix] stopped safely: {error}') from None


if __name__ == "__main__":
    main()
