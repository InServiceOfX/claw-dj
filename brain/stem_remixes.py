"""Saved stem remixes: a vocal-over-instrumental layer Ernest liked, kept for replay.

One readable JSON file per remix under `brain/data/remixes` (gitignored with
the other human decisions). A record holds the name, both tracks, the choices
made on the Stems page (vocal start, bars of instrumental alone, count shift,
ending, tempo mode), the vocal level as it was resolved for that performance,
and the complete layer plan with both beat maps. Replay plays that plan as it
stands: nothing is measured or planned again, so it sounds the same.

A saved remix is decisions and timings, never audio. Nothing here records,
renders, starts playback, or touches Mixxx. These files are his work and
cannot be rebuilt by scanning, so only `save` creates one and only `remove`
deletes one; a name already in use gets a number added, never an overwrite.

    python -m brain.stem_remixes list
    python -m hands.stem_layer --saved-remix brain/data/remixes/<id>.json [--dry-run]
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import math
import os
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

from brain.library import DEFAULT_CRATE_CACHE

RECORD_KIND = "stem_remix"
RECORD_VERSION = 1
PLAN_KIND = "vocal_over_instrumental"
_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,119}")


def remixes_root(root: Path | None = None) -> Path:
    """The explicit root, or brain/data/remixes."""
    return Path(root) if root is not None else DEFAULT_CRATE_CACHE.parent / "remixes"


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def _title(label: str) -> str:
    """The title half of an "Artist — Title" label, without a trailing (Acapella)/(Instrumental)."""
    title = str(label or "").split(" — ", 1)[-1].strip()
    trimmed = re.sub(r"\s*[\(\[][^\)\]]*(a\s*c+ap+el+a|instrumental)[^\)\]]*[\)\]]\s*$", "", title, flags=re.IGNORECASE)
    return trimmed.strip() or title


def default_name(plan: dict) -> str:
    """"<vocal title> over <instrumental title>"."""
    return f"{_title(plan['vocal'].get('label'))} over {_title(plan['bed'].get('label'))}"


def _slug(name: str) -> str:
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")[:80].strip("-")
    return slug or "remix"


def _check_id(remix_id: Any) -> str:
    if not isinstance(remix_id, str) or not _ID.fullmatch(remix_id):
        raise ValueError("that is not a saved remix id")
    return remix_id


def _path(remix_id: str, root: Path | None) -> Path:
    folder = remixes_root(root).resolve()
    path = (folder / f"{_check_id(remix_id)}.json").resolve()
    if path.parent != folder:                                   # never outside the remixes folder
        raise ValueError("that is not a saved remix id")
    return path


def _finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _side(side: dict) -> dict[str, Any]:
    return {key: side.get(key) for key in ("track_id", "label", "separated", "separated_role", "source_track_id")
            if side.get(key) is not None}


def check_plan(plan: Any) -> list[str]:
    """What stops a layer plan from being saved or replayed (empty when it is whole)."""
    if not isinstance(plan, dict) or plan.get("kind") != PLAN_KIND:
        return ["this is not a vocal-over-instrumental layer plan"]
    problems = []
    for key in ("vocal", "bed"):
        side = plan.get(key)
        if not isinstance(side, dict) or not isinstance(side.get("track_id"), str) or not side["track_id"] \
                or not isinstance((side.get("beat_map") or {}).get("beats"), list):
            problems.append(f"the plan's {'vocal' if key == 'vocal' else 'instrumental'} is incomplete")
    for key in ("levels", "tempo", "alignment"):
        if not isinstance(plan.get(key), dict):
            problems.append(f"the plan has no {key}")
    if not _finite(plan.get("resolved_vocal_level_db")):
        problems.append("the plan has no resolved vocal level")
    return problems


def save(name: str, plan: dict, *, root: Path | None = None, completed_at: str | None = None) -> dict[str, Any]:
    """Keep one successful layer as a new saved remix and return its record.

    `plan` is the complete layer plan with `result: {"status": "succeeded",
    "mode": "dry_run" | "live"}` added by whoever saw it succeed; a plan that
    failed, was refused or was never run cannot be saved. The file is written
    to a temporary name in the same folder and then renamed. A name already in
    use gets " 2", " 3", ... (and its id "-2", "-3", ...); nothing is overwritten.
    """
    if not isinstance(name, str) or not name.strip():
        raise ValueError("a saved remix needs a name")
    result = plan.get("result") if isinstance(plan, dict) else None
    if not isinstance(result, dict) or result.get("status") != "succeeded":
        raise ValueError("only a layer that was planned or played successfully can be saved")
    problems = check_plan(plan)
    if problems:
        raise ValueError("this layer cannot be saved: " + "; ".join(problems))
    stored = copy.deepcopy({key: value for key, value in plan.items() if key != "result"})
    folder = remixes_root(root)
    folder.mkdir(parents=True, exist_ok=True)
    base_name, base_id = re.sub(r"\s+", " ", name.strip())[:120], _slug(name)
    used = {str(record.get("name") or "").casefold() for record in _records(root)}
    number = 1
    while True:
        display = base_name if number == 1 else f"{base_name} {number}"
        remix_id = base_id if number == 1 else f"{base_id}-{number}"
        path = _path(remix_id, root)
        if display.casefold() not in used and not path.exists():
            break
        number += 1
    vocal, alignment = stored["vocal"], stored["alignment"]
    record = {
        "kind": RECORD_KIND, "version": RECORD_VERSION, "remix_id": remix_id, "name": display,
        "created_at": _now(), "completed_at": completed_at, "saved_from": result.get("mode"),
        "vocal": _side(vocal), "instrumental": _side(stored["bed"]),
        "vocal_start_seconds": vocal.get("from_seconds") or 0.0, "vocal_end_seconds": vocal.get("to_seconds"),
        "instrumental_only_bars": alignment.get("lead_bars"), "count_shift_beats": alignment.get("count_shift_beats", 0),
        "ending": stored.get("ending", "fade_after_vocal"), "tempo_mode": stored.get("tempo_mode", "match_vocal"),
        # The level that was heard: a calculated one is kept as its number, so a replay sounds the same.
        "vocal_level_db": float(stored["resolved_vocal_level_db"]),
        "vocal_level_source": stored.get("vocal_level_source") or "calculated",
        "playback_bpm": stored.get("playback_bpm"),
        "vocal_tempo_movement_percent": stored.get("vocal_tempo_movement_percent"),
        "instrumental_tempo_movement_percent": stored.get("bed_tempo_movement_percent"),
        "layer_seconds": stored.get("layer_seconds"),
        "plan": stored,
    }
    partial = path.with_name(path.name + ".partial")
    try:
        partial.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
        if path.exists():                                        # lost a race for the name: never overwrite
            raise FileExistsError(path)
        os.replace(partial, path)
    finally:
        if partial.exists():
            partial.unlink()
    return {**record, "path": str(path)}


def read_record(path: Path | str) -> dict[str, Any]:
    """One saved-remix file as it stands. KeyError when it is not there, ValueError when it is not one."""
    path = Path(path)
    try:
        record = json.loads(path.read_text())
    except FileNotFoundError as error:
        raise KeyError(f"no saved remix at {path.name}") from error
    except (OSError, ValueError) as error:
        raise ValueError(f"{path.name} is not a readable saved remix") from error
    if not isinstance(record, dict) or record.get("kind") != RECORD_KIND:
        raise ValueError(f"{path.name} is not a saved remix")
    return {**record, "path": str(path)}


def _records(root: Path | None = None) -> list[dict[str, Any]]:
    try:
        paths = sorted(remixes_root(root).glob("*.json"))
    except OSError:
        return []
    records = []
    for path in paths:
        try:
            records.append(read_record(path))
        except (KeyError, ValueError):
            continue                       # some other JSON file; never touched
    return records


def summary(record: dict) -> dict[str, Any]:
    """A record without its plan, for lists."""
    return {key: value for key, value in record.items() if key != "plan"}


def list_remixes(*, root: Path | None = None) -> list[dict[str, Any]]:
    """Saved remixes, newest first (each without its plan)."""
    records = sorted(_records(root), key=lambda record: (str(record.get("created_at") or ""), record.get("remix_id") or ""),
                     reverse=True)
    return [summary(record) for record in records]


def load(remix_id: str, *, root: Path | None = None) -> dict[str, Any]:
    """The stored decisions and the complete layer plan. Nothing is planned or measured."""
    path = _path(remix_id, root)
    if not path.is_file():
        raise KeyError(f"no saved remix called {remix_id}")
    return read_record(path)


def validate_replay(record: dict, *, index_path: Path | None = None, stems_root: Path | None = None) -> dict[str, Any]:
    """{ok, errors, plan}: whether a saved remix can be replayed right now.

    Checks only that each track's file is still there and that a separated
    part's stems still match its song. No measurement, no Mixxx. `index_path`
    is accepted for callers that have one; the files themselves decide.
    """
    from brain import stem_separation

    plan = record.get("plan") if isinstance(record, dict) else None
    errors = check_plan(plan)
    if errors:
        return {"ok": False, "errors": [f"this saved remix is damaged ({'; '.join(errors)}); save it again from the Stems page"],
                "plan": None}
    for word, side in (("vocal", plan["vocal"]), ("instrumental", plan["bed"])):
        label = side.get("label") or word
        if side.get("separated"):
            source = str(side.get("source_track_id") or "")
            if not os.path.isfile(source):
                errors.append(f"the song behind the separated {word}, {label}, is no longer at its place on disk")
                continue
            try:
                stem_separation.validate_side(side, root=stems_root)
            except stem_separation.StaleStems as error:
                errors.append(str(error))
        elif not os.path.isfile(side["track_id"]):
            errors.append(f"the {word}, {label}, is no longer at its place on disk (is the music drive connected?)")
    return {"ok": not errors, "errors": errors, "plan": plan}


def remove(remix_id: str, *, root: Path | None = None) -> None:
    """Delete only this saved remix's JSON file."""
    path = _path(remix_id, root)
    if not path.is_file():
        raise KeyError(f"no saved remix called {remix_id}")
    read_record(path)                      # refuse to delete a file that is not a saved remix
    path.unlink()


def describe(record: dict) -> str:
    level = record.get("vocal_level_db")
    bpm = record.get("playback_bpm")
    parts = [f"{bpm:.1f} BPM" if _finite(bpm) else None,
             f"vocal {level:+.1f} dB" if _finite(level) else None,
             "instrumental plays out" if record.get("ending") == "play_out" else "fade after the vocal",
             {"match_instrumental": "instrumental's tempo", "compromise": "compromise tempo"}.get(record.get("tempo_mode"), "vocal's tempo")]
    return ", ".join(part for part in parts if part)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="saved remixes, newest first")
    args = parser.parse_args(argv)
    if args.command == "list":
        rows = list_remixes()
        for row in rows:
            print(f"{row['name']}  ({describe(row)})\n    {row['path']}")
        print(f"{len(rows)} saved remix(es) in {remixes_root()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
