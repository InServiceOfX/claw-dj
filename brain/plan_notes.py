"""Sparse plan note overlays over global library DJ notes."""
from __future__ import annotations

import json
import re
import time
from contextlib import closing

from brain import library_index, plan_journal, plan_paths
from brain.plan_revision import file_rev, write_checked
from brain.plan_types import Author, EffectiveNote

DEFAULT_INDEX = library_index.DEFAULT_INDEX

# Library-level "never play this region" tokens. A plan overlay may add
# ride/cue notes for one mix; it must not silently drop a skip that the
# crate recorded for every mix (Who Shot Ya gun-in-mouth skit).
_LIBRARY_SKIP_TOKEN = re.compile(
    r"\b(skip_from_seconds|skip_to_seconds)\s*=\s*\d+(?:\.\d+)?",
    re.IGNORECASE,
)


def carry_library_skips(global_note: str, plan_note: str) -> str:
    """Keep library skip_from/to on the effective note when the overlay omitted them.

    Explicit plan tokens win unless the library marks the skip mandatory.
    """
    global_note = (global_note or "").strip()
    plan_note = (plan_note or "").strip()
    if not plan_note:
        return global_note
    if not global_note:
        return plan_note
    mandatory = bool(re.search(r"\bmandatory_skip\b", global_note, re.I))
    extras: list[str] = []
    # A hard start or end is always mandatory, including over a conflicting overlay.
    # Parsers use the last occurrence; reads must not mutate either note.
    for name in ("mandatory_start_seconds", "mandatory_end_seconds"):
        limits = re.findall(rf"\b{name}\s*=\s*\d+(?:\.\d+)?", global_note, re.I)
        if limits:
            extras.append(limits[-1])
    # An ending skit to leave before is a fact about the recording too. It travels
    # unless the plan states its own (a mix may choose to get out even earlier).
    exits = re.findall(r"\bexit_before_seconds\s*=\s*\d+(?:\.\d+)?", global_note, re.I)
    if exits and not re.search(r"\bexit_before_seconds\s*=", plan_note, re.I):
        extras.append(exits[-1])
    # How a mandatory skip is performed (a same-song handoff) travels with it.
    if mandatory:
        if re.search(r"\bskip_handoff\b", global_note, re.I) and not re.search(r"\bskip_handoff\b", plan_note, re.I):
            extras.append("skip_handoff")
        beats = re.findall(r"\bskip_handoff_beats\s*=\s*\d+(?:\.\d+)?", global_note, re.I)
        if beats and not re.search(r"\bskip_handoff_beats\s*=", plan_note, re.I):
            extras.append(beats[-1])
    # A hand-set track type (vocals only / instrumental / full mix) is a fact
    # about the recording, so it travels too unless the plan sets its own.
    kinds = re.findall(r"\btrack_kind\s*=\s*(?:full_mix|instrumental_only|vocals_only)\b", global_note, re.I)
    if kinds and not re.search(r"\btrack_kind\s*=", plan_note, re.I):
        extras.append(kinds[-1])
    for token in dict.fromkeys(_LIBRARY_SKIP_TOKEN.findall(global_note)):
        key = token.split("=", 1)[0].strip()
        if mandatory or not re.search(rf"\b{re.escape(key)}\s*=", plan_note, re.I):
            matches = re.findall(
                rf"\b{re.escape(key)}\s*=\s*\d+(?:\.\d+)?", global_note, re.I
            )
            if matches:
                extras.append(matches[-1])
    if not extras:
        return plan_note
    label = "Mandatory library skip: " if mandatory else ""
    return f"{plan_note}; {label}{'; '.join(extras)}"


def _overrides(slug) -> list[dict]:
    path = plan_paths.resolve(slug).notes
    if not path.exists():
        return []
    data = json.loads(path.read_text())
    return list(data.get("overrides", []))


def _global(track_ids: list[str]) -> dict[str, tuple[str, bool]]:
    if not track_ids:
        return {}
    marks = ",".join("?" for _ in track_ids)
    index_path = (
        DEFAULT_INDEX
        if DEFAULT_INDEX != library_index.DEFAULT_INDEX
        else library_index.current_index_path()
    )
    with closing(library_index.connect(index_path)) as db:
        rows = db.execute(f"SELECT track_id,dj_notes,available FROM tracks WHERE track_id IN ({marks})", track_ids)
        return {r["track_id"]: (r["dj_notes"] or "", bool(r["available"])) for r in rows}


def get_effective(slug: str, track_ids: list[str]) -> list[EffectiveNote]:
    global_notes = _global(track_ids)
    overrides = {item["track_id"]: item for item in _overrides(slug)}
    result = []
    for track_id in track_ids:
        global_note, available = global_notes.get(track_id, ("", False))
        override = overrides.get(track_id)
        if override is None:
            result.append(EffectiveNote(track_id, global_note, "global", False, available))
        else:
            baseline = override.get("global_note_at_override")
            plan_note = str(override.get("note", "") or "")
            result.append(
                EffectiveNote(
                    track_id,
                    carry_library_skips(global_note, plan_note),
                    "plan",
                    baseline is not None and baseline != global_note,
                    available,
                )
            )
    return result


def set_override(slug, track_id, note, author, base_rev) -> str:
    author = Author(author)
    paths = plan_paths.resolve(slug)
    before = file_rev(paths.notes)
    records = _overrides(slug)
    global_note = _global([track_id]).get(track_id, ("", False))[0]
    record = {"track_id": track_id, "note": str(note), "updated_at": time.time(), "author": author.value, "global_note_at_override": global_note}
    records = [item for item in records if item.get("track_id") != track_id] + [record]
    after = write_checked(paths.notes, {"version": 1, "overrides": records}, base_rev)
    plan_journal.append(slug, "agent", "set_note_override", {"track_id": track_id}, before, after, author=author)
    return after


def clear_override(slug, track_id, base_rev) -> EffectiveNote:
    paths = plan_paths.resolve(slug)
    before = file_rev(paths.notes)
    records = [item for item in _overrides(slug) if item.get("track_id") != track_id]
    after = write_checked(paths.notes, {"version": 1, "overrides": records}, base_rev)
    plan_journal.append(slug, "agent", "clear_note_override", {"track_id": track_id}, before, after)
    return get_effective(slug, [track_id])[0]
