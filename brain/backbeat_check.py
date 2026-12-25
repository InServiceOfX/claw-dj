"""Check every blend of a built mix: do the beats and the snares land together as it will play?

A built ``mix_plan.json`` fixes, for each blend, the outgoing beat it starts on,
the incoming cue beat and whether the incoming deck jumps one beat. This tool
measures each blend at exactly those beats and says which are fine, which are
off and by how much, and which nobody can call.

    uv run python -m brain.backbeat_check --plan hip-hop-anthology-vol-01
    uv run python -m brain.backbeat_check --plan hip-hop-anthology-vol-01 --drums --settle

It asks two questions, in this order.

Do the beats fall together? Mixxx locks its own beat lines, and in a stretch of
some songs those lie up to half a beat beside the music. No whole-beat move
repairs that; a nudge of the incoming song by part of a beat does
(``incoming_nudge_ms``). It takes two measurements that agree: the beat tracker's
(``snare_lattice.beat_lines``) and the hits of both songs (``brain.drum_hits``).
A shift of about half a beat looks the same to hits as none, so there the second
one is the drums alone: the snare has to crack louder between Mixxx's lines than
on them. When only the tracker hears it, nothing moves and an ear decides.

Do the snares fall together? There are three reads:

* the planner's own drum read of the two blend windows (``brain.onset_analysis``);
* the snare lattice from Beat This! frames (``brain.snare_lattice``), when
  ``brain.downbeat_frames`` has measured both songs;
* the drums alone (``brain.drum_snares``) for a song the frames cannot call in
  this blend. ``--drums`` separates those few seconds, once.

``--settle`` is for a mix nobody has heard yet. It does what the last step of a
Build does (``settle_new_build``): nudge, then the smallest whole-beat move,
then measure again. There the second and third read decide without the first.
It also marks every plain ride ``land_on_planned_beat``, so the full mix starts
each blend on the beat that was measured and not a bar or two beside it.
Against the 27 blends Ernest had judged by ear on 2026-12-24 the second read was
right on all 21 it called, both times the reads disagreed included. Where it
abstained, the drum read was right on only 2 of the 5 it was sure about (0.5 or
more), so that read never moves a song by itself. A start chosen in a DJ note
stays on its beat: there the outgoing song leaves a beat earlier instead.

``--write`` is for a mix that has been heard. It changes one thing only: the
one-beat jump (``snare_align``) on blends that two reads call one beat apart. It
never touches a blend Ernest locked by ear, a measured start, or a blend only one
read can call.

Both copy the plan file beside itself first and leave everything else exactly as
it is, so hand-edited exits and approved timings survive. The jump and the nudge
are right only for one exact start beat and cue: they cannot be copied between
plans or kept after a reorder, and the check has to be made on the plan as it
will actually run.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

from brain import downbeat_frames, drum_hits, drum_snares, snare_lattice
from brain.onset_analysis import (
    BLEND_WINDOW_GATE,
    BLEND_WINDOW_LEAD_BEATS,
    SNARE_CONFIDENCE_GATE,
    double_time_side,
    prefer_blend_window,
)
from shared.backbeat import MAX_NUDGE_MS, is_plain_ride

# A grid this fast on a hip-hop or R&B record counts twice per beat, and the
# planner's odd/even read does not apply to it.
FAST_GRID_BPM = 135.0
# Beats of a song the drums-only read listens to: the start of the incoming song, and the stretch beside a blend.
STRETCH = 64
# Two songs whose beats fall this far apart sound like a stumble, not a groove. Every blend Ernest approved
# by ear is within 43 ms; the one he sent back for this (Cherry Pie -> Paradise) measured 147 and he chose 140.
OUT_OF_LINE_MS = 60.0
# Two measurements of that distance agree when they are this close. A nudge needs both.
AGREE_MS = 40.0
# The snare is this much louder half-way between the beat lines when a song really plays half a beat beside them. In the
# 224-song anthology it was so for all 4 songs the tracker puts there, and for 1 of the 352 stretches it puts on the lines.
LOUDER_DB = 3.0
LOCKED = {"listener_locked", "ear_ab"}
# Where a cue came from, when a person or a note chose it. It never slides.
CHOSEN_STARTS = ("dj_notes", "guided_human", "agent_editorial", "mandatory")

VERDICTS = {
    "together": "both reads: snares together",
    "apart": "both reads: snares one beat apart",
    "out_of_line": "the beats themselves fall apart: Mixxx's beat lines are off in one of the songs here",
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


def check(plan: dict, *, beat_phase: dict | None = None, window_reader=None, frames_loader=None,
          drums_loader=None, hits_reader=drum_hits.over_a_beat) -> list[dict]:
    """One row per transition. Readers are injectable so the tests need no audio."""
    if beat_phase is None:
        from brain.build_mix_plan import load_beat_phase_lookup

        beat_phase = load_beat_phase_lookup()
    if window_reader is None:
        from brain.build_mix_plan import BlendWindowReader

        window_reader = BlendWindowReader()
    if frames_loader is None:
        frames_loader = downbeat_frames.load
    if drums_loader is None:
        drums_loader = drum_snares.load
    rows = []
    for seam in seams(plan):
        event, body = seam["event"], seam["body"] or {}
        row = {
            "number": seam["number"], "from": event.get("from_track"), "to": event.get("to_track"),
            "jump": "snare_align" in (event.get("moves") or []),
            "locked": bool(body.get("trust_ride_beats")) or (body.get("backbeat") or {}).get("status") in LOCKED,
            "chosen_start": str((seam.get("load") or {}).get("cue_source") or "").startswith(CHOSEN_STARTS),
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
        out_frames = frames_loader(seam["from_id"]) if seam.get("from_id") else None
        in_frames = frames_loader(seam["to_id"]) if seam.get("to_id") else None

        # Do the beats fall together at all? Mixxx locks beat lines, and those can be off in a stretch of a song.
        # The stretch of each song whose drums say most about this blend.
        stretches = {
            "outgoing": dict(track_id=seam.get("from_id"), bpm=out_bpm, start=anchor_beat - 32, beats=32 + blend),
            "incoming": dict(track_id=seam.get("to_id"), bpm=in_bpm, start=cue_beat, beats=STRETCH * (2 if ratio == 2.0 else 1)),
        }
        row["lines"] = lines = _beat_lines(
            seam, out_frames, in_frames, out_bpm=out_bpm, out_first=out_first, in_bpm=in_bpm, in_first=in_first,
            anchor_beat=anchor_beat, cue_beat=played_cue, ratio=ratio, blend=blend, stretches=stretches,
            hits_reader=hits_reader, drums_loader=drums_loader)
        out_moved, in_moved, carried = lines.pop("moved")
        choices = lines.pop("choices")
        out_hits, in_hits = out_first + _in_steps(out_moved), in_first + _in_steps(in_moved)
        out_first, in_first = out_first + out_moved, in_first + in_moved

        # Read 1: the planner's drum read, valid only where a grid beat is a musical beat.
        planner = None
        outgoing_song = beat_phase.get(seam["from_id"]) if seam.get("from_id") else None
        ordinary = (
            ratio == 1.0 and max(out_bpm, in_bpm) < FAST_GRID_BPM
            and double_time_side(out_bpm, in_bpm) is None and outgoing_song and not (out_moved or in_moved)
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

        def compare(out_read, in_read):
            """How far apart the snares of two lattices land, and the smallest move that brings them together."""
            nonlocal carried

            def apart(anchor, cue):
                return snare_lattice.seam_offset(out_read, in_read, anchor_beat=anchor, cue_beat=cue + carried, ratio=ratio)

            for choice in choices:      # of the nudges that fit, the one that needs no whole-beat move on top
                if snare_lattice.seam_offset(out_read, in_read, anchor_beat=anchor_beat, cue_beat=played_cue + choice["carried"],
                                             ratio=ratio) == 0.0:
                    lines.update(nudge_ms=choice["nudge_ms"], room_beats=choice["room_beats"])
                    carried = choice["carried"]
                    break
            offset = apart(anchor_beat, played_cue)
            if offset is None:
                return None
            found = {"offset": offset}
            if offset:
                found["move"] = _move(apart, row, anchor_beat, played_cue, out_read["mult"], in_read["mult"])
            return found

        # Read 2: where each song's own snares fall, from downbeat frames.
        lattice, heard, windows = None, {"outgoing": None, "incoming": None}, {"outgoing": None, "incoming": None}
        if out_frames is not None and in_frames is not None:
            def lattice_read(frames, bpm, first, start, beats):
                return snare_lattice.read(frames, bpm=bpm, first_beat_seconds=first, start_beat=start, beats=beats)

            def whole_song(frames, bpm, first, moved, window):
                """The whole song on the same grid; or on Mixxx's own, where the shift is too small to rename a beat."""
                song = lattice_read(frames, bpm, first, 16, 10 ** 6)
                if moved and abs(moved) * bpm / 60.0 < 0.25 and not snare_lattice.settled(window, song):
                    song = lattice_read(frames, bpm, first - moved, 16, 10 ** 6)
                return song

            out_window = lattice_read(out_frames, out_bpm, out_first, anchor_beat - 32, 32 + blend)
            in_window = lattice_read(in_frames, in_bpm, in_first, cue_beat, 64 * (2 if ratio == 2.0 else 1))
            out_song = whole_song(out_frames, out_bpm, out_first, out_moved, out_window)
            in_song = whole_song(in_frames, in_bpm, in_first, in_moved, in_window)
            windows, notes = {"outgoing": out_window, "incoming": in_window}, []
            for side, window, song in (("outgoing", out_window, out_song), ("incoming", in_window, in_song)):
                if snare_lattice.settled(window, song):
                    heard[side] = window
                else:
                    notes.append(f"{side}: {(window or {}).get('why') or 'window and whole song disagree'}")
            if all(heard.values()):
                lattice = compare(heard["outgoing"], heard["incoming"])
                if lattice is None:
                    notes.append("the two songs are heard at different tempo levels")
                    heard = dict.fromkeys(heard)
            if notes:
                row["lattice_note"] = "; ".join(notes)
        else:
            row["lattice_note"] = "no downbeat frames (run brain.downbeat_frames)"
        if lattice is None:
            # The drums alone, for a song the frames cannot call here: separated once, on request (--drums).
            row["drums"] = {side: _drums_of(**stretches[side], first=first, beside=beside, loader=drums_loader, frames=windows[side])
                            for side, first, beside in (("outgoing", out_hits, -1), ("incoming", in_hits, 1))
                            if heard[side] is None}
            sides = [heard[side] or row["drums"][side]["use"] for side in ("outgoing", "incoming")]
            if all(sides):
                lattice = compare(*sides)
                if lattice is not None:
                    lattice["from"] = "drums"
        if lines["in_doubt"] and abs(lines["missing_ms"]) >= 0.25 * 60000.0 / (out_bpm * ratio):
            # Which beat a snare falls on means nothing while the beat itself is in doubt by this much.
            planner = row["planner"] = lattice = None
        row["lattice"] = lattice
        out_of_line = abs(lines["missing_ms"] or 0.0) >= OUT_OF_LINE_MS and not lines["in_doubt"]
        row["verdict"] = "out_of_line" if out_of_line else _verdict(planner, lattice)
        rows.append(row)
    return rows


def _beat_lines(seam: dict, out_frames, in_frames, *, out_bpm: float, out_first: float, in_bpm: float, in_first: float,
                anchor_beat: int, cue_beat: int, ratio: float, blend: int, stretches: dict, hits_reader, drums_loader) -> dict:
    """How far apart the two beats fall in the middle of a blend, and the nudge that brings them together.

    Mixxx locks beat lines, so a song whose own beat sits off its lines there
    plays that far off. In the result, ``missing_ms`` is what still separates
    the beats as the blend is planned and ``nudge_ms`` the ``incoming_nudge_ms``
    it needs, or None when it is fine as it is. ``in_doubt`` means that only the
    beat tracker hears them apart: nothing is nudged and an ear decides.
    ``room_beats`` is how much of the incoming song lies before that start.
    ``moved`` is for the snare reads: the seconds that put each grid onto its
    song's own beat, and the whole incoming beats that the nudge takes along.
    """
    middle, out_fast, in_fast = blend // 2, 2 if ratio == 0.5 else 1, 2 if ratio == 2.0 else 1
    in_start = cue_beat + int(middle * ratio) - 16 * in_fast
    out_at = dict(bpm=out_bpm, first_beat_seconds=out_first, start_beat=anchor_beat + middle - 16 * out_fast, beats=32 * out_fast)
    in_at = dict(bpm=in_bpm, first_beat_seconds=in_first, start_beat=in_start if in_start >= 0 else in_start % in_fast,
                 beats=32 * in_fast)
    out, into = snare_lattice.beat_lines(out_frames, **out_at), snare_lattice.beat_lines(in_frames, **in_at)
    # A nudge is heard, so it counts in played time: the incoming song runs at the outgoing song's tempo.
    beat_ms, now_ms = 60000.0 / (out_bpm * ratio), float(seam["event"].get("incoming_nudge_ms") or 0.0)
    room = in_first * in_bpm / 60.0 + cue_beat          # beats of the incoming song before its start
    out_s, in_s = (side["ms"] / 1000.0 if side and abs(side["ms"]) >= OUT_OF_LINE_MS else 0.0 for side in (out, into))
    found = {"outgoing_ms": out and out["ms"], "incoming_ms": into and into["ms"], "missing_ms": None, "nudge_ms": None,
             "in_doubt": False, "to_measure": [], "moved": (out_s, in_s, 0), "room_beats": room + now_ms / beat_ms, "choices": []}
    if out is None and into is None or None in (out, into) and not (out_s or in_s):
        return found
    # A song with no steady beat in this stretch is taken to sit on its lines, as nearly every song does.
    shift = (into["beats"] if into else 0.0) - (out["beats"] if out else 0.0) * ratio
    whole = round(now_ms / beat_ms - shift)
    missing = (shift + whole) * beat_ms - now_ms
    found.update(missing_ms=round(missing, 1), moved=(out_s, in_s, whole))
    if abs(missing) < OUT_OF_LINE_MS:
        return found

    def around(ms: float) -> float:
        """The same distance within one musical beat: at most half a beat either way."""
        return ((ms / (beat_ms * in_fast) + 0.5) % 1.0 - 0.5) * beat_ms * in_fast

    # A second measurement has to agree before a song moves.
    asked = around(now_ms + missing)
    if beat_ms * in_fast / 2.0 - abs(asked) <= AGREE_MS:
        clear = [_louder_between(stretches[side], first, moved, drums_loader)
                 for side, first, moved in (("outgoing", out_first, out_s), ("incoming", in_first, in_s)) if moved]
        found["to_measure"] = [item for _, items in clear for item in items]
        agreed = missing if clear and all(heard for heard, _ in clear) else None
    else:
        hits = drum_hits.distance_ms(hits_reader(seam.get("from_id"), **out_at, per_beat=out_fast),
                                     hits_reader(seam.get("to_id"), **in_at, per_beat=in_fast), beat_ms=beat_ms * in_fast)
        found["hits_ms"] = hits and round(hits, 1)
        gap = None if hits is None else around(hits - asked)
        agreed = None if gap is None or abs(gap) > AGREE_MS else missing + gap / 2.0
    if agreed is None:
        found["in_doubt"] = True        # ``moved`` stays: a small shift says where to listen and renames no beat
        return found
    # The same beats also meet a whole beat earlier or later. A nudge stays small and inside the song.
    for nudge in sorted((now_ms + agreed + beats * beat_ms for beats in (0, 1, -1)), key=abs):
        nudge = 5.0 * round(nudge / 5.0)
        if abs(nudge) <= MAX_NUDGE_MS and room + nudge / beat_ms >= 0.0:
            found["choices"].append({"nudge_ms": nudge, "room_beats": room + nudge / beat_ms, "carried": round(nudge / beat_ms - shift)})
    if found["choices"]:
        _take(found, found["choices"][0])
    return found


def _take(lines: dict, choice: dict) -> None:
    lines.update(nudge_ms=choice["nudge_ms"], room_beats=choice["room_beats"], moved=(*lines["moved"][:2], choice["carried"]))


def _louder_between(stretch: dict, first: float, moved: float, loader) -> tuple[bool, list[dict]]:
    """Whether the snare cracks on a song's shifted lines and not on Mixxx's own, and what is unmeasured.

    For a shift of about half a beat, which hits alone cannot confirm: kicks and
    hats fall there too, the loudest crack only when that is where the beat is.
    """
    start, beats = max(0, stretch["start"]), stretch["beats"] + min(0, stretch["start"])
    if not stretch["track_id"] or beats < drum_snares.MIN_BEATS:
        return False, []
    windows = [drum_snares.window(stretch["track_id"], bpm=stretch["bpm"], first_beat_seconds=first + shift, start_beat=start, beats=beats)
               for shift in (0.0, _in_steps(moved))]
    own, shifted = (drum_snares.crack(loader(item)) for item in windows)
    if own is None or shifted is None:
        return False, [item for item, heard in zip(windows, (own, shifted), strict=True) if heard is None]
    return shifted - own >= LOUDER_DB, []


def _in_steps(seconds: float) -> float:
    """A coarse step, so a blend moved by a beat still finds the drum levels measured for it."""
    return round(round(seconds / 0.04) * 0.04, 2)


def _drums_of(track_id: str | None, *, bpm: float, first: float, start: int, beats: int, beside: int, loader,
              frames: dict | None = None) -> dict:
    """One side of a blend heard from its drums alone: the read to use and what nobody has measured yet.

    The blend itself is heard first. Where that is not clear, the stretch next to
    it (before the outgoing song's exit, after the incoming song's start) is
    heard too: ``beside`` is -1 or 1. When the drums of the two stretches seem to
    differ, the beat model's own read of the blend (``frames``) decides, if it
    names the same beat as the clear one.
    """
    def hear(at: int, length: int) -> tuple[dict | None, dict | None]:
        at, length = max(0, at), length + min(0, at)
        if not track_id or length < drum_snares.MIN_BEATS:
            return None, None
        item = drum_snares.window(track_id, bpm=bpm, first_beat_seconds=first, start_beat=at, beats=length)
        return item, drum_snares.read(loader(item), bpm=bpm, start_beat=at)

    here, near = hear(start, beats)
    if near is None or drum_snares.sure(near):
        return {"use": near, "near": near, "to_measure": here if near is None else None}
    length = STRETCH * (2 if bpm >= drum_snares.FAST_GRID_BPM else 1)
    there, other = hear(start - length if beside < 0 else start + beats, length)
    use = drum_snares.one_song(near, other)
    if use is None and frames and frames.get("ok") and drum_snares.sure(other) \
            and (frames["residue"], frames["modulus"]) == (other["residue"], other["modulus"]):
        use = {**other, "deeper": True}
    return {"use": use, "near": near, "beside": other, "to_measure": there if other is None else None}


def _move(apart, row: dict, anchor_beat: int, cue_beat: int, out_mult: int, in_mult: int) -> tuple[str, int] | None:
    """The smallest move that brings the snares of a blend together, or None.

    ``jump`` toggles the one-beat jump of the incoming song. ``anchor`` starts the
    blend a beat of the outgoing grid earlier, which cannot run past an end limit
    (later only on a grid that counts twice, where one beat is half a musical
    beat). ``cue`` starts the incoming song later on its own grid. A chosen start
    is never moved, by the jump either.
    """
    exits = [("anchor", beats) for beats in ((-1,) if out_mult == 1 else (-1, 1, -2))]
    if row["chosen_start"]:
        tries = exits
    else:
        tries = [("jump", 1)] + ([("cue", beats) for beats in (1, 2, 3)] if in_mult == 2 else exits)
    for side, beats in tries:
        anchor = anchor_beat + (beats if side == "anchor" else 0)
        step = (-1 if row["jump"] else 1) if side == "jump" else beats if side == "cue" else 0
        if row["lines"]["room_beats"] + step < 0:
            continue                    # there is no song before its first second
        if apart(anchor, cue_beat + step) == 0.0:
            return side, beats
    return None


def _verdict(planner: dict | None, lattice: dict | None) -> str:
    if lattice is not None:
        offset = lattice["offset"]
        if lattice.get("from") == "drums" and planner is not None and planner["sure"] and planner["together"] != (offset == 0.0):
            return "disputed"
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


def _drums_opposed(row: dict) -> bool:
    """The drums say one thing and the planner's own sure read the other: an ear decides."""
    return row.get("verdict") == "disputed" and (row.get("lattice") or {}).get("from") == "drums"


def fixable(row: dict) -> bool:
    """Only a blend both reads call one beat apart, that nobody locked by ear.

    The jump would also slide a start somebody chose, so those are only reported.
    """
    return row.get("verdict") == "apart" and not (row.get("locked") or row.get("combo") or row.get("chosen_start"))


def apply_fixes(plan: dict, rows: list[dict], *, stamp: str) -> list[int]:
    """Toggle the one-beat jump on every fixable blend. Returns their numbers."""
    wanted = {row["number"] for row in rows if fixable(row)}
    for number in wanted:
        _toggle_jump(plan, number, f"{stamp}: two independent reads")
    return sorted(wanted)


def _seam(plan: dict, number: int) -> dict:
    return next(seam for seam in seams(plan) if seam["number"] == number)


def _toggle_jump(plan: dict, number: int, who: str) -> None:
    seam = _seam(plan, number)
    event, body = seam["event"], seam["body"]
    moves = list(event.get("moves") or [])
    jump = "snare_align" not in moves
    if jump:
        moves.insert(moves.index("sync") + 1, "snare_align")
    else:
        moves.remove("snare_align")
    event["moves"] = moves
    body["backbeat"] = {
        **(body.get("backbeat") or {}),
        "snares": "one_beat_apart" if jump else "together",
        "one_beat_jump": jump,
        "checked": f"{who} called this blend one beat apart; one-beat jump {'added' if jump else 'removed'}; not yet heard",
    }


def _move_exit(plan: dict, number: int, beats: int) -> bool:
    """Start a blend a few outgoing grid beats earlier or later."""
    body = _seam(plan, number)["body"]
    if body.get("handoff") or body.get("skip_beats") or int(body.get("beats") or 0) <= abs(beats):
        return False
    anchor = body["phase_anchor"]
    beat = int(anchor["planned_anchor_beat_index"]) + beats
    anchor.update(planned_anchor_beat_index=beat, target_beat_mod4=beat % 4, target_beat_parity=beat % 2)
    body["beats"] = int(body["beats"]) + beats
    if body.get("seconds") is not None:
        body["seconds"] = float(body["seconds"]) + beats * 60.0 / float(anchor["grid_bpm"])
    return True


def _move_start(plan: dict, number: int, beats: int) -> bool:
    """Cue the incoming song a few beats later on its own grid. The blend after it stays where it was planned."""
    seam = _seam(plan, number)
    load = seam["load"]
    following = next((later["body"] for later in seams(plan) if later["number"] == number + 1), None)
    if not any(event is load for event in plan["events"]) or following and (
        following.get("trust_ride_beats") or following.get("handoff") or following.get("skip_beats")
        or int(following.get("beats") or 0) <= beats
    ):
        return False
    track = next(track for track in plan["tracks"] if track["track_id"] == seam["to_id"])
    bpm = float(((following or {}).get("phase_anchor") or {}).get("grid_bpm") or track["bpm"])
    for entry in (load, track):
        entry["cue_seconds"] = round(float(entry["cue_seconds"]) + beats * 60.0 / bpm, 4)
        if entry.get("cue_beat_index") is not None:
            entry["cue_beat_index"] = int(entry["cue_beat_index"]) + beats
        entry["cue_source"] = f"{entry.get('cue_source') or 'cue'}+second_read"
    if following:
        following["beats"] = int(following["beats"]) - beats
        if following.get("seconds") is not None:
            following["seconds"] = float(following["seconds"]) - beats * 60.0 / bpm
    return True


def _nudge(plan: dict, row: dict, *, stamp: str) -> None:
    """Shift the incoming song by the measured part of a beat, right after the beat lock and still unheard."""
    seam, lines = _seam(plan, row["number"]), row["lines"]
    seam["event"]["incoming_nudge_ms"] = lines["nudge_ms"]
    seam["body"]["backbeat"] = {
        **(seam["body"].get("backbeat") or {}),
        "checked": f"{stamp}: {_how_far_off(lines)}; the incoming song is nudged {lines['nudge_ms']:+.0f} ms; not yet heard",
    }


def _how_far_off(lines: dict) -> str:
    songs = ", ".join(f"{name} song " + ("no steady beat" if lines[key] is None else f"{lines[key]:+.0f} ms")
                      for name, key in (("outgoing", "outgoing_ms"), ("incoming", "incoming_ms")))
    return f"the beats fall {abs(lines['missing_ms']):.0f} ms apart, because Mixxx's beat lines are off here ({songs})"


def _doubt(lines: dict) -> str:
    second = "the drums alone do not confirm it" if "hits_ms" not in lines else (
        "the hits of the two songs do not match well enough to tell" if lines["hits_ms"] is None
        else f"the hits of the two songs say {lines['hits_ms']:+.0f} ms")
    return f"the beat tracker hears the beats {lines['missing_ms']:+.0f} ms apart, but {second}"


def settle_new_build(plan: dict, *, stamp: str | None = None, **readers) -> dict:
    """The last step of a Build: bring beats, then snares together, and measure again.

    A blend whose beats fall apart gets a nudge of the incoming song. One whose
    snares the second read hears apart gets the smallest whole-beat move. Every
    blend ends with ``backbeat.second_read`` (corrected, together, apart or
    unsure), and the plan with a ``backbeat_check`` summary, so a person knows
    which blends still need an ear. Without downbeat frames nothing is changed.
    """
    stamp = stamp or time.strftime("%Y-%m-%d")
    for event in plan.get("events") or []:
        if event.get("op") == "play_body" and is_plain_ride(event):
            event["land_on_planned_beat"] = True  # what is measured here is then also what plays
    before = {seam["number"]: ((seam["body"] or {}).get("backbeat") or {}).get("second_read") for seam in seams(plan)}
    rows = check(plan, **readers)
    nudged, corrected = set(), {number for number, read in before.items() if read == "corrected"}
    for row in rows:
        if (row.get("lines") or {}).get("nudge_ms") is not None and not (row["locked"] or row.get("combo")):
            _nudge(plan, row, stamp=stamp)
            nudged.add(row["number"])
    if nudged:
        rows = check(plan, **readers)
    moved = set()
    for row in rows:
        side, beats = (row.get("lattice") or {}).get("move") or (None, 0)
        if side is None or row.get("locked") or row.get("combo") or _drums_opposed(row) or row["verdict"] == "out_of_line":
            continue
        number = row["number"]
        said = (_seam(plan, number)["body"].get("backbeat") or {}).get("checked") if number in nudged else None
        if side == "jump":
            _toggle_jump(plan, number, f"{stamp}: the second snare read")
        elif not (_move_exit if side == "anchor" else _move_start)(plan, number, beats):
            continue
        else:
            body = _seam(plan, number)["body"]
            how = f"the outgoing song leaves {abs(beats)} grid beat(s) {'earlier' if beats < 0 else 'later'}" \
                if side == "anchor" else f"the incoming song starts {beats} grid beat(s) later"
            body["backbeat"] = {**(body.get("backbeat") or {}),
                                "checked": f"{stamp}: the second snare read heard the snares apart; {how}; not yet heard"}
        if said:
            body = _seam(plan, number)["body"]
            body["backbeat"]["checked"] = f"{said}. {body['backbeat']['checked']}"
        moved.add(number)
    if moved:
        rows = check(plan, **readers)
    corrected |= nudged | moved
    heard = {}
    for row in rows:
        if row["verdict"] == "skipped":
            continue
        lattice = row.get("lattice")
        heard[row["number"]] = (
            "apart" if row["verdict"] == "out_of_line"
            else "unsure" if lattice is None or _drums_opposed(row) or row["lines"]["in_doubt"] else "apart" if lattice["offset"] != 0.0
            else "corrected" if row["number"] in corrected else "together"
        )
    for seam in seams(plan):
        if seam["number"] in heard:
            seam["body"]["backbeat"] = {**(seam["body"].get("backbeat") or {}), "second_read": heard[seam["number"]]}
    summary = {name: [number for number, value in heard.items() if value == name]
               for name in ("corrected", "together", "apart", "unsure")}
    summary["nudged"] = sorted(seam["number"] for seam in seams(plan) if seam["event"].get("incoming_nudge_ms"))
    summary["drums_not_measured"] = [row["number"] for row in rows if _drums_wanted(row)]
    load = readers.get("frames_loader") or downbeat_frames.load
    songs = list(dict.fromkeys(track["track_id"] for track in plan.get("tracks") or [] if track.get("track_id")))
    summary["songs_not_measured"] = [track_id for track_id in songs if load(track_id) is None]
    plan["backbeat_check"] = summary
    return summary


def _drums_wanted(row: dict) -> list[dict]:
    """The stretches of this blend whose drums nobody has listened to yet."""
    if row.get("locked") or row["verdict"] == "skipped":
        return []
    return row["lines"]["to_measure"] + [side["to_measure"] for side in (row.get("drums") or {}).values() if side["to_measure"]]


def listen_to_drums(plan: dict, *, measure=drum_snares.measure, progress=print, **readers) -> list[dict]:
    """Separate the drums of the blends the frames cannot call, then check again.

    Three rounds at most: where the beat is, then the blend itself, then the
    stretch beside it where that was not clear.
    """
    rows = check(plan, **readers)
    for _ in range(3):
        wanted = [item for row in rows for item in _drums_wanted(row)]
        if not wanted:
            break
        progress(f"listening to the drums of {len(wanted)} short stretches, about {max(1, round(len(wanted) * 3.5 / 60))} min")
        if not measure(wanted, progress=progress):
            break
        rows = check(plan, **readers)
    return rows


def in_plain_words(summary: dict) -> str:
    together = len(summary["together"]) + len(summary["corrected"])
    text = f"snares together on {together} blends ({len(summary['corrected'])} of them after a small move)"
    if summary.get("nudged"):
        text += f"; {len(summary['nudged'])} songs nudged by a part of a beat, where Mixxx's beat lines are off"
    if summary["apart"]:
        text += f"; still apart on {len(summary['apart'])}: {summary['apart']}"
    if summary["unsure"]:
        text += f"; {len(summary['unsure'])} the second read cannot call, listen to those"
    if summary.get("drums_not_measured"):
        text += (f" (or let it listen to the drums alone on {len(summary['drums_not_measured'])} of them: "
                 "python -m brain.backbeat_check --plan <slug> --drums --settle)")
    if summary["songs_not_measured"]:
        text += f"; {len(summary['songs_not_measured'])} songs have no second read yet: {downbeat_frames.INSTALL_HINT}"
    return text


def report(rows: list[dict]) -> str:
    lines = []
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["verdict"]] = counts.get(row["verdict"], 0) + 1
    for verdict in ("out_of_line", "apart", "half_beat", "disputed", "likely_apart", "unknown"):
        chosen = [row for row in rows if row["verdict"] == verdict]
        if not chosen:
            continue
        lines.append(f"\n{VERDICTS[verdict]} ({len(chosen)})")
        for row in chosen:
            planner, lattice = row.get("planner"), row.get("lattice")
            detail = []
            if verdict == "out_of_line":
                nudge = row["lines"]["nudge_ms"]
                detail.append(f"{_how_far_off(row['lines'])}; " + (
                    "no nudge fits" if nudge is None else f"incoming_nudge_ms {nudge:+.0f} brings them together"))
            if planner:
                detail.append(f"planner {'together' if planner['together'] else 'apart'} {planner['strength']:.2f}")
            if lattice:
                detail.append(f"{'drums alone' if lattice.get('from') == 'drums' else 'second read'} offset {lattice['offset']:g} beat")
            if row.get("lattice_note"):
                detail.append(row["lattice_note"])
            tags = "".join([" [jump]" if row.get("jump") else "", " [locked by ear]" if row.get("locked") else ""])
            lines.append(f"  {row['number']:3d}  {row['from']} -> {row['to']}{tags}\n       {'; '.join(detail)}")
    doubts = [row for row in rows if (row.get("lines") or {}).get("in_doubt")]
    if doubts:
        lines.append(f"\nthe beat itself is in doubt, so nothing is nudged: listen ({len(doubts)})")
        lines += [f"  {row['number']:3d}  {row['from']} -> {row['to']}\n       {_doubt(row['lines'])}" for row in doubts]
    summary = ", ".join(f"{counts[k]} {k.replace('_', ' ')}" for k in VERDICTS if counts.get(k))
    return f"{len(rows)} blends: {summary}" + "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plan", required=True, help="plan slug, plan folder or mix_plan.json")
    parser.add_argument("--json", action="store_true", help="print the rows as JSON")
    parser.add_argument("--write", action="store_true",
                        help="toggle the one-beat jump on blends both reads call one beat apart")
    parser.add_argument("--drums", action="store_true",
                        help="first listen to the drums alone where nothing else can call a blend (about 3 s for each side)")
    parser.add_argument("--settle", action="store_true",
                        help="for a mix nobody has heard yet: do what the end of a Build does (nudges and one-beat moves)")
    args = parser.parse_args(argv)
    if args.write and args.settle:
        parser.error("--write is for a mix that has been heard, --settle for one that has not")
    from hands.run_mix_plan import resolve_plan_argument

    path = Path(resolve_plan_argument(args.plan))
    raw = path.read_text()
    plan = json.loads(raw)
    rows = listen_to_drums(plan, progress=lambda text: print(text, file=sys.stderr, flush=True)) if args.drums else check(plan)
    if args.settle:
        summary = settle_new_build(plan)
        if args.drums and summary["drums_not_measured"]:        # a blend that moved starts on beats nobody has listened to yet
            listen_to_drums(plan, progress=lambda text: print(text, file=sys.stderr, flush=True))
            summary = settle_new_build(plan)
        _save(path, raw, plan)
        print(json.dumps(summary) if args.json else in_plain_words(summary))
        return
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
    changed = apply_fixes(plan, rows, stamp=time.strftime("%Y-%m-%d"))
    print(f"\ncorrected {len(changed)} blend(s): {changed}")
    _save(path, raw, plan)


def _save(path: Path, raw: str, plan: dict) -> None:
    """Keep the plan as it was beside itself, then write it in the builder's own format, so only changed blends differ."""
    backup = path.with_name(f"{path.name}.before-backbeat-check-{time.strftime('%Y%m%dT%H%M%S')}")
    shutil.copy2(path, backup)
    path.write_text(json.dumps(plan, indent=2) + ("\n" if raw.endswith("\n") else ""))
    print(f"backup: {backup}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1:])
