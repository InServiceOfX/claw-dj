"""Read the versioned DJ notes: `dj_notes/*.toml`, the copy that lives in git.

A library database belongs to one computer and one music drive. What Ernest
heard (where a song really starts, what must never play, which songs belong
together) is worth more than that, and some of it was already lost when the
music moved to another drive. So the notes are plain files that a person or an
agent edits by hand and git keeps. `dj_notes/README.md` explains the format.

This module only reads: it parses the files, checks them, and decides whether
two songs are the same recording. It opens no database and no audio.
`brain.shared_notes` adds the notes to the local library.
"""
from __future__ import annotations

import datetime
import hashlib
import math
import re
import tomllib
import unicodedata
from dataclasses import dataclass, field, replace
from pathlib import Path

NOTES_DIR = Path(__file__).resolve().parents[1] / "dj_notes"

STRENGTHS = ("must", "should", "maybe")
# A time point only fits the file it was heard on. Half a second of length is
# already too much: one album's Deep Cover is 0.5 s shorter than the other's and
# its music runs 0.95 s early, which would miss the bass line it names. A copy
# with another length needs its own `[[song.copy]]` entry.
SAME_LENGTH_SECONDS = 0.35
# `place` in an order note, and the part of the running order it means.
PLACES = {
    "near the start": "near_start",
    "first half": "first_half",
    "middle": "middle",
    "second half": "second_half",
    "near the end": "near_end",
}
TOGETHER = {"any order": False, "this order": True}

_SONG_FIELDS = {"artist", "title", "album", "length", "also", "note", "copy"}
_COPY_FIELDS = {"album", "length", "shift"}
_NOTE_FIELDS = {
    "words", "strength", "by", "date", "start", "never_before", "leave_by", "never_after",
    "skip", "play_through", "settings", "measured",
}
_ORDER_FIELDS = {"songs", "together", "place", "only_in", "words", "strength", "by", "date"}

# Planner settings a note may carry in `settings` besides those
# `track_directives` parses: read by other parts of the planner and the player.
_OTHER_SETTINGS = {
    "mandatory_skip", "track_kind", "mix_opener", "mix_closer",
    "observed_first_verse_start_seconds", "observed_final_verse_end_seconds",
    "observed_rewind_seconds", "recommended_blend_out_seconds",
    "allow_intro_extension", "allow_reentry", "allow_loop",
}


@dataclass(frozen=True)
class Note:
    """One thing somebody heard, about one recording. Times are source seconds."""

    words: str
    strength: str = "should"
    by: str = ""
    date: str = ""
    start: float | None = None
    never_before: float | None = None
    leave_by: float | None = None
    never_after: float | None = None
    skip: tuple[float, float] | None = None
    play_through: tuple[float, float] | None = None
    settings: tuple[str, ...] = ()
    measured: str = ""
    file: str = ""


@dataclass(frozen=True)
class Copy:
    """Another file of the same recording: everything in it comes `shift` seconds later."""

    length: float
    shift: float = 0.0
    album: str = ""


@dataclass(frozen=True)
class Song:
    """Every note about one recording, oldest first."""

    artist: str
    title: str
    album: str = ""
    length: float | None = None
    also: tuple[str, ...] = ()
    notes: tuple[Note, ...] = ()
    copies: tuple[Copy, ...] = ()

    @property
    def key(self) -> str:
        length = clock(self.length, decimals=0) if self.length is not None else "any length"
        return f"{plain(drop_guests(self.artist))} / {plain(drop_guests(self.title))} / {length}"

    @property
    def files(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(note.file for note in self.notes if note.file))

    def newest(self, name: str):
        """The value the most recent note gives, or None when no note has one."""
        values = [(getattr(note, name), note) for note in self.notes if getattr(note, name) not in (None, ())]
        return values[-1][0] if values else None

    def newest_note(self, name: str) -> Note | None:
        notes = [note for note in self.notes if getattr(note, name) not in (None, ())]
        return notes[-1] if notes else None


@dataclass(frozen=True)
class SongName:
    artist: str
    title: str
    also: tuple[str, ...] = ()
    album: str = ""  # only where the title alone is ambiguous, like "Album Intro"


@dataclass(frozen=True)
class Order:
    """Songs that belong together, or a song that belongs in one part of a mix."""

    songs: tuple[SongName, ...]
    ordered: bool = False
    place: str = ""
    only_in: tuple[str, ...] = ()
    words: str = ""
    strength: str = "should"
    by: str = ""
    date: str = ""
    file: str = ""

    @property
    def key(self) -> str:
        """Stable while the words are edited: the songs and the kind of wish name it."""
        kind = f"place:{self.place}" if self.place else ("this order" if self.ordered else "any order")
        songs = [f"{plain(song.artist)}/{plain(song.title)}" for song in self.songs]
        if not self.ordered:
            songs.sort()
        text = "|".join([kind, *songs, *sorted(self.only_in)])
        return "order-" + hashlib.sha256(text.encode()).hexdigest()[:10]


@dataclass
class NoteBook:
    songs: list[Song] = field(default_factory=list)
    orders: list[Order] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)


# --- times ---------------------------------------------------------------

_CLOCK = re.compile(r"^(?:(\d+):)?(\d+):([0-5]?\d(?:\.\d+)?)$")


def seconds(value) -> float:
    """"2:47.5" or plain seconds, as seconds."""
    if isinstance(value, str) and (match := _CLOCK.match(value.strip())):
        hours, minutes, rest = match.groups()
        return round(int(hours or 0) * 3600 + int(minutes) * 60 + float(rest), 4)
    if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0:
        return float(value)
    raise ValueError(f'{value!r} is not a time; write minutes and seconds in quotes, like "2:47.5"')


def clock(value: float, *, decimals: int = 2) -> str:
    """167.2 -> "2:47.2"; the way a person reads a player."""
    total = round(float(value), decimals)
    minutes, rest = divmod(total, 60)
    text = f"{rest:0{3 + decimals if decimals else 2}.{decimals}f}"
    if decimals:
        text = text.rstrip("0").rstrip(".")
        text = text.zfill(2) if "." not in text else text
    return f"{int(minutes)}:{text}"


# --- which songs are the same --------------------------------------------

_GUEST = r"(?:feat|ft|featuring|with)\b\.?"
_GUEST_IN_BRACKETS = re.compile(rf"[(\[]\s*{_GUEST}[^)\]]*[)\]]", re.I)
_GUEST_AT_END = re.compile(r"\s+(?:feat|ft|featuring)\b\.?.*$", re.I)
# Words that name a pressing, not another version of the song. Only order notes
# ignore them: a time point needs the same recording.
_PRESSING = re.compile(
    r"[(\[]\s*(?:the\s+)?(?:album|single|lp|original|main|explicit|clean|dirty|radio|remaster(?:ed)?|bonus|mono|stereo)"
    r"(?:\s+(?:album|version|edit|mix|track|remaster(?:ed)?|\d{4}))*\s*[)\]]",
    re.I,
)


def plain(text: str) -> str:
    """Letters and digits only: "The Notorious B.I.G." and "The_Notorious_BIG" agree."""
    text = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"['`.]", "", text.replace("&", " and "))
    words = re.sub(r"[^a-z0-9]+", " ", text).split()
    return " ".join(words[1:] if len(words) > 1 and words[0] == "the" else words)


def drop_guests(text: str) -> str:
    """The name without its guests: taggers spell those in every possible way."""
    return _GUEST_AT_END.sub("", _GUEST_IN_BRACKETS.sub(" ", str(text or "").replace("_", " ")))


def names(artist: str, title: str) -> set[tuple[str, str]]:
    """Every (artist, title) this tag can stand for.

    A compilation often tags the artist into the title ("Various Artists",
    "Ja Rule - Who Shot Ya"), so that split counts too.
    """
    title = drop_guests(title)
    found = {(plain(drop_guests(artist)), plain(title))}
    if " - " in title:
        left, right = title.split(" - ", 1)
        found.add((plain(left), plain(right)))
    return {(a, t) for a, t in found if a and t}


def shift_for(song: Song, artist: str, title: str, length: float | None) -> float | None:
    """Seconds to add to the note's times in this local file, or None when the note
    was heard on another recording (or on a copy nobody has compared with this one)."""
    wanted = names(song.artist, song.title)
    for other in song.also:
        wanted |= names(song.artist, other)
    if not wanted & names(artist, title):
        return None
    if song.length is None:
        return 0.0
    if length is None:
        return None
    known = [(abs(float(length) - song.length), 0.0)]
    known += [(abs(float(length) - copy.length), copy.shift) for copy in song.copies]
    apart, shift = min(known, key=lambda item: item[0])
    return shift if apart <= SAME_LENGTH_SECONDS else None


def same_recording(song: Song, artist: str, title: str, length: float | None) -> bool:
    return shift_for(song, artist, title, length) is not None


def _loose_names(artist: str, title: str) -> set[tuple[str, str]]:
    found = names(artist, _PRESSING.sub(" ", str(title or "")))
    # "Dr. Dre & Snoop Doggy Dogg" also answers to its first artist.
    first = re.split(r"\s+(?:&|and|x|vs\.?)\s+|,", drop_guests(artist), maxsplit=1, flags=re.I)[0]
    return found | ({(plain(first), t) for _, t in found} if plain(first) else set())


def same_song(name: SongName, artist: str, title: str, album: str = "") -> bool:
    """Is this the song an order note means, on any album or pressing?

    A remix, an instrumental or an a cappella is another song here: which one
    belongs beside its neighbour is a different choice.
    """
    if name.album and plain(name.album) not in plain(album):
        return False
    local = _loose_names(artist, title)
    return any(_loose_names(name.artist, wanted) & local for wanted in (name.title, *name.also))


def songs_here(order: Order, rows: list[dict]) -> tuple[dict[str, str], list[str]]:
    """Which songs of an order note are among these rows: ({track_id: the title the
    note uses}, the titles that are not here). The first row that fits is taken."""
    here: dict[str, str] = {}
    absent: list[str] = []
    for name in order.songs:
        found = next((
            row["track_id"] for row in rows if row["track_id"] not in here
            and same_song(name, row.get("artist") or "", row.get("title") or "", row.get("album") or "")
        ), None)
        if found is None:
            absent.append(name.title)
        else:
            here[found] = name.title
    return here, absent


# --- the files -----------------------------------------------------------


def known_settings() -> frozenset[str]:
    from brain.build_mix_plan import track_directives

    return frozenset(track_directives({"dj_notes": ""})) | _OTHER_SETTINGS


def _words(value, name: str) -> str:
    """Plain language only. The planner searches the whole note for its settings,
    and a sentence that quotes one would switch it on."""
    text = " ".join(str(value or "").split())
    if "=" in text or re.search(r"[A-Za-z0-9]_[A-Za-z0-9]", text):
        raise ValueError(f"`{name}` is for plain words; planner settings go in `settings`")
    if "[" in text or "]" in text:
        raise ValueError(f"`{name}` cannot contain square brackets; use round ones")
    return text


def _settings(value) -> tuple[str, ...]:
    parts = tuple(" ".join(part.split()) for part in str(value or "").split(";") if part.strip())
    allowed = known_settings()
    for part in parts:
        name, _, given = part.partition("=")
        if name.strip().lower() not in allowed:
            raise ValueError(f"`settings` names {name.strip()!r}, which the planner does not know")
        if "=" in part and not re.fullmatch(r'[+-]?\d+(?:\.\d+)?|[a-z_]+|"[^"\[\]]+"', given.strip(), re.I):
            raise ValueError(f"`settings` has {part!r}, which is not a value the planner can read")
    return tuple(part.replace(" ", "") if '"' not in part else part for part in parts)


def _pair(value, name: str) -> tuple[float, float] | None:
    if value is None:
        return None
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError(f'`{name}` needs two times, like ["3:23.5", "3:44.5"]')
    first, last = seconds(value[0]), seconds(value[1])
    if last <= first:
        raise ValueError(f"`{name}` ends before it starts")
    return first, last


def _known_fields(entry: dict, allowed: set[str], what: str) -> None:
    unknown = sorted(set(entry) - allowed)
    if unknown:
        raise ValueError(f"unknown {what} field {', '.join(repr(name) for name in unknown)}")


def _date(value) -> str:
    if value is None or value == "":
        return ""
    if isinstance(value, datetime.date):
        return value.isoformat()[:10]
    return datetime.date.fromisoformat(str(value)).isoformat()


def _strength(value) -> str:
    value = "should" if value is None else str(value).strip().lower()
    if value not in STRENGTHS:
        raise ValueError(f"`strength` is one of {', '.join(STRENGTHS)}, not {value!r}")
    return value


def _read_note(entry: dict, length: float | None, file: str) -> Note:
    _known_fields(entry, _NOTE_FIELDS, "note")
    time = {
        name: seconds(entry[name]) if entry.get(name) is not None else None
        for name in ("start", "never_before", "leave_by", "never_after")
    }
    note = Note(
        words=_words(entry.get("words"), "words"),
        strength=_strength(entry.get("strength")),
        by=_words(entry.get("by"), "by"),
        date=_date(entry.get("date")),
        skip=_pair(entry.get("skip"), "skip"),
        play_through=_pair(entry.get("play_through"), "play_through"),
        settings=_settings(entry.get("settings")),
        measured=_words(entry.get("measured"), "measured"),
        file=file,
        **time,
    )
    if not note.words:
        raise ValueError("a note needs `words`: say it the way you would to another DJ")
    if note.never_before is not None and note.start is None:
        raise ValueError("`never_before` needs a `start`: say where to come in instead")
    if note.start is not None and note.never_before is not None and note.start < note.never_before:
        raise ValueError("`start` is before `never_before`")
    ends = [t for t in (note.leave_by, note.never_after) if t is not None]
    if note.start is not None and ends and note.start >= min(ends):
        raise ValueError("`start` is after the song has to be out")
    times = [t for t in (*time.values(), *(note.skip or ()), *(note.play_through or ())) if t is not None]
    if times and length is None:
        raise ValueError("a note with times needs the song's `length`, so it is only used on that recording")
    if times and max(times) > length + SAME_LENGTH_SECONDS:
        raise ValueError(f"a time in this note is past the end of the song ({clock(length)})")
    return note


def _read_song(entry: dict, file: str) -> Song:
    _known_fields(entry, _SONG_FIELDS, "song")
    artist, title = str(entry.get("artist") or "").strip(), str(entry.get("title") or "").strip()
    if not artist or not title:
        raise ValueError("a song needs `artist` and `title`, spelled as in your music files")
    length = seconds(entry["length"]) if entry.get("length") is not None else None
    notes = entry.get("note") or []
    if not isinstance(notes, list) or not notes:
        raise ValueError("a song needs at least one [[song.note]]")
    return Song(
        artist=artist, title=title, album=str(entry.get("album") or "").strip(), length=length,
        also=tuple(str(item) for item in entry.get("also") or ()),
        notes=tuple(_read_note(note, length, file) for note in notes),
        copies=tuple(_read_copy(copy, length) for copy in entry.get("copy") or ()),
    )


def _read_copy(entry: dict, length: float | None) -> Copy:
    _known_fields(entry, _COPY_FIELDS, "copy")
    if length is None or entry.get("length") is None:
        raise ValueError("a [[song.copy]] needs its own `length`, and so does the song")
    shift = entry.get("shift", 0.0)
    if isinstance(shift, bool) or not isinstance(shift, (int, float)) or not math.isfinite(shift):
        raise ValueError("`shift` is the number of seconds later this copy runs, like -0.95")
    return Copy(length=seconds(entry["length"]), shift=float(shift), album=str(entry.get("album") or "").strip())


def _read_order(entry: dict, file: str) -> Order:
    _known_fields(entry, _ORDER_FIELDS, "order")
    songs = []
    for item in entry.get("songs") or []:
        if not isinstance(item, dict) or not item.get("artist") or not item.get("title"):
            raise ValueError("every song in `songs` needs `artist` and `title`")
        _known_fields(item, {"artist", "title", "also", "album"}, "song")
        songs.append(SongName(
            artist=str(item["artist"]).strip(), title=str(item["title"]).strip(),
            also=tuple(str(title) for title in item.get("also") or ()), album=str(item.get("album") or "").strip(),
        ))
    place, together = entry.get("place"), entry.get("together")
    if place is not None and place not in PLACES:
        raise ValueError(f"`place` is one of {', '.join(PLACES)}, not {place!r}")
    if together is not None and together not in TOGETHER:
        raise ValueError(f"`together` is one of {', '.join(TOGETHER)}, not {together!r}")
    if place and (together or len(songs) != 1):
        raise ValueError("`place` is for one song; use a second [[order]] to keep songs together")
    if not place and len(songs) < 2:
        raise ValueError("an order note needs two or more songs, or one song and a `place`")
    order = Order(
        songs=tuple(songs), ordered=bool(TOGETHER.get(together, False)), place=PLACES.get(place, ""),
        only_in=tuple(str(slug) for slug in entry.get("only_in") or ()),
        words=_words(entry.get("words"), "words"), strength=_strength(entry.get("strength")),
        by=_words(entry.get("by"), "by"), date=_date(entry.get("date")), file=file,
    )
    if not order.words:
        raise ValueError("an order note needs `words`")
    return order


def _merge(songs: list[Song]) -> list[Song]:
    """One Song per recording. The same song may be noted in several files; its
    notes line up by date, so the newest one decides."""
    merged: list[Song] = []
    for song in songs:
        for index, known in enumerate(merged):
            if song.length == known.length or (
                song.length is not None and known.length is not None
                and abs(song.length - known.length) <= SAME_LENGTH_SECONDS
            ):
                if same_recording(known, song.artist, song.title, song.length):
                    merged[index] = replace(
                        known, album=known.album or song.album,
                        also=tuple(dict.fromkeys((*known.also, *song.also))),
                        notes=(*known.notes, *song.notes), copies=(*known.copies, *song.copies),
                    )
                    break
        else:
            merged.append(song)
    return [replace(song, notes=tuple(sorted(song.notes, key=lambda note: note.date))) for song in merged]


def load(directory: Path | None = None) -> NoteBook:
    """Every note in the folder. A broken entry is reported and left out; it never
    hides the good ones beside it."""
    directory = Path(directory) if directory is not None else NOTES_DIR
    book = NoteBook()
    songs: list[Song] = []
    seen_orders: dict[str, Order] = {}
    for path in sorted(directory.glob("*.toml")) if directory.is_dir() else []:
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
        except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
            book.problems.append(f"{path.name}: cannot be read: {error}")
            continue
        for name in sorted(set(data) - {"song", "order"}):
            book.problems.append(f"{path.name}: unknown section {name!r}; use [[song]] or [[order]]")
        for kind, read, into in (("song", _read_song, songs), ("order", _read_order, None)):
            entries = data.get(kind) or []
            if not isinstance(entries, list):
                book.problems.append(f"{path.name}: write [[{kind}]] with two brackets")
                continue
            for number, entry in enumerate(entries, 1):
                try:
                    item = read(entry, path.name)
                except (ValueError, TypeError) as error:
                    label = " — ".join(str(entry.get(k)) for k in ("artist", "title") if entry.get(k))
                    book.problems.append(f"{path.name}, {kind} {number}{f' ({label})' if label else ''}: {error}")
                    continue
                if into is not None:
                    into.append(item)
                elif item.key not in seen_orders or item.date >= seen_orders[item.key].date:
                    seen_orders[item.key] = item
    book.songs = _merge(songs)
    book.orders = list(seen_orders.values())
    return book
