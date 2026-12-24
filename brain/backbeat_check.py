"""Check every blend of a built mix: do the snares land together as it will play?

A built ``mix_plan.json`` fixes, for each blend, the outgoing beat it starts on,
the incoming cue beat and whether the incoming deck jumps one beat. This tool
measures each blend at exactly those beats with two independent reads and says
which blends are confirmed together, which are confirmed one beat apart, and
which nobody can call.

    uv run python -m brain.backbeat_check --plan hip-hop-anthology-vol-01
    uv run python -m brain.backbeat_check --plan hip-hop-anthology-vol-01 --write

The reads:

* the planner's own drum read of the two blend windows (``brain.onset_analysis``);
* the snare lattice from Beat This! frames (``brain.snare_lattice``), when
  ``brain.downbeat_frames`` has measured both songs.

``--write`` changes one thing only: the one-beat jump (``snare_align``) on
blends that BOTH reads call one beat apart. It never touches a blend Ernest
locked by ear, a measured start, or a blend only one read can call. The plan
file is copied beside itself first. It works on the built artifact, so a plan
that must not be rebuilt (hand-edited exits, approved timings) keeps
everything else exactly as it is.

Why a separate tool: the jump is right only for one exact start beat and cue.
It cannot be copied between plans or kept after a reorder, and the check has
to be made on the plan as it will actually run.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

from brain import downbeat_frames, snare_lattice
from brain.onset_analysis import (
    BLEND_WINDOW_GATE,
    BLEND_WINDOW_LEAD_BEATS,
    SNARE_CONFIDENCE_GATE,
    double_time_side,
    prefer_blend_window,
)

# A grid this fast on a hip-hop or R&B record counts twice per beat, and the
# planner's odd/even read does not apply to it.
FAST_GRID_BPM = 135.0
LOCKED = {"listener_locked", "ear_ab"}

VERDICTS = {
    "together": "both reads: snares together",
    "apart": "both reads: snares one beat apart",
    "half_beat": "the second read: snares half a beat apart",
    "disputed": "the two reads disagree",
    "likely_together": "one read: snares together",
    "likely_apart": "one read: snares one beat apart",
    "unknown": "neither read can call it",
    "skipped": "not a beat-locked blend",
}


def seams(plan: dict) -> list[dict]:
    """Every transition with the ride before it and the load that cued its incoming song."""
    decks: dict[int, dict] = {}
    pending = None
    body = None
    out = []
    segments = plan.get("segments") or []
    number = 0
    for event in plan.get("events") or []:
        op = event.get("op")
        if op == "load":
            decks[int(event["deck"])] = event
        elif op == "preload_after_transition":
            pending = event
        elif op == "play_body":
            body = event
            then = (event.get("handoff") or {}).get("then_load")
            if then:
                decks[int(event["deck"])] = {**then, "deck": event["deck"]}
        elif op == "transition":
            number += 1
            segment = segments[number - 1] if number - 1 < len(segments) else {}
            to_deck, from_deck = int(event["to_deck"]), int(event["from_deck"])
            out.append({
                "number": number, "event": event, "body": body, "load": decks.get(to_deck),
                "from_id": (body or {}).get("track_id") or segment.get("from_track_id"),
                "to_id": segment.get("to_track_id") or (decks.get(to_deck) or {}).get("track_id"),
            })
            freed = to_deck if (event.get("keep_outgoing_live") or event.get("technique") == "vocal_over_bed") else from_deck
            if pending is not None and int(pending.get("deck", -1)) == freed:
                decks[freed] = pending
                pending = None
    return out


def combo_entry_beats(event: dict) -> float | None:
    """Beats after its start at which an FX handoff's incoming song enters, beat-locked.

    None for anything else. An overlapped handoff with the one-time beat lock
    is a blend like any other for this check: the incoming's cue beat sits on
    an outgoing grid beat. A separated handoff has no two songs to line up.
    """
    fx = event.get("fx_combo")
    if not isinstance(fx, dict) or not fx.get("phase_lock"):
        return None
    lead = float(fx.get("incoming_lead_beats") or 0)
    if lead < 1:
        return None
    return float(event.get("transition_beats", 16)) + float(fx.get("outgoing_hold_beats") or 0) - lead


def _beat_locked(seam: dict) -> str | None:
    """None when the blend can be checked, else the reason it is skipped."""
    event, body = seam["event"], seam["body"] or {}
    moves = event.get("moves") or []
    entry = combo_entry_beats(event)
    if ("fx_combo" in event and entry is None) or event.get("technique") in {"album_segue", "vocal_over_bed"} or event.get("stem_layer"):
        return "an effect or layer, not a blend"
    if entry is not None:
        if entry < 0 or entry != int(entry):
            return "the incoming song does not enter on a whole beat"
    elif "sync" not in moves or event.get("incoming_bpm_target") is not None:
        return "no beat sync"
    if "backbeat_start" in event:
        return "a measured start checks itself"
    if not body.get("phase_anchor"):
        return "no planned anchor"
    if not seam.get("load") or seam["load"].get("cue_seconds") is None:
        return "no cue for the incoming song"
    return None


def check(plan: dict, *, beat_phase: dict | None = None, window_reader=None, frames_loader=None) -> list[dict]:
    """One row per transition. Readers are injectable so the tests need no audio."""
    if beat_phase is None:
        from brain.build_mix_plan import load_beat_phase_lookup

        beat_phase = load_beat_phase_lookup()
    if window_reader is None:
        from brain.build_mix_plan import BlendWindowReader

        window_reader = BlendWindowReader()
    if frames_loader is None:
        frames_loader = downbeat_frames.load
    rows = []
    for seam in seams(plan):
        event, body = seam["event"], seam["body"] or {}
        row = {
            "number": seam["number"], "from": event.get("from_track"), "to": event.get("to_track"),
            "jump": "snare_align" in (event.get("moves") or []),
            "locked": bool(body.get("trust_ride_beats")) or (body.get("backbeat") or {}).get("status") in LOCKED,
        }
        reason = _beat_locked(seam)
        incoming_grid = beat_phase.get(seam["to_id"]) if seam.get("to_id") else None
        if reason is None and not incoming_grid:
            reason = "the incoming song has no beat grid on file"
        if reason:
            rows.append({**row, "verdict": "skipped", "why": reason})
            continue
        anchor = body["phase_anchor"]
        out_bpm, out_first = float(anchor["grid_bpm"]), float(anchor["first_beat_seconds"])
        anchor_beat = int(anchor["planned_anchor_beat_index"])
        entry = combo_entry_beats(event)
        if entry is not None:
            # An FX handoff: the incoming enters this many beats after the handoff
            # starts, and nothing jumps. Its entry beat is authored, never toggled.
            anchor_beat += int(entry)
            row["combo"] = True
        in_bpm, in_first = float(incoming_grid["bpm"]), float(incoming_grid["first_beat_seconds"])
        cue_beat = seam["load"].get("cue_beat_index")
        if cue_beat is None:
            exact = (float(seam["load"]["cue_seconds"]) - in_first) * in_bpm / 60.0
            if abs(exact - round(exact)) > 0.25:
                rows.append({**row, "verdict": "skipped", "why": "the incoming cue is not on a grid beat"})
                continue
            cue_beat = round(exact)
        cue_beat = int(cue_beat)
        played_cue = cue_beat + (1 if row["jump"] else 0)
        ratio = snare_lattice.grid_ratio(out_bpm, in_bpm)
        blend = int(event.get("transition_beats", 16))
        row.update(anchor_beat=anchor_beat, cue_beat=cue_beat, ratio=ratio)

        # Read 1: the planner's drum read, valid only where a grid beat is a musical beat.
        planner = None
        outgoing_song = beat_phase.get(seam["from_id"]) if seam.get("from_id") else None
        ordinary = (
            ratio == 1.0 and max(out_bpm, in_bpm) < FAST_GRID_BPM
            and double_time_side(out_bpm, in_bpm) is None and outgoing_song
        )
        if ordinary:
            try:
                out_window = window_reader(seam["from_id"], outgoing_song, anchor_beat - BLEND_WINDOW_LEAD_BEATS)
                in_window = window_reader(seam["to_id"], incoming_grid, cue_beat)
            except Exception:
                out_window = in_window = None
            out_read, _ = prefer_blend_window(outgoing_song, out_window)
            in_read, _ = prefer_blend_window(incoming_grid, in_window)
            strength = min(float(out_read.get("confidence") or 0.0), float(in_read.get("confidence") or 0.0))
            if strength >= SNARE_CONFIDENCE_GATE:
                together = (anchor_beat + int(out_read["snare_parity"])) % 2 == (played_cue + int(in_read["snare_parity"])) % 2
                planner = {"together": together, "strength": round(strength, 3), "sure": strength >= BLEND_WINDOW_GATE}
        row["planner"] = planner

        # Read 2: the snare lattice from downbeat frames.
        lattice = None
        out_frames = frames_loader(seam["from_id"]) if seam.get("from_id") else None
        in_frames = frames_loader(seam["to_id"]) if seam.get("to_id") else None
        if out_frames is not None and in_frames is not None:
            def lattice_read(frames, bpm, first, start, beats):
                return snare_lattice.read(frames, bpm=bpm, first_beat_seconds=first, start_beat=start, beats=beats)

            out_window = lattice_read(out_frames, out_bpm, out_first, anchor_beat - 32, 32 + blend)
            in_window = lattice_read(in_frames, in_bpm, in_first, cue_beat, 64 * (2 if ratio == 2.0 else 1))
            out_song = lattice_read(out_frames, out_bpm, out_first, 16, 10 ** 6)
            in_song = lattice_read(in_frames, in_bpm, in_first, 16, 10 ** 6)
            if snare_lattice.settled(out_window, out_song) and snare_lattice.settled(in_window, in_song):
                offset = snare_lattice.seam_offset(
                    out_window, in_window, anchor_beat=anchor_beat, cue_beat=played_cue, ratio=ratio)
                if offset is None:
                    row["lattice_note"] = "the two songs are heard at different tempo levels"
                else:
                    lattice = {"offset": offset}
            else:
                row["lattice_note"] = "; ".join(
                    f"{side}: {(window or {}).get('why') or 'window and whole song disagree'}"
                    for side, window, song in (("outgoing", out_window, out_song), ("incoming", in_window, in_song))
                    if not snare_lattice.settled(window, song)
                )
        elif out_frames is None or in_frames is None:
            row["lattice_note"] = "no downbeat frames (run brain.downbeat_frames)"
        row["lattice"] = lattice
        row["verdict"] = _verdict(planner, lattice)
        rows.append(row)
    return rows


def _verdict(planner: dict | None, lattice: dict | None) -> str:
    if lattice is not None:
        offset = lattice["offset"]
        if offset not in (0.0, 1.0):
            return "half_beat"
        lattice_together = offset == 0.0
        if planner is None:
            return "likely_together" if lattice_together else "likely_apart"
        if planner["together"] == lattice_together:
            return "together" if lattice_together else "apart"
        # They disagree. A weak planner read does not outvote a settled lattice.
        return "disputed" if planner["sure"] else ("likely_together" if lattice_together else "likely_apart")
    if planner is not None and planner["sure"]:
        return "likely_together" if planner["together"] else "likely_apart"
    return "unknown"


def fixable(row: dict) -> bool:
    """Only a blend both reads call one beat apart, and nobody locked by ear."""
    return row.get("verdict") == "apart" and not row.get("locked") and not row.get("combo")


def apply_fixes(plan: dict, rows: list[dict], *, stamp: str) -> list[int]:
    """Toggle the one-beat jump on every fixable blend. Returns their numbers."""
    wanted = {row["number"] for row in rows if fixable(row)}
    changed = []
    for seam in seams(plan):
        if seam["number"] not in wanted:
            continue
        event, body = seam["event"], seam["body"]
        moves = list(event.get("moves") or [])
        if "snare_align" in moves:
            moves.remove("snare_align")
            jump = False
        else:
            moves.insert(moves.index("sync") + 1, "snare_align")
            jump = True
        event["moves"] = moves
        backbeat = dict(body.get("backbeat") or {})
        backbeat.update(
            snares="one_beat_apart" if jump else "together",
            one_beat_jump=jump,
            checked=f"{stamp}: two independent reads called this blend one beat apart; "
                    f"one-beat jump {'added' if jump else 'removed'}; not yet heard",
        )
        body["backbeat"] = backbeat
        changed.append(seam["number"])
    return changed


def report(rows: list[dict]) -> str:
    lines = []
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["verdict"]] = counts.get(row["verdict"], 0) + 1
    for verdict in ("apart", "half_beat", "disputed", "likely_apart", "unknown"):
        chosen = [row for row in rows if row["verdict"] == verdict]
        if not chosen:
            continue
        lines.append(f"\n{VERDICTS[verdict]} ({len(chosen)})")
        for row in chosen:
            planner, lattice = row.get("planner"), row.get("lattice")
            detail = []
            if planner:
                detail.append(f"planner {'together' if planner['together'] else 'apart'} {planner['strength']:.2f}")
            if lattice:
                detail.append(f"second read offset {lattice['offset']:g} beat")
            if row.get("lattice_note"):
                detail.append(row["lattice_note"])
            tags = "".join([" [jump]" if row.get("jump") else "", " [locked by ear]" if row.get("locked") else ""])
            lines.append(f"  {row['number']:3d}  {row['from']} -> {row['to']}{tags}\n       {'; '.join(detail)}")
    summary = ", ".join(f"{counts[k]} {k.replace('_', ' ')}" for k in VERDICTS if counts.get(k))
    return f"{len(rows)} blends: {summary}" + "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plan", required=True, help="plan slug, plan folder or mix_plan.json")
    parser.add_argument("--json", action="store_true", help="print the rows as JSON")
    parser.add_argument("--write", action="store_true",
                        help="toggle the one-beat jump on blends both reads call one beat apart")
    args = parser.parse_args(argv)
    from hands.run_mix_plan import resolve_plan_argument

    path = Path(resolve_plan_argument(args.plan))
    raw = path.read_text()
    plan = json.loads(raw)
    rows = check(plan)
    if args.json:
        print(json.dumps(rows, indent=1, default=str))
    else:
        print(report(rows))
    wanted = [row["number"] for row in rows if fixable(row)]
    if not args.write:
        if wanted and not args.json:
            print(f"\n{len(wanted)} blend(s) can be corrected with --write: {wanted}")
        return
    if not wanted:
        print("\nnothing to write")
        return
    stamp = time.strftime("%Y-%m-%d")
    backup = path.with_name(f"{path.name}.before-backbeat-check-{time.strftime('%Y%m%dT%H%M%S')}")
    shutil.copy2(path, backup)
    changed = apply_fixes(plan, rows, stamp=stamp)
    # The builder's own format, so only the corrected blends differ.
    path.write_text(json.dumps(plan, indent=2) + ("\n" if raw.endswith("\n") else ""))
    print(f"\ncorrected {len(changed)} blend(s): {changed}\nbackup: {backup}")


if __name__ == "__main__":
    main(sys.argv[1:])
