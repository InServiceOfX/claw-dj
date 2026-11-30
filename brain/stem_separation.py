"""Separated stems: any full song split into drums, bass, other and vocals.

Mixxx has no live separation, and Demucs cannot run sample by sample. Ernest's
Mixxx fork does play Native Instruments stem files: a deck that loads one
reports `stem_count` 4 and exposes `[ChannelN_Stem1..4]` `volume` and `mute`.
So a song is separated ahead of the moment it is needed (about a minute on the
CPU), cached as one lossless `.stem.mp4`, and the deck mutes the parts that are
not wanted, live.

The stem file is a cache of source material, never a demo, a mix or a
recording. It lives outside the music library and the repository
(`CLAWDJ_STEMS_DIR`, default `~/Music/claw-dj/stems`) beside a small JSON
record. The original is never modified, and a source whose size or modified
time changes loses its stems. The heavy separator runs as a child process in
its own uv environment (brain/stem_separate_worker.py), so PyTorch and Demucs
stay out of the base install. Nothing here connects to Mixxx.

A separated song is offered as two selectable parts with their own ids:
`separated:vocal:<key>:<source track id>` and `separated:instrumental:...`.

    python -m brain.stem_separation make TRACK_ID
    python -m brain.stem_separation list [--json]
    python -m brain.stem_separation id vocal|instrumental TRACK_ID
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
from collections.abc import Mapping
from contextlib import closing
from pathlib import Path
from typing import Any, Callable

import numpy as np

WORKER = Path(__file__).with_name("stem_separate_worker.py")
STEM_ORDER = ("drums", "bass", "other", "vocals")          # Mixxx stem lanes 1..4, in this order
ROLES = ("vocal", "instrumental")
# True means the lane sounds. A separated vocal keeps only the voice; a separated
# instrumental keeps everything but the voice.
ROLE_MASKS = {
    "vocal": {"drums": False, "bass": False, "other": False, "vocals": True},
    "instrumental": {"drums": True, "bass": True, "other": True, "vocals": False},
}
ROLE_KINDS = {"vocal": "vocals_only", "instrumental": "instrumental_only"}
SYNTHETIC_PREFIX = "separated:"
REPLAYGAIN_REFERENCE_LUFS = -18.0    # ReplayGain 2.0, what Mixxx's own analysis targets
RECORD_VERSION = 2
MAKE_STEMS = "Make stems"            # the page action every refusal names


class SeparationError(RuntimeError):
    pass


class SeparationBusy(RuntimeError):
    """Another song is being separated; one job runs at a time."""


class StaleStems(ValueError):
    """Stems that are missing, damaged, or made from an older version of the song."""


def cache_root(env: Mapping[str, str] | None = None) -> Path:
    """CLAWDJ_STEMS_DIR or ~/Music/claw-dj/stems."""
    env = os.environ if env is None else env
    return Path(env.get("CLAWDJ_STEMS_DIR") or Path.home() / "Music" / "claw-dj" / "stems")


def source_fingerprint(path: Path | str) -> dict[str, int]:
    """{size, mtime_ns} of the source file as it is now."""
    stat = os.stat(path)
    return {"size": int(stat.st_size), "mtime_ns": int(stat.st_mtime_ns)}


def cache_key(track_id: str, fingerprint: Mapping[str, int]) -> str:
    """One cache entry per source path, size and modified time."""
    text = f"{track_id}|{fingerprint['size']}|{fingerprint['mtime_ns']}"
    return hashlib.sha256(text.encode()).hexdigest()[:16]


# --------------------------------------------------------------------------
# ids of the two selectable parts


def synthetic_id(track_id: str, role: str, key: str) -> str:
    if role not in ROLES:
        raise ValueError(f"unknown separated role {role!r}: vocal or instrumental")
    return f"{SYNTHETIC_PREFIX}{role}:{key}:{track_id}"


def is_synthetic(value: Any) -> bool:
    return isinstance(value, str) and value.startswith(SYNTHETIC_PREFIX)


def parse_synthetic_id(value: str) -> dict[str, str] | None:
    """{role, key, source_track_id} of a separated part's id, or None for any other id."""
    if not is_synthetic(value):
        return None
    parts = value[len(SYNTHETIC_PREFIX):].split(":", 2)
    if len(parts) != 3 or parts[0] not in ROLES or not re.fullmatch(r"[0-9a-f]{16}", parts[1]) or not parts[2]:
        return None
    return {"role": parts[0], "key": parts[1], "source_track_id": parts[2]}


def stem_mask(role: str) -> dict[str, bool]:
    return dict(ROLE_MASKS[role])


# --------------------------------------------------------------------------
# the cache


def _safe(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r'[\\/:*?"<>|\x00-\x1f]', " ", text or "")).strip()[:80]


def target_name(track_id: str, key: str, *, artist: str = "", title: str = "") -> str:
    label = " - ".join(part for part in (_safe(artist), _safe(title)) if part) or _safe(Path(track_id).stem)
    return f"{label} [{key[:8]}].stem.mp4"


def _record_path(key: str, root: Path | None = None) -> Path:
    return (root or cache_root()) / f"{key}.json"


def _usable(record: Any, track_id: str, key: str) -> bool:
    return (isinstance(record, dict) and record.get("version") == RECORD_VERSION and record.get("track_id") == track_id
            and record.get("key") == key and list(record.get("stem_order") or ()) == list(STEM_ORDER)
            and bool(record.get("completed_at")) and Path(str(record.get("stem_file") or "")).is_file())


def load_record(track_id: str, *, index_path: Path | None = None, root: Path | None = None) -> dict[str, Any] | None:
    """The current completed record of this exact source file, or None when stems were
    never made, a run failed, the stem file is gone, or the source has changed since."""
    try:
        fingerprint = source_fingerprint(track_id)
        key = cache_key(track_id, fingerprint)
        record = json.loads(_record_path(key, root).read_text())
    except (OSError, ValueError):
        return None
    if not _usable(record, track_id, key) or record.get("source_fingerprint") != fingerprint:
        return None
    return record


def _all_records(root: Path | None = None) -> list[dict[str, Any]]:
    try:
        paths = sorted((root or cache_root()).glob("*.json"))
    except OSError:
        return []
    records = []
    for path in paths:
        try:
            record = json.loads(path.read_text())
        except (OSError, ValueError):
            continue
        if isinstance(record, dict) and isinstance(record.get("track_id"), str):
            records.append(record)
    return records


def current_records(root: Path | None = None) -> dict[str, dict[str, Any]]:
    """{source track_id: record} for every song whose stems are still valid."""
    found: dict[str, dict[str, Any]] = {}
    for stored in _all_records(root):
        record = load_record(stored["track_id"], root=root)
        if record:
            found[record["track_id"]] = record
    return found


def resolve(value: str, *, root: Path | None = None) -> dict[str, Any]:
    """{role, source_track_id, record} for a separated part's id.

    Raises StaleStems, in plain words naming the page action, when the id is
    malformed, the stems are gone, or the song's file changed after they were made.
    """
    parsed = parse_synthetic_id(value)
    if parsed is None:
        raise StaleStems(f"that is not a separated part; choose it again from the Stems lists, or use {MAKE_STEMS}")
    record = load_record(parsed["source_track_id"], root=root)
    if record is None or record["key"] != parsed["key"]:
        name = Path(parsed["source_track_id"]).stem
        raise StaleStems(f"the stems of {name} are missing or were made from an older version of the song: "
                         f"use {MAKE_STEMS} on the Stems page for it again, then choose the part again")
    return {"role": parsed["role"], "source_track_id": parsed["source_track_id"], "record": record}


def validate_side(side: Mapping[str, Any], *, root: Path | None = None) -> None:
    """Check one separated side of a layer plan against the cache as it is now.

    The plan must name its role, the stem file, the source and its fingerprint,
    and a complete mask that agrees with the role. Raises StaleStems otherwise.
    """
    role, label = side.get("separated_role"), side.get("label") or "the separated part"
    mask = side.get("stem_mask")
    if role not in ROLES or not isinstance(mask, Mapping) or list(mask) != list(STEM_ORDER) \
            or dict(mask) != ROLE_MASKS[role]:
        raise StaleStems(f"{label}: the plan does not say plainly which parts of the stem file should sound; "
                         "plan it again from the Stems page")
    record = load_record(str(side.get("source_track_id") or ""), root=root)
    if (record is None or record["stem_file"] != side.get("stem_file") or record["key"] != side.get("cache_key")
            or record["source_fingerprint"] != side.get("source_fingerprint")):
        raise StaleStems(f"{label}: its stems are missing or no longer match the song's file; "
                         f"use {MAKE_STEMS} for the song again, then choose the part again")


# --------------------------------------------------------------------------
# reading one part of a stem file (stream 0 is the whole song, 1..4 the stems)


def part_command(stem_file: str, part: str, *, sr: int) -> list[str]:
    head = ["ffmpeg", "-v", "error", "-i", stem_file]
    tail = ["-f", "f32le", "-ac", "2", "-ar", str(sr), "-"]
    if part == "mix":
        return [*head, "-map", "0:a:0", *tail]
    if part in STEM_ORDER:
        return [*head, "-map", f"0:a:{STEM_ORDER.index(part) + 1}", *tail]
    if part == "instrumental":       # drums + bass + other, summed at their own levels
        return [*head, "-filter_complex", "[0:a:1][0:a:2][0:a:3]amix=inputs=3:normalize=0[bed]", "-map", "[bed]", *tail]
    raise ValueError(f"unknown part {part!r}: mix, instrumental, or one of {', '.join(STEM_ORDER)}")


def load_part_mono(stem_file: str, part: str, *, sr: int = 11025, run=subprocess.run) -> np.ndarray:
    """One part of a stem file as mono float32, on the same clock as its source.

    Left and right are averaged here, as librosa does for an ordinary track, so
    a part's loudness compares directly with a whole file's (ffmpeg's own
    mono downmix reads 3 dB hotter).
    """
    done = run(part_command(stem_file, part, sr=sr), check=True, capture_output=True)
    return np.frombuffer(done.stdout, dtype=np.float32).reshape(-1, 2).mean(axis=1)


def integrated_lufs(stem_file: str, *, run=subprocess.run) -> float | None:
    """EBU R128 integrated loudness of the whole song in a stem file."""
    done = run(["ffmpeg", "-hide_banner", "-nostats", "-i", stem_file, "-map", "0:a:0", "-af", "ebur128",
                "-f", "null", "-"], capture_output=True)
    found = re.findall(r"I:\s+(-?\d+(?:\.\d+)?) LUFS", (done.stderr or b"").decode(errors="replace"))
    return float(found[-1]) if found else None


def write_replaygain_tag(stem_file: str, gain_db: float) -> None:
    """The ReplayGain Mixxx reads when it first meets the file, so its level is known at once."""
    from mutagen.mp4 import MP4, MP4FreeForm

    tags = MP4(stem_file)
    tags["----:com.apple.iTunes:replaygain_track_gain"] = [MP4FreeForm(f"{gain_db:+.2f} dB".encode())]
    tags.save()


def measure_parts(stem_file: str, *, load=load_part_mono) -> dict[str, float]:
    """Gated loudness (dB) of the song, each stem, and the instrumental sum."""
    from brain.stem_layer_plan import gated_loudness_db

    return {part: gated_loudness_db(load(stem_file, part)) for part in ("mix", *STEM_ORDER, "instrumental")}


def _finish(stem_file: str) -> dict[str, Any]:
    extra: dict[str, Any] = {"loudness_db": measure_parts(stem_file)}
    lufs = integrated_lufs(stem_file)
    extra["mix_lufs"], extra["replaygain_db"] = lufs, None
    if lufs is not None:
        gain = round(REPLAYGAIN_REFERENCE_LUFS - lufs, 2)
        try:
            write_replaygain_tag(stem_file, gain)
            extra["replaygain_db"] = gain
        except Exception:                     # the tag is a convenience; the stems are still good
            pass
    return extra


# --------------------------------------------------------------------------
# making stems (the work itself; `start` runs it in the background)


def worker_command(source: str, target: Path, *, title: str = "", artist: str = "") -> list[str]:
    return ["uv", "run", "--quiet", "--script", str(WORKER), source, str(target), f"--title={title}", f"--artist={artist}"]


def separate(track_id: str, *, title: str = "", artist: str = "", root: Path | None = None,
             progress: Callable[[dict], None] | None = None, popen=None,
             finish: Callable[[str], dict] | None = None) -> dict[str, Any]:
    """Make (or reuse) the stems of one song and return its record.

    `progress` receives the worker's phase messages in order. `finish` (stem file
    -> extra record fields) is injectable for tests; by default it measures the
    parts and tags the file with its ReplayGain. The record is written last, to
    a temporary name first, so a stopped run never leaves a record that counts.
    """
    existing = load_record(track_id, root=root)
    if existing:
        return {**existing, "reused": True}
    try:
        fingerprint = source_fingerprint(track_id)
    except OSError as error:
        raise SeparationError(f"the song's file cannot be read: {track_id}") from error
    key = cache_key(track_id, fingerprint)
    root = root or cache_root()
    root.mkdir(parents=True, exist_ok=True)
    target = root / target_name(track_id, key, artist=artist, title=title)
    try:
        try:
            proc = (popen or subprocess.Popen)(worker_command(track_id, target, title=title, artist=artist), stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True)
        except OSError as error:
            raise SeparationError(f"the separator could not start ({error}); it needs uv on the PATH") from error
        result: dict[str, Any] = {}
        for line in proc.stdout:
            try:
                message = json.loads(line)
            except ValueError:
                continue
            if "done" in message:
                result = message
            elif progress:
                progress(message)
        stderr = proc.stderr.read() if proc.stderr else ""
        if proc.wait() != 0 or not result.get("done"):
            detail = result.get("error") or (stderr.strip().splitlines() or ["no output"])[-1]
            raise SeparationError(f"separation failed: {detail}")
        if progress:
            progress({"phase": "measuring"})
        extra = (finish or _finish)(str(target))
        if source_fingerprint(track_id) != fingerprint:
            raise SeparationError("the song's file changed while it was being separated; make its stems again")
        record = {
            "version": RECORD_VERSION, "track_id": track_id, "source_path": track_id,
            "source_fingerprint": fingerprint, "key": key, "stem_file": str(target), "title": title, "artist": artist,
            "stem_order": list(STEM_ORDER), "model": result.get("model"),
            "duration_seconds": result.get("song_seconds"), "residual_db": result.get("residual_db"),
            "took_seconds": result.get("took_seconds"), "completed_at": time.time(), **extra,
        }
        partial = _record_path(key, root).with_suffix(".json.partial")
        partial.write_text(json.dumps(record, indent=1, sort_keys=True))
        os.replace(partial, _record_path(key, root))
    except BaseException:
        for leftover in (target, target.with_name(target.name + ".partial"),
                         _record_path(key, root).with_suffix(".json.partial")):
            try:
                leftover.unlink()
            except OSError:
                pass
        raise
    return {**record, "reused": False}


def remove(track_id: str, root: Path | None = None) -> bool:
    """Delete one song's stem file and record (the source is untouched)."""
    record = load_record(track_id, root=root)
    if not record:
        return False
    for path in (Path(record["stem_file"]), _record_path(record["key"], root)):
        try:
            path.unlink()
        except OSError:
            pass
    return True


# --------------------------------------------------------------------------
# full songs that can be separated


def _library_row(track_id: str, index_path: Path | None) -> dict[str, Any]:
    from brain import library_index

    with closing(library_index.connect(index_path or library_index.current_index_path())) as db:
        row = db.execute(
            "SELECT track_id, title, artist, album, duration_seconds, bpm, key, dj_notes FROM tracks "
            "WHERE available = 1 AND track_id = ?", (track_id,)).fetchone()
    if row is None:
        raise KeyError(f"not an available library track: {track_id}")
    return dict(row)


def _is_full_song(row: Mapping[str, Any]) -> bool:
    from brain.stems import classify_track

    return classify_track(row.get("title") or "", row["track_id"], row.get("dj_notes") or "",
                          row.get("album") or "")["kind"] == "full_mix"


def list_sources(*, search: str = "", index_path: Path | None = None, root: Path | None = None,
                 limit: int = 40) -> list[dict[str, Any]]:
    """Full songs matching every word of `search` (artist, title or album).

    Acapellas and instrumentals are left out: they already are a part. Each row
    says whether the song has current stems (`has_stems`), whether older stems
    exist that no longer match its file (`stale`), and `status`: ready, stale,
    running or missing. Read-only; never starts a separation.
    """
    from brain import library_index

    plain = lambda text: text.lower().replace("'", "").replace("\u2019", "")  # noqa: E731
    words = [word for word in plain(search).split() if word]
    if not words:
        return []
    with closing(library_index.connect(index_path or library_index.current_index_path())) as db:
        rows = db.execute(
            "SELECT track_id, title, artist, album, duration_seconds, bpm, key, dj_notes FROM tracks "
            "WHERE available = 1 AND lower(artist || ' ' || title || ' ' || coalesce(album, '')) LIKE ? "
            "ORDER BY artist, title", (f"%{max(words, key=len)}%",)).fetchall()
    stored = {record["track_id"] for record in _all_records(root)}
    running = _job["track_id"] if _job.get("running") else None
    sources = []
    for row in map(dict, rows):
        hay = plain(f"{row.get('artist') or ''} {row.get('title') or ''} {row.get('album') or ''}")
        if not all(word in hay for word in words) or not _is_full_song(row):
            continue
        record = load_record(row["track_id"], root=root)
        stale = record is None and row["track_id"] in stored
        status = "running" if row["track_id"] == running else "ready" if record else "stale" if stale else "missing"
        sources.append({
            "track_id": row["track_id"], "path": row["track_id"], "artist": row.get("artist") or "",
            "title": row.get("title") or "", "album": row.get("album") or "",
            "bpm": round(float(row["bpm"]), 2) if row.get("bpm") else None, "key": row.get("key"),
            "duration_seconds": row.get("duration_seconds"), "has_stems": record is not None, "stale": stale,
            "status": status,
        })
        if len(sources) >= limit:
            break
    return sources


# --------------------------------------------------------------------------
# the one background job

_lock = threading.Lock()
_job: dict[str, Any] = {"running": False, "track_id": None, "phase": "idle", "progress": None,
                        "progress_lines": [], "completed": False, "record": None, "error": None}
_thread: threading.Thread | None = None
_PHASE_WORDS = {
    "decoding": "reading the song",
    "separating": "separating drums, bass, other and vocals (about a minute for a 5-minute song)",
    "writing": "writing the stem file",
    "measuring": "measuring how loud each part is",
}
_PHASE_PROGRESS = {"starting": 0.0, "decoding": 0.02, "separating": 0.05, "writing": 0.9, "measuring": 0.95}


def status() -> dict[str, Any]:
    """{running, track_id, phase, progress, progress_lines, completed, record, error, ...}."""
    with _lock:
        state = {**_job, "progress_lines": list(_job["progress_lines"])}
    if state["running"] and state.get("phase") == "separating" and state.get("expected_seconds"):
        elapsed = time.time() - float(state.get("separating_since") or time.time())
        state["progress"] = round(min(0.89, 0.05 + 0.84 * elapsed / float(state["expected_seconds"])), 3)
    return state


def start(track_id: str, *, index_path: Path | None = None, root: Path | None = None,
          popen=None, finish: Callable[[str], dict] | None = None) -> dict[str, Any]:
    """Begin separating one full song in the background and return the job status.

    Asking again for the song that is running returns that job. Another song
    while one runs raises SeparationBusy. Raises KeyError for a track that is
    not an available library track and ValueError for one that is not a full song.
    """
    global _thread
    if not isinstance(track_id, str) or not track_id or is_synthetic(track_id):
        raise ValueError("choose one full song to make stems from")
    with _lock:
        if _job["running"]:
            if _job["track_id"] == track_id:
                return {**_job, "progress_lines": list(_job["progress_lines"])}
            raise SeparationBusy(f"stems are being made for {_job.get('label') or 'another song'}; "
                                 "wait for that to finish")
    row = _library_row(track_id, index_path)
    if not _is_full_song(row):
        raise ValueError(f"{row.get('title') or track_id} is already a vocal or an instrumental: "
                         "stems are made from full songs")
    label = f"{row.get('artist') or '?'} — {row.get('title') or Path(track_id).stem}"
    seconds = float(row.get("duration_seconds") or 0)
    with _lock:
        if _job["running"]:
            raise SeparationBusy(f"stems are being made for {_job.get('label') or 'another song'}; wait for that to finish")
        _job.clear()
        _job.update(running=True, track_id=track_id, label=label, phase="starting", progress=0.0,
                    progress_lines=[f"making stems for {label}"], completed=False, record=None, error=None,
                    started_at=time.time(), finished_at=None,
                    expected_seconds=round(seconds / 4) + 15 if seconds else None)

    def note(message: dict) -> None:
        phase = str(message.get("phase") or "")
        with _lock:
            _job["phase"] = phase or _job["phase"]
            _job["progress"] = _PHASE_PROGRESS.get(phase, _job["progress"])
            if phase == "separating":
                _job["separating_since"] = time.time()
            _job["progress_lines"] = (_job["progress_lines"] + [_PHASE_WORDS.get(phase, phase)])[-40:]

    def work() -> None:
        try:
            record = separate(track_id, title=row.get("title") or "", artist=row.get("artist") or "", root=root,
                              progress=note, popen=popen, finish=finish)
            line = ("these stems were already made: " if record.get("reused") else "stems made: ") + record["stem_file"]
            with _lock:
                _job.update(phase="finished", progress=1.0, completed=True, record=record, error=None,
                            progress_lines=(_job["progress_lines"] + [line])[-40:])
        except SeparationError as error:
            with _lock:
                _job.update(phase="failed", completed=False, error=str(error),
                            progress_lines=(_job["progress_lines"] + [str(error)])[-40:])
        except Exception as error:      # noqa: BLE001 - the page must still be told, in plain words
            text = f"making stems stopped before it finished ({type(error).__name__}); no stem file was kept"
            with _lock:
                _job.update(phase="failed", completed=False, error=text,
                            progress_lines=(_job["progress_lines"] + [text])[-40:])
        finally:
            with _lock:
                _job.update(running=False, finished_at=time.time())

    _thread = threading.Thread(target=work, daemon=True)
    _thread.start()
    return status()


def wait(timeout: float | None = None) -> dict[str, Any]:
    """Block until the running job (if any) ends; for the CLI and tests."""
    thread = _thread
    if thread is not None:
        thread.join(timeout)
    return status()


def worker_main(argv: list[str] | None = None) -> int:
    """The separation worker's entry point. It only runs inside the worker's own uv
    environment (`uv run --script brain/stem_separate_worker.py`), where Demucs exists."""
    from brain import stem_separate_worker

    return stem_separate_worker.main(argv)


# --------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    make = sub.add_parser("make", help="separate one library song")
    make.add_argument("track_id")
    listing = sub.add_parser("list", help="songs that have stems")
    listing.add_argument("--json", action="store_true")
    ident = sub.add_parser("id", help="print the id of a song's separated vocal or instrumental")
    ident.add_argument("role", choices=ROLES)
    ident.add_argument("track_id")
    args = parser.parse_args(argv)
    if args.command == "list":
        rows = list(current_records().values())
        if args.json:
            print(json.dumps(rows, indent=1))
        else:
            for row in rows:
                print(f"{row.get('artist') or '?'} — {row.get('title') or Path(row['track_id']).stem}\n    {row['stem_file']}")
            print(f"{len(rows)} song(s) with stems in {cache_root()}")
        return 0
    if args.command == "id":
        record = load_record(args.track_id)
        if not record:
            print(f"[stems] error: no current stems for that song; use {MAKE_STEMS} first", file=sys.stderr)
            return 1
        print(synthetic_id(args.track_id, args.role, record["key"]))
        return 0
    try:
        start(args.track_id)
    except (KeyError, ValueError, SeparationBusy) as error:
        print(f"[stems] error: {error.args[0] if error.args else error}")
        return 2
    seen = 0
    while True:
        state = wait(0.5)
        for line in state["progress_lines"][seen:]:
            print(f"[stems] {line}", flush=True)
        seen = len(state["progress_lines"])
        if not state["running"]:
            break
    if state["error"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
