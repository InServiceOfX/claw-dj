"""Measured vocal-over-instrumental layers inside a built mix plan.

The Stems page plays one vocal over one instrumental from a measured plan
(brain.stem_layer_plan): the acapella's snare timing comes from its full mix,
the instrumental's tempo is ridden beat by beat, and the vocal sits at a
chosen level. A mix plan's `vocal_over_bed` transition used to do less: a
plain Mixxx beatsync of an acapella that has no drums to sync by.

`attach` gives each such transition in a built plan the same measured layer.
It plans the pair with `plan_layer`, stores the result on the transition as
`stem_layer`, and shortens the instrumental's ride before it so the vocal
comes in a few bars after the blend into the instrumental. hands.run_mix_plan
then performs the layer with hands.stem_layer.run_layer_in_mix on the mix's
own two decks, and the instrumental plays on into the next blend.

Choices for one pair live in the vocal's DJ note (all optional):

    layer_level_db=-4        the vocal against the instrumental, in dB
    layer_tempo=match_vocal | match_instrumental | compromise
    layer_alone_bars=8       bars of instrumental alone before the vocal
    layer_count_shift=2      A/B count 1 by a whole snare cycle (even)
    layer_vocal_from=20.5    start of the part of the vocal to use (seconds)
    layer_vocal_to=95        end of that part

A pair that cannot be measured (a file is not on this machine, a full-mix
bed that is looped, an unreadable backbeat) keeps the older beatsync layer;
the reason is recorded in the plan's `stem_layers` list. Nothing is rendered
and Mixxx is not touched here.
"""
from __future__ import annotations

import math
import os
import re
from typing import Any, Callable

DEFAULT_ALONE_BARS = 8
BODY_GRID_BEATS = 4            # the instrumental's own ride before the layer takes over
RESERVE_EXTRA_BEATS = 16       # instrumental kept past the next blend, in its own beats
_NUMBER = r"([+-]?\d+(?:\.\d+)?)"
_TEMPO = re.compile(r"\blayer_tempo\s*=\s*(match_vocal|match_instrumental|compromise)\b", re.I)


def layer_options(note: str) -> dict[str, Any]:
    """The pair's choices from the vocal's DJ note; a missing one is None."""
    note = note or ""

    def number(key: str) -> float | None:
        match = re.search(rf"\b{key}\s*=\s*{_NUMBER}", note, re.I)
        return float(match.group(1)) if match else None

    tempo = _TEMPO.search(note)
    alone = number("layer_alone_bars")
    shift = number("layer_count_shift")
    return {
        "vocal_level_db": number("layer_level_db"),
        "tempo_mode": tempo.group(1).lower() if tempo else None,
        "alone_bars": int(alone) if alone is not None else None,
        "count_shift_beats": int(shift) if shift is not None else None,
        "vocal_from_seconds": number("layer_vocal_from"),
        "vocal_to_seconds": number("layer_vocal_to"),
    }


def _is_layer(event: dict) -> bool:
    return event.get("op") == "transition" and (
        event.get("technique") == "vocal_over_bed" or "vocal_over_bed" in (event.get("moves") or []))


def _cue_before(events: list[dict], index: int, track_id: str) -> float:
    for event in reversed(events[:index]):
        if event.get("op") in ("load", "preload_after_transition") and event.get("track_id") == track_id:
            return float(event.get("cue_seconds") or 0.0)
    return 0.0


def _blend_seconds(events: list[dict], index: int, bpm_by_label: dict[str, float]) -> float:
    """How long the blend into the instrumental takes, 0 when the mix opens with it."""
    for event in reversed(events[:index]):
        if event.get("op") != "transition":
            continue
        if _is_layer(event):          # another vocal already rode this instrumental
            return 0.0
        bpm = bpm_by_label.get(str(event.get("from_track") or "")) or 0.0
        if bpm <= 0:
            return 0.0
        return float(event.get("transition_beats") or 0) * 60.0 / bpm
    return 0.0


def _body_before(events: list[dict], index: int, bed_id: str) -> dict | None:
    for event in reversed(events[:index]):
        if event.get("op") == "transition":
            return None
        if event.get("op") == "play_body" and event.get("track_id") == bed_id:
            return event
    return None


def attach(plan: dict, notes: dict[str, str] | None = None, *,
           plan_layer: Callable[..., dict] | None = None,
           exists: Callable[[str], bool] = os.path.exists) -> list[dict[str, Any]]:
    """Plan every vocal_over_bed pair as a measured layer; returns the `stem_layers` summary."""
    events = plan.get("events") or []
    layers = [index for index, event in enumerate(events) if _is_layer(event)]
    if not layers:
        plan.pop("stem_layers", None)
        return []
    notes = notes or {}
    tracks = {str(row.get("track_id") or ""): row for row in plan.get("tracks") or []}
    bpm_by_label = {f"{row.get('artist', '')} — {row.get('title')}": float(row.get("bpm") or 0.0)
                    for row in tracks.values()}
    segments = {(segment.get("from_track_id"), segment.get("to_track_id")): segment
                for segment in plan.get("segments") or []}
    summary: list[dict[str, Any]] = []
    for index in layers:
        event = events[index]
        vocal_id, bed_id = str(event.get("vocal_track_id") or ""), str(event.get("bed_track_id") or "")
        row = {"vocal": event.get("to_track"), "instrumental": event.get("from_track"), "measured": False}
        summary.append(row)
        if "bed_loop" in (event.get("moves") or []):
            row["reason"] = "the bed is a looped part of a full song; that layer keeps its beatsync"
            continue
        if not vocal_id or not bed_id or not (exists(vocal_id) and exists(bed_id)):
            row["reason"] = "a file of this pair is not on this machine; the layer keeps its beatsync"
            continue
        note = notes.get(vocal_id) or str((tracks.get(vocal_id) or {}).get("dj_notes") or "")
        options = layer_options(note)
        alone_bars = max(1, options["alone_bars"] or DEFAULT_ALONE_BARS)
        cue = _cue_before(events, index, bed_id)
        body = _body_before(events, index, bed_id)
        bed_grid_bpm = float((tracks.get(bed_id) or {}).get("bpm") or 0.0)
        body_seconds = BODY_GRID_BEATS * 60.0 / bed_grid_bpm if body is not None and bed_grid_bpm > 0 else 0.0
        alone_from = cue + _blend_seconds(events, index, bpm_by_label) + body_seconds
        if plan_layer is None:
            from brain.stem_layer_plan import plan_layer as plan_layer_
        else:
            plan_layer_ = plan_layer
        try:
            layer = plan_layer_(
                vocal_id, bed_id,
                bed_cue_seconds=round(alone_from, 3),
                lead_bars=alone_bars,
                vocal_from_seconds=options["vocal_from_seconds"] or 0.0,
                vocal_to_seconds=options["vocal_to_seconds"],
                count_shift_beats=options["count_shift_beats"] or 0,
                vocal_level_db=options["vocal_level_db"],
                tempo_mode=options["tempo_mode"] or "match_vocal",
                ending="play_out",
            )
        except (ValueError, OSError) as error:        # LayerPlanError is a ValueError
            row["reason"] = f"{error}; the layer keeps its beatsync"
            continue
        layer["in_mix"] = {"bed_mix_cue_seconds": cue, "alone_from_seconds": round(alone_from, 3),
                           "alone_bars": alone_bars}
        bed_beats = layer["bed"]["beat_map"]["beats"]
        vocal_beats = float(layer["vocal"]["end_index"]) - float(layer["vocal"]["anchor_index"])
        layer_end_index = float(layer["bed"]["entry_index"]) + vocal_beats
        nxt = next((e for e in events[index + 1:] if e.get("op") == "transition"), None)
        next_seconds = 0.0
        if nxt is not None:
            # the blend out of the instrumental, counted on its own Mixxx grid
            next_seconds = float(nxt.get("transition_beats") or 0) * 60.0 / bed_grid_bpm if bed_grid_bpm > 0 else 0.0
        bed_bpm = float(layer["bed"]["bpm"])
        reserve = math.ceil(next_seconds * bed_bpm / 60.0) + RESERVE_EXTRA_BEATS
        short_by = layer_end_index + reserve - (len(bed_beats) - 1)
        if short_by > 0:
            layer.setdefault("warnings", []).append(
                f"the instrumental ends about {short_by:.0f} beats before the vocal and the next blend are done: "
                "the vocal fades early there; a longer instrumental, or layer_vocal_to=, avoids it")
        if body is not None:
            # The instrumental rides only a bar by itself; the layer then holds it
            # for `alone_bars` before the vocal and for the vocal's whole length.
            body["beats"] = BODY_GRID_BEATS
            body["seconds"] = round(body_seconds, 2)
            body.pop("phase_anchor", None)
            body["stem_layer_lead"] = True
            if layer["alignment"]["backbeat"] == "measured":
                # The plan sheet reads this seam's backbeat from the ride before it.
                body["backbeat"] = {
                    "status": "matched",
                    "reason": "measured layer: the vocal's snare timing comes from its full mix; count 1 is guessed "
                              "(layer_count_shift=2 or -2 in the vocal's note moves it a whole snare cycle)",
                }
        event["stem_layer"] = layer
        event["stem_layer_reserve_beats"] = reserve
        # Counted like every other event, on the instrumental's Mixxx grid (which can be
        # double-time), from where the instrumental is alone to the end of the vocal: an
        # audition of the next seam finds the instrumental's place from it.
        end_at = min(int(layer_end_index), len(bed_beats) - 1)
        layer_seconds_on_bed = max(0.0, float(bed_beats[end_at]) - alone_from)
        grid_beats = layer_seconds_on_bed * bed_grid_bpm / 60.0 if bed_grid_bpm > 0 else vocal_beats
        event["transition_beats"] = max(16, int(round(grid_beats / 4.0)) * 4)
        event["moves"] = [*[move for move in event.get("moves") or [] if move != "stem_layer"], "stem_layer"]
        for key in ("pitch_adjust_semitones", "pitch_adjust_target", "pitch_adjust_compatibility"):
            event.pop(key, None)      # the measured layer holds each record's own pitch
        level = layer.get("resolved_vocal_level_db")
        event["notes"] = (
            "Measured vocal-over-instrumental layer, played as on the Stems page: the vocal starts off the "
            f"instrumental's clock about {alone_bars} bars after the instrumental is alone, the instrumental's "
            f"tempo is ridden beat by beat under it ({layer.get('tempo_mode')}, {layer.get('playback_bpm')} BPM, "
            f"vocal {level:+.1f} dB against the instrumental), and the instrumental plays on afterwards."
        )
        row.update(
            measured=True,
            tempo_mode=layer.get("tempo_mode"), playback_bpm=layer.get("playback_bpm"),
            vocal_tempo_movement_percent=layer.get("vocal_tempo_movement_percent"),
            bed_tempo_movement_percent=layer.get("bed_tempo_movement_percent"),
            vocal_level_db=level, vocal_level_source=layer.get("vocal_level_source"),
            backbeat=layer["alignment"]["backbeat"], count1=layer["alignment"]["count1"],
            alone_bars=alone_bars,
            vocal_enters_at_instrumental_seconds=layer["bed"]["entry_seconds"],
            layer_seconds=round(float(layer["layer_seconds"]) / float(layer["tempo"].get("vocal_rate") or 1.0), 1),
            warnings=list(layer.get("warnings") or []),
        )
        segment = segments.get((bed_id, vocal_id))
        if segment is not None:
            segment["beats"] = event["transition_beats"]
            segment["stem_layer"] = {key: row[key] for key in (
                "tempo_mode", "playback_bpm", "vocal_level_db", "backbeat", "alone_bars", "layer_seconds")}
            for key in ("pitch_adjust_semitones", "pitch_adjust_target"):
                segment.pop(key, None)
    plan["stem_layers"] = summary
    return summary
