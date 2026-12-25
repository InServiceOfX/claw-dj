"""A second, independent opinion on where the bar sits: Beat This! activations.

The planner's own snare read (``brain.onset_analysis``) listens to drum
transients. It is right on most hip-hop and weaker on slow R&B, and when it is
unsure the planner cannot tell a matched blend from one a beat apart. Beat
This! (CPJKU, MIT) is a neural beat and downbeat tracker trained on full mixes.
It makes different mistakes, so the two together are worth more than either.
Scored against 28 seams Ernest judged by ear (2026-12-23), as
``brain.backbeat_check`` uses them: this read calls 22 and is right on all 22
(it abstains on 6); the planner's own read is right on 23 of the 27 it calls.
Where both call a blend together (19) they are right 19 times, and in the two
blends where they disagree this read was the one that matched the ear.

This module only stores and loads the model's framewise output, 50 frames a
second, in one SQLite file beside the library index. ``brain.snare_lattice``
turns frames into a verdict. Nothing here is needed to build or play a mix:
without frames the planner behaves exactly as before.

Computing frames needs PyTorch, which the project environment does not carry.
Run it in a throwaway overlay (first run downloads the model, about 80 MB):

    uv run --with beat-this --with soundfile python -m brain.downbeat_frames --plan <slug>
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import time
import zlib
from contextlib import closing
from pathlib import Path

import numpy as np

FPS = 50.0
SAMPLE_RATE = 22050
INSTALL_HINT = "uv run --with beat-this --with soundfile python -m brain.downbeat_frames --plan <slug>"


def store_path() -> Path:
    """One SQLite file beside the library index. The music volume has 512 KB
    clusters, so a file per song would waste about half a megabyte each."""
    from brain.library_index import current_index_path

    return current_index_path().parent / "downbeat_frames.sqlite3"


def _connect(path: Path | None = None) -> sqlite3.Connection:
    path = Path(path) if path is not None else store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=30.0)
    try:
        db.execute("PRAGMA journal_mode=WAL")  # as the library index beside it
    except sqlite3.Error:
        pass
    db.execute(
        "CREATE TABLE IF NOT EXISTS downbeat_frames ("
        "track_id TEXT PRIMARY KEY, size_bytes INTEGER, mtime_ns INTEGER, analyzed_at REAL, "
        "fps REAL, frames INTEGER, beat BLOB, down BLOB)"
    )
    db.commit()
    return db


def _fingerprint(track_id: str) -> tuple[int, int]:
    stat = os.stat(track_id)
    return int(stat.st_size), int(stat.st_mtime_ns)


def _pack(values) -> bytes:
    return zlib.compress(np.asarray(values, dtype=np.float16).tobytes(), 6)


def _unpack(blob: bytes) -> np.ndarray:
    return np.frombuffer(zlib.decompress(blob), dtype=np.float16).astype(np.float32)


def load(track_id: str, path: Path | None = None) -> tuple[np.ndarray, np.ndarray] | None:
    """(beat logits, downbeat logits) at 50 frames a second, or None.

    Frames made from a file that has since changed are ignored.
    """
    path = Path(path) if path is not None else store_path()
    if not path.exists():
        return None
    try:
        with closing(_connect(path)) as db:
            row = db.execute(
                "SELECT size_bytes, mtime_ns, beat, down FROM downbeat_frames WHERE track_id = ?", (str(track_id),)
            ).fetchone()
        if row is None:
            return None
        if os.path.exists(track_id) and (int(row[0]), int(row[1])) != _fingerprint(track_id):
            return None
        return _unpack(row[2]), _unpack(row[3])
    except (OSError, sqlite3.Error, zlib.error, ValueError):
        return None


def save(track_id: str, beat: np.ndarray, down: np.ndarray, path: Path | None = None) -> None:
    size, mtime = _fingerprint(track_id)
    row = (str(track_id), size, mtime, time.time(), FPS, int(len(beat)), _pack(beat), _pack(down))
    for attempt in (1, 2):
        try:
            with closing(_connect(path)) as db:
                db.execute("INSERT OR REPLACE INTO downbeat_frames VALUES (?,?,?,?,?,?,?,?)", row)
                db.commit()
            return
        except sqlite3.OperationalError:
            # A file just created on the exFAT music volume can report itself
            # read-only to the connection that made it. A fresh connection writes.
            if attempt == 2:
                raise


def missing(track_ids: list[str], path: Path | None = None) -> list[str]:
    return [t for t in track_ids if load(t, path) is None]


def compute(track_ids: list[str], path: Path | None = None, *, progress=print) -> int:
    """Run the model over every song that has no current frames. Returns how many were made."""
    todo = [t for t in missing(track_ids, path) if os.path.exists(t)]
    if not todo:
        return 0
    try:
        import torch
        from beat_this.inference import Audio2Frames
    except ImportError as error:
        raise SystemExit(
            f"Beat This! is not installed in this environment ({error}).\n  Run: {INSTALL_HINT}"
        ) from error
    import librosa

    torch.set_num_threads(max(1, min(4, (os.cpu_count() or 4) // 2)))
    model = Audio2Frames(checkpoint_path="final0", device="cpu")
    made, started = 0, time.time()
    for number, track_id in enumerate(todo, 1):
        try:
            signal, _ = librosa.load(track_id, sr=SAMPLE_RATE, mono=True)
            with torch.no_grad():
                beat, down = model(signal, SAMPLE_RATE)
            save(track_id, beat.cpu().numpy(), down.cpu().numpy(), path)
            made += 1
        except Exception as error:  # one unreadable file must not lose the rest
            progress(f"  skipped {Path(track_id).name}: {error}")
        if progress and (number % 10 == 0 or number == len(todo)):
            progress(f"  downbeat frames: {number}/{len(todo)} songs, {time.time() - started:.0f}s")
    return made


def plan_track_ids(plan_argument: str) -> list[str]:
    """The songs chosen for the plan now, then those of its last Build, each once.

    A song added since the last Build is only in the plan's selection. Until
    2026-12-24 this read the built mix alone, so new songs were measured after
    the Build that needed them: 26 of Ernest's 36 additions that evening.
    """
    from brain import plan_paths
    from brain.playlist import load_selection
    from hands.run_mix_plan import resolve_plan_argument

    given = Path(plan_argument).expanduser()
    folder = given if given.is_dir() else None
    if len(given.parts) == 1 and not given.suffix:
        try:
            folder = plan_paths.resolve(given.name).root
        except (plan_paths.PlanNotFound, ValueError):
            pass
    chosen = load_selection(folder / "selection.json") if folder else []
    if chosen and not (folder / "mix_plan.json").is_file():
        return list(dict.fromkeys(chosen))  # never built yet
    built = json.loads(Path(resolve_plan_argument(plan_argument)).read_text())
    return list(dict.fromkeys([*chosen, *(t["track_id"] for t in built.get("tracks") or [] if t.get("track_id"))]))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plan", help="plan slug, plan folder or mix_plan.json: measure every song in it")
    parser.add_argument("--track", action="append", default=[], help="one audio file; may be repeated")
    parser.add_argument("--status", action="store_true", help="only say how many songs have frames")
    args = parser.parse_args(argv)
    track_ids = list(args.track)
    if args.plan:
        track_ids += plan_track_ids(args.plan)
    if not track_ids:
        parser.error("give --plan or --track")
    lacking = missing(track_ids)
    print(f"{len(track_ids) - len(lacking)} of {len(track_ids)} songs have downbeat frames in {store_path()}")
    if args.status or not lacking:
        return
    made = compute(track_ids)
    print(f"made frames for {made} songs")


if __name__ == "__main__":
    main(sys.argv[1:])
