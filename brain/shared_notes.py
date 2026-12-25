"""Add the versioned DJ notes (`dj_notes/*.toml`) to the songs in the local library.

    python -m brain.shared_notes status              what is new for the music here
    python -m brain.shared_notes add                 add new and changed notes
    python -m brain.shared_notes remove --only TEXT  take a note out again
    python -m brain.shared_notes order off --plan SLUG --only TEXT
                                                     do not follow an order note in one mix
    python -m brain.shared_notes save                put notes typed here into a file
    python -m brain.shared_notes check               are the files well formed?

A note reaches a song by becoming part of its library DJ note, because that is
what the planner, the agents and the editor already read. It is one line at the
top, ending in a mark that names its file:

    [Ernest 2026-12-24, must] The beat really starts at 0:14 ... cue_seconds=13.54;
    mandatory_start_seconds=13.4 [dj_notes/hip-hop.toml 5c1f09ab]

Whatever a person typed stays below that line, where it wins: the planner takes
the last value it finds. The mark is a digest of the line, so a line edited by
hand is recognised and left alone. The `shared_dj_notes` table remembers what
was added, so a note deleted by hand is not put back, and it holds the order
notes, which belong to no single song.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import tempfile
import time
from collections import Counter
from contextlib import closing
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path

from brain import library_index, note_files
from brain.note_files import Note, NoteBook, Order, Song, SongName, clock

SCHEMA = """CREATE TABLE IF NOT EXISTS shared_dj_notes (
 note_key TEXT NOT NULL,
 track_id TEXT NOT NULL DEFAULT '',
 state TEXT NOT NULL,
 digest TEXT NOT NULL DEFAULT '',
 payload TEXT NOT NULL DEFAULT '',
 changed_at REAL NOT NULL,
 PRIMARY KEY(note_key, track_id))"""

SAVE_FILE = "from-library.toml"

# What a song's state means, in the order a list shows them.
STATES = {
    "new": "new",
    "changed": "changed since it was added",
    "edited": "you edited it here, so it stays as it is",
    "removed": "you took it out here, so it stays out",
    "typed": "already typed here",
    "added": "added",
    "missing": "you do not have this song",
}

# Settings `in_plain_words` puts into words; any other is shown as it is.
_IN_WORDS = {
    "cue_seconds", "trust_cue_seconds", "mandatory_start_seconds", "exit_before_seconds", "mandatory_end_seconds",
    "skip_from_seconds", "skip_to_seconds", "mandatory_skip", "play_through_from_seconds", "play_through_to_seconds",
    "ride_beats", "trust_ride_beats",
}

_LINE = re.compile(r"^(?P<body>.*\S) \[dj_notes/(?P<files>[^\]\s]+) (?P<mark>[0-9a-f]{8})\][ \t]*$", re.M)


@dataclass
class LocalSong:
    """One local file a note belongs to."""

    track_id: str
    artist: str
    title: str
    album: str
    length: float | None
    state: str
    line: str = ""
    # Settings typed here by hand that differ from the note's; they win.
    own_settings: list[str] = field(default_factory=list)


@dataclass
class Item:
    """One versioned note and what this library has of it."""

    key: str
    kind: str  # "song" or "order"
    label: str
    words: str
    strength: str
    by: str
    date: str
    file: str
    does: list[str]
    state: str
    songs: list[LocalSong] = field(default_factory=list)
    other_versions: list[str] = field(default_factory=list)
    only_in: list[str] = field(default_factory=list)


@dataclass
class Report:
    items: list[Item]
    problems: list[str]

    @property
    def counts(self) -> dict[str, int]:
        found = Counter(item.state for item in self.items)
        return {state: found.get(state, 0) for state in STATES}


# --- what a note becomes --------------------------------------------------


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:8]


def _number(value: float) -> str:
    return f"{value:.4f}".rstrip("0").rstrip(".")


def planner_settings(song: Song, shift: float = 0.0) -> list[str]:
    """The settings `brain.build_mix_plan` reads out of a DJ note.

    Times stay as the note gives them (moved by `shift` on another copy): the
    planner puts a start on the nearest beat of this file's own grid. Only 0:00
    must stay exactly there, because the first beat may come later.
    """
    def at(value: float) -> str:
        return _number(max(0.0, value + shift))

    def moved(setting: str) -> str:
        # Every `..._seconds` setting is a place in the song.
        found = re.fullmatch(r"(\w+_seconds)=(\d+(?:\.\d+)?)", setting) if shift else None
        if found is None or found[1] == "cue_seconds" and float(found[2]) == 0:
            return setting
        return f"{found[1]}={at(float(found[2]))}"

    out: list[str] = []
    start = song.newest("start")
    if start is not None:
        out += ["cue_seconds=0", "trust_cue_seconds"] if start == 0 else [f"cue_seconds={at(start)}"]
    limit = song.newest_note("never_before")
    if limit is not None and limit.strength == "must":
        out.append(f"mandatory_start_seconds={at(limit.never_before)}")
    ends = [t for t in (song.newest("leave_by"), song.newest("never_after")) if t is not None]
    if ends:
        out.append(f"exit_before_seconds={at(min(ends))}")
    skip = song.newest_note("skip")
    if skip is not None:
        out += [f"skip_from_seconds={at(skip.skip[0])}", f"skip_to_seconds={at(skip.skip[1])}"]
        if skip.strength == "must":
            out.append("mandatory_skip")
    if (passage := song.newest("play_through")) is not None:
        out += [f"play_through_from_seconds={at(passage[0])}", f"play_through_to_seconds={at(passage[1])}"]
    for note in song.notes:
        out += map(moved, note.settings)
    return list(dict.fromkeys(out))


def note_line(song: Song, shift: float = 0.0) -> str:
    parts = []
    for note in song.notes:
        label = ", ".join(part for part in (" ".join(p for p in (note.by, note.date) if p), note.strength) if part)
        parts.append(f"[{label}] {note.words}")
    body = " ".join([*parts, "; ".join(planner_settings(song, shift))]).strip()
    return f"{body} [dj_notes/{'+'.join(song.files) or 'note'} {_digest(body)}]"


def split_note(text: str) -> tuple[re.Match | None, str]:
    """(the added line, everything typed by hand) of a library DJ note."""
    text = text or ""
    match = _LINE.search(text)
    if match is None:
        return None, text.strip()
    return match, (text[:match.start()] + text[match.end():].lstrip("\n")).strip()


def in_plain_words(song: Song) -> list[str]:
    """What the planner will do with the note, for a person."""
    from brain.build_mix_plan import source_end_limit, track_directives

    settings = planner_settings(song)
    read = track_directives({"dj_notes": "; ".join(settings)})
    out = []
    if read["cue_seconds"] is not None:
        out.append(f"comes in at {clock(read['cue_seconds'])}")
    if read["mandatory_start_seconds"] is not None:
        out.append(f"nothing before {clock(read['mandatory_start_seconds'])}")
    if (end := source_end_limit(read)[0]) is not None:
        out.append(f"out by {clock(end)}")
    if None not in (read["skip_from_seconds"], read["skip_to_seconds"]):
        out.append(f"skips {clock(read['skip_from_seconds'])} to {clock(read['skip_to_seconds'])}")
    if None not in (read["play_through_from_seconds"], read["play_through_to_seconds"]):
        out.append(f"plays {clock(read['play_through_from_seconds'])} to {clock(read['play_through_to_seconds'])} in full")
    if read["ride_beats"] is not None:
        out.append(f"plays {read['ride_beats']} beats before the next blend")
    return out + [setting for setting in settings if setting.partition("=")[0] not in _IN_WORDS]


def order_in_plain_words(order: Order) -> list[str]:
    if order.place:
        where = next(name for name, slot in note_files.PLACES.items() if slot == order.place)
        return [f"plays {where}" if where.startswith("near") else f"plays in the {where}"]
    return ["one after the other, in this order" if order.ordered else "next to each other, in any order"]


# --- what is in the library -----------------------------------------------


def _open(index: Path | None) -> sqlite3.Connection:
    return library_index.connect(index)


def _has_table(db: sqlite3.Connection, name: str) -> bool:
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None


def _remembered(db: sqlite3.Connection) -> dict[tuple[str, str], sqlite3.Row]:
    if not _has_table(db, "shared_dj_notes"):
        return {}
    return {(row["note_key"], row["track_id"]): row for row in db.execute("SELECT * FROM shared_dj_notes")}


def _anchor(title: str) -> str:
    """The longest plain word of a title: a cheap first sieve over a whole library."""
    words = re.findall(r"[A-Za-z0-9]+", note_files.drop_guests(title)) or [title]
    return max(words, key=len).lower()


def _candidates(db: sqlite3.Connection, songs: list[Song]) -> list[sqlite3.Row]:
    anchors = {_anchor(title) for song in songs for title in (song.title, *song.also)}
    if not anchors:
        return []
    sieve = re.compile("|".join(re.escape(word) for word in sorted(anchors)), re.I)
    ids = [
        row[0] for row in db.execute("SELECT track_id, title FROM tracks WHERE available = 1")
        if sieve.search(row[1] or "")
    ]
    rows: list[sqlite3.Row] = []
    for start in range(0, len(ids), 500):
        part = ids[start:start + 500]
        marks = ",".join("?" for _ in part)
        rows += db.execute(
            f"SELECT track_id, artist, title, album, duration_seconds, dj_notes FROM tracks WHERE track_id IN ({marks})",
            part,
        ).fetchall()
    return rows


def _shift(song: Song, row: sqlite3.Row) -> float | None:
    return note_files.shift_for(song, row["artist"] or "", row["title"] or "", row["duration_seconds"])


def _own_settings(typed: str, line: str) -> list[str]:
    from brain.build_mix_plan import track_directives

    mine, note = track_directives({"dj_notes": typed}), track_directives({"dj_notes": line})
    return [
        f"{name}={_number(value) if isinstance(value, float) else value}"
        for name, value in mine.items()
        if value not in (None, False) and note.get(name) not in (None, False, value)
    ]


def _typed_key(song: Song) -> str:
    """Remembers that a song's saved note came from this very library."""
    return f"typed here: {song.key}"


def _local_song(song: Song, row: sqlite3.Row, remembered) -> LocalSong:
    match, typed = split_note(row["dj_notes"])
    from_here = (_typed_key(song), row["track_id"]) in remembered
    if from_here:  # its own text is in the library already; only other notes are news
        song = replace(song, notes=tuple(note for note in song.notes if note.file != SAVE_FILE))
    line = note_line(song, _shift(song, row) or 0.0) if song.notes else ""
    if not song.notes:
        state = "typed" if typed else "removed"
    elif match is not None:
        if match.group(0).strip() == line:
            state = "added"
        else:
            state = "changed" if _digest(match["body"]) == match["mark"] else "edited"
    else:
        state = "removed" if (song.key, row["track_id"]) in remembered else "new"
    return LocalSong(
        track_id=row["track_id"], artist=row["artist"] or "", title=row["title"] or "", album=row["album"] or "",
        length=row["duration_seconds"], state=state, line=line,
        own_settings=_own_settings(typed, line),
    )


def _same_name(song: Song, row: sqlite3.Row) -> bool:
    from brain.mix_order_brief import core_title

    return (
        note_files.plain(note_files.drop_guests(song.artist)) == note_files.plain(note_files.drop_guests(row["artist"] or ""))
        and core_title(song.title) == core_title(row["title"] or "")
    )


def _order_payload(order: Order) -> str:
    return json.dumps(asdict(order), sort_keys=True, ensure_ascii=False)


def _order_from_payload(payload: str) -> Order:
    data = json.loads(payload)
    songs = tuple(SongName(**{**song, "also": tuple(song.get("also") or ())}) for song in data["songs"])
    return Order(**{**data, "songs": songs, "only_in": tuple(data.get("only_in") or ())})


def _song_item(song: Song, rows: list[sqlite3.Row], remembered, matched: set[str]) -> Item:
    locals_ = [
        _local_song(song, row, remembered) for row in rows if _shift(song, row) is not None
    ]
    states = {local.state for local in locals_} or {"missing"}
    newest = song.notes[-1]
    strongest = min((note.strength for note in song.notes), key=note_files.STRENGTHS.index)
    others = [
        f"{row['title']} ({row['album'] or 'no album'}, {clock(row['duration_seconds'], decimals=1)})"
        for row in rows
        if row["track_id"] not in matched and row["duration_seconds"] and _same_name(song, row)
    ]
    return Item(
        key=song.key, kind="song", label=f"{song.artist} — {song.title}",
        words=" ".join(note.words for note in song.notes), strength=strongest, by=newest.by, date=newest.date,
        file="+".join(song.files), does=in_plain_words(song),
        state=next(state for state in STATES if state in states),
        songs=locals_, other_versions=others,
    )


def _order_item(order: Order, remembered) -> Item:
    before = remembered.get((order.key, ""))
    if before is None:
        state = "new"
    elif before["state"] == "removed":
        state = "removed"
    else:
        state = "added" if before["payload"] == _order_payload(order) else "changed"
    arrow = " → " if order.ordered else " + "
    return Item(
        key=order.key, kind="order", label=arrow.join(f"{song.artist} — {song.title}" for song in order.songs),
        words=order.words, strength=order.strength, by=order.by, date=order.date, file=order.file,
        does=order_in_plain_words(order), state=state, only_in=list(order.only_in),
    )


def _report(db: sqlite3.Connection, book: NoteBook) -> Report:
    remembered = _remembered(db)
    rows = _candidates(db, book.songs)
    matched = {
        row["track_id"] for song in book.songs for row in rows if _shift(song, row) is not None
    }
    items = [_song_item(song, rows, remembered, matched) for song in book.songs]
    items += [_order_item(order, remembered) for order in book.orders]
    return Report(items, list(book.problems))


def status(index: Path | None = None, *, directory: Path | None = None) -> Report:
    """Every versioned note and its state in this library. Changes nothing."""
    book = note_files.load(directory)
    with closing(_open(index)) as db:
        return _report(db, book)


# --- changing the library -------------------------------------------------


def _remember(db, key: str, track_id: str, state: str, digest: str = "", payload: str = "") -> None:
    db.execute(
        "INSERT INTO shared_dj_notes VALUES (?,?,?,?,?,?) ON CONFLICT(note_key, track_id) DO UPDATE SET "
        "state=excluded.state, digest=excluded.digest, payload=excluded.payload, changed_at=excluded.changed_at",
        (key, track_id, state, digest, payload, time.time()),
    )


def add(
    keys: list[str] | None = None, *, index: Path | None = None, directory: Path | None = None, dry_run: bool = False,
) -> list[Item]:
    """Add new and changed notes; returns the items it touched.

    With `keys`, only those, and then also one that was taken out before: asking
    for it by name is the way to get it back. A line edited by hand is never
    overwritten; delete it first.
    """
    book = note_files.load(directory)
    wanted = None if keys is None else set(keys)
    with closing(_open(index)) as db:
        # Read and write under one lock, so a note saved meanwhile is not lost.
        db.execute("BEGIN IMMEDIATE")
        try:
            db.execute(SCHEMA)
            report = _report(db, book)
            if wanted is not None and (unknown := wanted - {item.key for item in report.items}):
                raise KeyError(f"no such note: {', '.join(sorted(unknown))}")
            orders = {order.key: order for order in book.orders}
            ready = {"new", "changed"} | ({"removed"} if wanted is not None else set())
            touched = []
            for item in report.items:
                if wanted is not None and item.key not in wanted:
                    continue
                if item.kind == "order":
                    if item.state not in ready:
                        continue
                    payload = _order_payload(orders[item.key])
                    _remember(db, item.key, "", "added", _digest(payload), payload)
                    touched.append(item)
                    continue
                changed = [song for song in item.songs if song.state in ready]
                for song in changed:
                    current = db.execute("SELECT dj_notes FROM tracks WHERE track_id=?", (song.track_id,)).fetchone()
                    typed = split_note(current["dj_notes"])[1]
                    db.execute(
                        "UPDATE tracks SET dj_notes=? WHERE track_id=?",
                        (f"{song.line}\n{typed}" if typed else song.line, song.track_id),
                    )
                    _remember(db, item.key, song.track_id, "added", _digest(song.line))
                if changed:
                    touched.append(item)
        except BaseException:
            db.rollback()
            raise
        if dry_run:
            db.rollback()
        else:
            db.commit()
    return touched


def remove(keys: list[str], *, index: Path | None = None, directory: Path | None = None) -> list[Item]:
    """Take notes out of the library again, and remember not to put them back."""
    book = note_files.load(directory)
    wanted = set(keys)
    with closing(_open(index)) as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            db.execute(SCHEMA)
            report = _report(db, book)
            if unknown := wanted - {item.key for item in report.items}:
                raise KeyError(f"no such note: {', '.join(sorted(unknown))}")
            touched = []
            for item in report.items:
                if item.key not in wanted:
                    continue
                if item.kind == "order":
                    _remember(db, item.key, "", "removed")
                for song in item.songs:
                    if song.state == "typed":
                        continue  # typed here by hand; nothing was added
                    current = db.execute("SELECT dj_notes FROM tracks WHERE track_id=?", (song.track_id,)).fetchone()
                    match, typed = split_note(current["dj_notes"])
                    if match is not None:
                        db.execute("UPDATE tracks SET dj_notes=? WHERE track_id=?", (typed, song.track_id))
                    _remember(db, item.key, song.track_id, "removed")
                touched.append(item)
        except BaseException:
            db.rollback()
            raise
        db.commit()
    return touched


def added_orders(index: Path | None = None) -> list[Order]:
    """The order notes this library has taken on, strongest first."""
    with closing(_open(index)) as db:
        rows = [row for row in _remembered(db).values() if row["state"] == "added" and row["payload"]]
    orders = [_order_from_payload(row["payload"]) for row in rows]
    return sorted(orders, key=lambda order: (note_files.STRENGTHS.index(order.strength), order.date, order.key))


def added_since(when: float, track_ids: list[str], index: Path | None = None) -> int:
    """How many of these songs got a note after `when` (a mix built then does not follow them)."""
    wanted = set(track_ids)
    with closing(_open(index)) as db:
        return sum(
            1 for (_, track_id), row in _remembered(db).items()
            if track_id in wanted and row["state"] == "added" and row["changed_at"] > when
        )


# --- from the library back into a file ------------------------------------


def _split_settings(typed: str) -> tuple[str, str]:
    """(plain words, planner settings) of a note typed as free text."""
    names = sorted(note_files.known_settings(), key=len, reverse=True)
    setting = re.compile(
        rf'\b({"|".join(names)})\b(\s*=\s*(?:"[^"]*"|[+-]?\d+(?:\.\d+)?|[a-z_]+))?', re.I
    )
    settings: dict[str, str] = {}
    for match in setting.finditer(typed):
        value = re.sub(r"^\s*=\s*", "=", match[2] or "")
        settings.pop(match[1].lower(), None)  # the last one is the one the planner uses
        settings[match[1].lower()] = match[1].lower() + value
    words = setting.sub(" ", typed)
    words = words.replace("=", " is ").replace("_", " ").replace("[", "(").replace("]", ")")
    words = re.sub(r"(?:\s*;)+(?=\s*(?:;|$|[.)]))", "", " ".join(words.split()))
    return " ".join(words.split()).strip(" ;"), "; ".join(settings.values())


def _toml_text(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def song_as_toml(artist: str, title: str, album: str, length: float, typed: str) -> str:
    words, settings = _split_settings(typed)
    # Bracketed release tags say how a file was made, not what it is.
    album = re.sub(r"\s*(?:\[[^\]]*\]|\([^)]*\brip\b[^)]*\))", "", album, flags=re.I)
    lines = [
        "[[song]]", f"artist = {_toml_text(artist)}", f"title = {_toml_text(title)}",
        *([f"album = {_toml_text(album)}"] if album else []), f'length = "{clock(length, decimals=1)}"', "",
        "[[song.note]]", f"words = {_toml_text(words or 'Planner settings only.')}",
    ]
    if settings:
        lines.append(f"settings = {_toml_text(settings)}")
    if "Ernest" in typed:
        lines.append('by = "Ernest"')
    if date := re.search(r"\b20\d\d-[01]\d-[0-3]\d\b", typed):
        lines.append(f"date = {date[0]}")
    return "\n".join(lines) + "\n"


SAVE_HEADER = """# Notes that were typed into a song library, written here by
# `python -m brain.shared_notes save`. To change one, change the song's note in
# that library and save again. Notes saved on other computers are kept, and so
# is a [[song.copy]] added here by hand.
"""
COPIES = re.compile(r"(?m)^\[\[song\.copy\]\][ \t]*\n(?:(?!\[\[).*(?:\n|\Z))*")


def _saved_blocks(path: Path) -> list[tuple[Song, str]]:
    """(song, its text) for every entry in the saved file, so an untouched one stays as it is."""
    if not path.exists():
        return []
    blocks = re.split(r"(?m)^(?=\[\[song\]\]\s*$)", path.read_text(encoding="utf-8"))[1:]
    found = []
    for block in blocks:
        book = _parse(block)
        if book.problems or len(book.songs) != 1:
            raise ValueError(f"{path.name} has an entry that cannot be read: {'; '.join(book.problems) or block[:80]}")
        found.append((book.songs[0], block.rstrip("\n") + "\n"))
    return found


def save(*, index: Path | None = None, directory: Path | None = None, dry_run: bool = False) -> list[str]:
    """Put every note typed into this library in `dj_notes/from-library.toml`.

    A note saved before is replaced, notes saved on another computer are kept,
    and nothing is committed. Returns the songs whose entry is new or different.
    """
    directory = Path(directory) if directory is not None else note_files.NOTES_DIR
    path = directory / SAVE_FILE
    with closing(_open(index)) as db:
        rows = db.execute(
            "SELECT track_id, artist, title, album, duration_seconds, dj_notes FROM tracks "
            "WHERE available = 1 AND trim(coalesce(dj_notes, '')) != ''"
        ).fetchall()
        blocks = _saved_blocks(path)
        changed: list[str] = []
        mine: list[tuple[Song, str]] = []
        for row in rows:
            typed = split_note(row["dj_notes"])[1]
            if not typed or not row["duration_seconds"] or not row["artist"] or not row["title"]:
                continue
            text = song_as_toml(row["artist"], row["title"], row["album"] or "", row["duration_seconds"], typed)
            book = _parse(text)
            if book.problems:
                raise ValueError("; ".join(book.problems))
            before = [block for song, block in blocks if _shift(song, row) is not None]
            for block in COPIES.findall("".join(before)):
                text += "\n" + block.rstrip("\n") + "\n"
            book = _parse(text)
            blocks = [(song, block) for song, block in blocks if _shift(song, row) is None]
            blocks.append((book.songs[0], text))
            mine.append((book.songs[0], row["track_id"]))
            if before != [text]:
                changed.append(f"{row['artist']} — {row['title']}")
        if dry_run or not mine:
            return changed
        blocks.sort(key=lambda item: (item[0].artist.lower(), item[0].title.lower(), item[0].length or 0))
        directory.mkdir(parents=True, exist_ok=True)
        path.write_text(SAVE_HEADER + "\n" + "\n".join(block for _, block in blocks), encoding="utf-8")
        with db:
            db.execute(SCHEMA)
            for song, track_id in mine:
                _remember(db, _typed_key(song), track_id, "typed")
    return changed


def _parse(text: str) -> NoteBook:
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / SAVE_FILE).write_text(text, encoding="utf-8")
        return note_files.load(Path(folder))


# --- command line ---------------------------------------------------------


def _plan_ids(slug: str) -> set[str]:
    from brain import plan_paths

    paths = plan_paths.resolve(slug)
    for path in (paths.playlist, paths.selection):
        if path.exists():
            data = json.loads(path.read_text())
            rows = data.get("track_ids", []) if isinstance(data, dict) else data
            return {row["track_id"] if isinstance(row, dict) else row for row in rows}
    return set()


def _matching(items: list[Item], texts: list[str]) -> list[Item]:
    wanted = [note_files.plain(text) for text in texts]
    return [item for item in items if item.key in texts or any(text in note_files.plain(item.label) for text in wanted)]


def _show(report: Report, *, plan: str | None = None) -> None:
    items = report.items
    if plan:
        ids = _plan_ids(plan)
        items = [
            item for item in items
            if item.kind == "order" and (not item.only_in or plan in item.only_in)
            or any(song.track_id in ids for song in item.songs)
        ]
        print(f"Notes for the songs in {plan}:")
    for state, meaning in STATES.items():
        group = [item for item in items if item.state == state]
        if not group:
            continue
        print(f"\n{meaning.capitalize()} ({len(group)})")
        for item in group:
            copies = f", {len(item.songs)} copies" if len(item.songs) > 1 else ""
            print(f"  {item.label}{copies}  [{item.strength}]")
            print(f"      {'; '.join(item.does) or 'words only'}")
            for song in item.songs:
                if song.own_settings:
                    print(f"      your own note wins here: {', '.join(song.own_settings)}")
    for problem in report.problems:
        print(f"\nCannot use: {problem}")


def _count(items: list) -> str:
    return f"{len(items)} note" if len(items) == 1 else f"{len(items)} notes"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    show = commands.add_parser("status", help="what is new for the music here; changes nothing")
    show.add_argument("--plan", help="only the notes for the songs in this mix")
    show.add_argument("--json", action="store_true", help="for an agent: every note with its words")
    put = commands.add_parser("add", help="add new and changed notes to the library")
    put.add_argument("--only", action="append", default=[], metavar="TEXT", help="only notes whose song names contain this")
    put.add_argument("--dry-run", action="store_true", help="say what would be added, change nothing")
    out = commands.add_parser("remove", help="take a note out of the library again")
    out.add_argument("--only", action="append", required=True, metavar="TEXT", help="notes whose song names contain this")
    follow = commands.add_parser("order", help="follow an order note in one mix, or do not")
    follow.add_argument("switch", choices=("on", "off"))
    follow.add_argument("--plan", required=True)
    follow.add_argument("--only", action="append", required=True, metavar="TEXT", help="order notes whose song names contain this")
    keep = commands.add_parser("save", help=f"write notes typed in this library to dj_notes/{SAVE_FILE}")
    keep.add_argument("--dry-run", action="store_true", help="list them, write nothing")
    commands.add_parser("check", help="check the files; needs no library")
    args = parser.parse_args(argv)

    if args.command == "check":
        book = note_files.load()
        print(f"{len(book.songs)} songs and {len(book.orders)} order notes in {note_files.NOTES_DIR.name}/")
        for problem in book.problems:
            print(f"  {problem}")
        return 1 if book.problems else 0
    if args.command == "save":
        saved = save(dry_run=args.dry_run)
        print(f"{'Would save' if args.dry_run else 'Saved'} {len(saved)} new or changed notes in dj_notes/{SAVE_FILE}")
        for label in saved:
            print(f"  {label}")
        return 0
    report = status()
    if args.command == "status":
        if args.json:
            print(json.dumps({"counts": report.counts, "items": [asdict(item) for item in report.items],
                              "problems": report.problems}, indent=2, ensure_ascii=False))
        else:
            _show(report, plan=args.plan)
        return 0
    keys = None
    if args.only:
        chosen = _matching(report.items, args.only)
        if not chosen:
            print(f"No note matches {', '.join(args.only)}.")
            return 1
        keys = [item.key for item in chosen]
    if args.command == "order":
        from brain.plan_bunch_activation import set_order_note

        for item in [item for item in chosen if item.kind == "order"]:
            set_order_note(args.plan, item.key, args.switch == "on", actor="cli")
            print(f"{args.plan} {'follows' if args.switch == 'on' else 'does not follow'}: {item.label}. It counts from the next Build.")
        return 0
    if args.command == "remove":
        touched = remove(keys)
        print(f"Took out {_count(touched)}" + (":" if touched else "."))
    else:
        touched = add(keys, dry_run=args.dry_run)
        print(f"{'Would add' if args.dry_run else 'Added'} {_count(touched)}" + (":" if touched else ". Nothing new."))
    for item in touched:
        print(f"  {item.label}  ({'; '.join(item.does) or 'words only'})")
    if touched and args.command == "add" and not args.dry_run:
        print("Counts from the next Build. A mix that is already built does not change.")
    for problem in report.problems:
        print(f"Cannot use: {problem}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
