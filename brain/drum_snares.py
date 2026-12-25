"""Where the snares sit on a beat grid, read from the drums alone.

``brain.snare_lattice`` asks a neural beat tracker where the bar is. It is right
when it is sure, and it says nothing on about a third of the hip-hop blends:
loops without a clear "1", intros, grids that count twice. Take the voice, the
bass and the samples away and the question gets easy again: the snare is the
loud, broad hit that comes without a kick under it.

Separating a whole set would take hours. So only the beats of a blend are
separated, only for the blends the other read cannot call, and what is kept is
three levels per beat, never audio. ``brain.backbeat_check --drums`` does it.

The read speaks ``snare_lattice``'s language: every grid index equal to
``residue`` modulo ``modulus`` carries a snare. ``sureness`` is how clearly the
snare beats stand out from the others (Welch's t). Below ``SURE`` a read
decides nothing, and neither does one that the planner's own sure drum read
contradicts.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import subprocess
import time
from collections.abc import Iterable, Mapping
from contextlib import closing
from pathlib import Path

import numpy as np

WORKER = Path(__file__).with_name("drum_windows_worker.py")
WORKERS = 2                     # side by side, four threads each; a third does not make it faster
SURE = 4.0
WEAK = 1.5                      # a read this faint does not contradict a sure one from the same song
MIN_BEATS = 16
MOST = 0.75                     # of a window's beats must have been measured to read it
FLOOR_DB = 30.0                 # anything quieter than this under the loudest hit counts as silence
NO_DRUMS_DB = -42.0
# A hip-hop or R&B grid this fast may count twice per beat.
FAST_GRID_BPM = 130.0


def window(track_id: str, *, bpm: float, first_beat_seconds: float, start_beat: int, beats: int) -> dict:
    """One stretch of a song's grid, as the worker and the store know it."""
    return {
        "track_id": str(track_id), "bpm": round(float(bpm), 6), "first_beat_seconds": round(float(first_beat_seconds), 6),
        "start_beat": int(start_beat), "beats": int(beats),
    }


def store_path() -> Path:
    from brain.library_index import current_index_path

    return current_index_path().parent / "drum_beats.sqlite3"


def _song(item: Mapping) -> str:
    """The song file as it is now, on this grid. A changed file or grid starts again."""
    stat = os.stat(item["track_id"])
    text = json.dumps([item["track_id"], int(stat.st_size), int(stat.st_mtime_ns), item["bpm"], item["first_beat_seconds"]])
    return hashlib.sha256(text.encode()).hexdigest()[:24]


def _connect(path: Path | None = None) -> sqlite3.Connection:
    path = Path(path) if path is not None else store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=30.0)
    db.execute("CREATE TABLE IF NOT EXISTS drum_beats (song TEXT, beat INTEGER, track_id TEXT, measured_at REAL, "
               "kick REAL, body REAL, snap REAL, PRIMARY KEY (song, beat))")
    db.commit()
    return db


def load(item: Mapping, path: Path | None = None) -> dict | None:
    """Levels for the beats of this window, or None when fewer than most of them were measured.

    Kept by beat, not by window, so a blend moved by a beat or two is still known.
    """
    path = Path(path) if path is not None else store_path()
    first = int(item["start_beat"])
    count = int(item["beats"])
    try:
        if not path.exists():
            return None
        with closing(_connect(path)) as db:
            rows = {row[0]: row[1:] for row in db.execute(
                "SELECT beat, kick, body, snap FROM drum_beats WHERE song = ? AND beat >= ? AND beat < ?",
                (_song(item), first, first + count))}
    except (OSError, sqlite3.Error):
        return None
    if len(rows) < MOST * count:
        return None
    return {name: [rows.get(first + index, (None,) * 3)[lane] for index in range(count)]
            for lane, name in enumerate(("kick", "body", "snap"))}


def save(item: Mapping, levels: Mapping, path: Path | None = None) -> None:
    song, now = _song(item), time.time()
    rows = [(song, int(item["start_beat"]) + index, item["track_id"], now, *values)
            for index, values in enumerate(zip(levels["kick"], levels["body"], levels["snap"], strict=True))]
    for attempt in (1, 2):
        try:
            with closing(_connect(path)) as db:
                db.executemany("INSERT OR REPLACE INTO drum_beats VALUES (?,?,?,?,?,?,?)", rows)
                db.commit()
            return
        except sqlite3.OperationalError:      # a file just created on the exFAT music volume; see downbeat_frames.save
            if attempt == 2:
                raise


def measure(windows: Iterable[Mapping], path: Path | None = None, *, progress=print, popen=subprocess.Popen) -> int:
    """Separate and measure every window that has no levels yet. Returns how many were made."""
    todo = [dict(item) for item in windows if os.path.exists(item["track_id"]) and load(item, path) is None]
    if not todo:
        return 0
    jobs = [{"key": key, **item} for key, item in enumerate(todo)]
    started = time.time()
    children = []
    for lane in range(min(WORKERS, len(jobs))):
        child = popen(["uv", "run", "--quiet", "--script", str(WORKER)], stdin=subprocess.PIPE,
                      stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        child.stdin.write(json.dumps(jobs[lane::WORKERS]))
        child.stdin.close()
        children.append(child)
    made = seen = 0
    try:
        # Lines are read lane by lane in turn; both lanes get the same number of windows, so neither waits long.
        open_lanes = list(children)
        while open_lanes:
            for child in list(open_lanes):
                line = child.stdout.readline()
                if not line:
                    open_lanes.remove(child)
                    continue
                said = json.loads(line)
                seen += 1
                item = todo[said.pop("key")]
                if "error" in said:
                    progress(f"  skipped {Path(item['track_id']).name}: {said['error']}")
                else:
                    save(item, said, path)
                    made += 1
                if seen % 20 == 0 or seen == len(jobs):
                    progress(f"  drums: {seen}/{len(jobs)} windows, {time.time() - started:.0f}s")
    finally:
        for child in children:
            if child.poll() is None and seen < len(jobs):
                child.terminate()
            child.wait()
    if seen < len(jobs):
        progress(f"  drums: {len(jobs) - seen} windows were not measured (is uv installed?)")
    return made


def read(levels: Mapping | None, *, bpm: float, start_beat: int) -> dict | None:
    """The snare lattice of one measured window, in ``snare_lattice.read``'s terms plus ``sureness``."""
    if not levels:
        return None
    kick, body, snap = (np.array([np.nan if v is None else v for v in levels[name]], dtype=float)
                        for name in ("kick", "body", "snap"))
    heard = ~np.isnan(kick)
    if heard.sum() < MIN_BEATS:
        return {"ok": False, "why": "window too short"}
    if max(np.nanmax(body), np.nanmax(snap)) < NO_DRUMS_DB:
        return {"ok": False, "why": "no drums here"}

    def floored(values):
        return np.maximum(values, np.nanmax(values) - FLOOR_DB)

    snare = (floored(snap) + floored(body)) / 2.0
    alone = snare - floored(kick)            # a snare is loud where the kick is not
    index = int(start_beat) + np.arange(len(kick))

    def stands_out(values, these, those) -> float:
        a, b = values[these & heard], values[those & heard]
        if len(a) < 4 or len(b) < 4:
            return 0.0
        return float((a.mean() - b.mean()) / np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b) + 1e-6))

    if bpm >= FAST_GRID_BPM:
        # On a grid that counts twice, one beat in four is the snare and the one two later is the kick.
        at = int(np.argmax([snare[(index % 4 == slot) & heard].mean() for slot in range(4)]))
        over_kick = stands_out(alone, index % 4 == at, index % 4 == (at + 2) % 4)
        over_rest = stands_out(snare, index % 4 == at, index % 2 != at % 2)
        if min(over_kick, over_rest) > 2.0:
            return {"ok": True, "mult": 2, "residue": at, "modulus": 4, "sureness": round(min(over_kick, over_rest), 1)}
    lead = stands_out(alone, index % 2 == 1, index % 2 == 0)
    return {"ok": True, "mult": 1, "residue": 1 if lead > 0 else 0, "modulus": 2, "sureness": round(abs(lead), 1)}


def crack(levels: Mapping | None) -> float | None:
    """How loud the snare's crack is on these beat lines, in dB: the louder of the odd and the even beats."""
    if not levels:
        return None
    snap = np.array([np.nan if v is None else v for v in levels["snap"]], dtype=float)
    sides = [side[~np.isnan(side)] for side in (snap[0::2], snap[1::2])]
    if min(len(side) for side in sides) < MIN_BEATS // 4:
        return None
    return float(max(side.mean() for side in sides))


def sure(found: Mapping | None) -> bool:
    return bool(found and found.get("ok") and found["sureness"] >= SURE)


def one_song(near: Mapping | None, deeper: Mapping | None) -> dict | None:
    """The read to use for one side of a blend, or None.

    ``near`` is the stretch that sounds in the blend. An intro without drums, or
    with a thin loop, says little there; the same song's next stretch on the same
    grid then speaks for it, unless the two hear the snare on different beats.
    """
    if sure(near):
        return dict(near)
    if not sure(deeper):
        return None
    if near and near.get("ok") and near["sureness"] > WEAK \
            and (near["residue"], near["modulus"]) != (deeper["residue"], deeper["modulus"]):
        return None
    return {**deeper, "deeper": True}
