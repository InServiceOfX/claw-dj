# DJ notes

What people heard, kept in git: where a song really starts, what must never
play, which verse to play in full, which songs belong together. Most of it is
Ernest listening by ear.

The library database belongs to one computer and one music drive. These files
are the copy that lasts, and the way a new note reaches another computer,
another agent or another person.

## Pick up new notes

```sh
uv run python -m brain.shared_notes status   # what is new for the music you have
uv run python -m brain.shared_notes add      # add it to your songs
```

The editor does the same under **1 · Curate set → DJ notes from the repo**.

- A note is added only to a song you have, matched by artist, title and
  length (within a third of a second). Another mix, edit or pressing is left
  alone, because the times would be wrong there. `status` lists those.
- At Build, each start goes to the nearest beat on your copy's own beat grid.
- A note goes to the top of the song's DJ note, ending in
  `[dj_notes/<file> <mark>]`. Anything you typed yourself stays below it, and
  your own settings win.
- Adding twice changes nothing. If you edit or delete an added note here, it
  stays the way you left it. `remove` takes one out again.
- Notes reach a mix at the next **Build mix plan**.

## How strictly to follow them

They are strong guidelines. Follow them; break one now and then, for a reason
you can say out loud.

| `strength` | Meaning |
|---|---|
| `must` | Never broken. Its limits hold even where a mix has its own note for the song. |
| `should` | Follow it unless this mix has a good reason not to. The default. |
| `maybe` | A good idea, free to use or not. |

## Write a note

Add it to any `.toml` file here, or start a new file. Then run
`uv run python -m brain.shared_notes check`.

```toml
[[song]]
artist = "The Firm"                 # as tagged in the music file
title = "Executive Decision"
album = "The Album"                 # helps a reader; not used to match
length = "3:43"

[[song.note]]
words = "The beat really starts at 0:14, maybe at 0:13. Please do not mix in the harmony before it."
strength = "must"
start = "0:13.54"
never_before = "0:13.4"
by = "Ernest"
date = 2026-12-24
```

| Field | What the planner does with it |
|---|---|
| `start` | The song comes in here, at the start of the blend. |
| `never_before` | With `must`: nothing before this ever plays. |
| `leave_by` | The blend into the next song is over by then. A mix may choose its own. |
| `never_after` | The same, as a limit. |
| `skip = ["3:23.5", "3:44.5"]` | Jumps over this part. |
| `play_through = ["2:47.2", "3:26.2"]` | Stays on the song until this part is over. |
| `settings` | Other planner settings, listed in `brain/mix_directives.py`. Rarely needed. |
| `measured` | What a measurement added to what was heard. For readers only. |

- `words` come first: say it the way you would to another DJ, close to what was
  said. Plain words only, no planner settings.
- Times are in the song's own file, as `"minutes:seconds"`.
- `also = ["Other Title"]` covers a title that is often tagged differently.
- The same recording on another album usually has another length and starts a
  little earlier or later. Compare the two files, then add that copy. `shift`
  is how many seconds later its music runs:

  ```toml
  [[song.copy]]
  album = "First Round Knock Out"
  length = "4:16.1"
  shift = -0.95
  ```

  Every time in the note moves by that much for that copy.
- A second note on the same song is fine, in any file. The newest one decides.
- Write down only what somebody heard or approved. A guess is not a note.

A note typed in the editor lives only in that computer's library. This writes
all of them to `from-library.toml`, ready to commit:

```sh
uv run python -m brain.shared_notes save
```

Songs that belong together, or in one part of a mix:

```toml
[[order]]
songs = [
  { artist = "Dr. Dre", title = "Deep Cover (feat. Snoop Doggy Dogg)" },
  { artist = "Big Pun", title = "Twinz (Deep Cover 98) feat. Fat Joe" },
]
together = "this order"             # or "any order"
words = "Pair them, with Deep Cover before Twinz most of the time."
by = "Ernest"
date = 2026-12-24

[[order]]
songs = [{ artist = "Jay-Z", title = "Regrets" }]
place = "near the end"              # near the start, first half, middle, second half
words = "Play it towards the end of the mix."
```

These count in every mix that has the songs, on any album or pressing; a remix
or an instrumental is another song. With "any order" the songs are kept as
listed unless a bunch in that mix already ties one of them down. Bunches always
win. `only_in = ["plan-name"]` limits a note to one mix, and the editor can
switch one off for the mix that is open. A song in the list may have `also`,
and `album` where the title alone is not enough ("Album Intro").

Keep music files, file paths and private details out of this folder.
