# Mandatory source audio boundaries

`mandatory_end_seconds=N` in a track's global DJ notes defines an exclusive
source boundary: only samples with source time less than N may be used. It
applies to every plan, agent, renderer, playback rate, fade, and supporting
layer. A plan overlay cannot extend the latest global boundary. `full_track`
means the full **allowed** region. A trusted ride cannot override it.

The planner caps effective duration and reserves the outgoing fade plus four
beats before the boundary. When a ride must shorten, it removes whole bars to
retain the planned backbeat position. An incompatible verified format fails
explicitly instead of claiming that a relocated exit is still verified.

Before connecting to Mixxx, the runner rechecks the current library notes,
including for older built plans. Direct source loads use lossless WAV copies
physically trimmed before the boundary. FFmpeg/ffprobe must be available;
failure refuses playback, without falling back to the uncut file. Copies
live under the system temporary directory's `claw-dj/bounded-audio/`, outside
the repository. Originals and stored library identities are unchanged.

Rendered masters cannot be fixed by trimming their first N seconds: N refers
to the individual recording, not the mix timeline. Their source recipe must
prove that every segment and support loop for the bounded recording respects
N, and the recipe/master hashes must match the playback artifact. Rerender
any noncompliant mix. Arbitrary external players and independent renderers
do not run these checks; agents must carry the rule into their render source
and verify the resulting artifact.

## A softer limit for ending skits: `exit_before_seconds`

`mandatory_end_seconds` is for audio that must never be loaded at all. It is
the wrong tool for a skit at the end of a good song: it makes the runner play
a trimmed copy, and Ernest wants the original file mixed live (2026-11-29,
after seeing a trimmed `.wav` of Biggie's "Warning" load: "not needing to cut
a separate .wav (we should mix live please)"; "softer end of the skit limit
makes sense, we really should be flexible").

`exit_before_seconds=N` in a track's DJ notes says the song must be out
before source time N:

- **Planning is identical to the hard boundary.** The planner caps the
  song's usable length at N, ends the ride and the whole outgoing fade plus
  four beats before it, removes whole bars to keep the count, and refuses a
  cue at or after N. When both notes are present the earlier one applies.
- **Nothing is cut.** The runner loads the original file. No copy is made.
- **A library value travels into every plan** unless the plan states its own
  `exit_before_seconds` (a mix may leave even earlier).
- **An album segue is checked against it** at build: its
  `outgoing_end_seconds` may not be later than N. The segue closes and stops
  the outgoing deck there, which is what actually keeps the skit out.
- **It is not a physical guarantee.** If the runner is killed while the song
  rides, Mixxx plays on into the skit. Use `mandatory_end_seconds` when that
  must be impossible.

First use: The Notorious B.I.G. "Warning" (Ready To Die, The Remaster, track
05), `exit_before_seconds=172.35`. Measured from the file: the beat stops at
2:50.6, "hold on, I hear somebody coming" ends at 2:52.2, the skit starts at
about 2:52.4.

## The start limit: `mandatory_start_seconds`

`mandatory_start_seconds=N` says nothing before source time N ever plays: a
monologue, a skit, a DJ rewind. It holds in every mix, also over a cue the mix
chose itself. The planner brings the song in on the first beat at or after N.
Like `exit_before_seconds` it is planning only: the original file is loaded and
nothing is cut.

For example, 2026-12-24: Jay-Z "Can't Knock The Hustle", 0:42.9 ("ALL the
monologue before, PLEASE remove, please don't play at all. For us the song
starts at 0:42").

## Where the limits are written down

In `dj_notes/`, as `never_before`, `never_after` and `skip` with
`strength = "must"`. `python -m brain.shared_notes add` puts them on the
matching recording in any library, on any drive, so a limit no longer depends
on one computer. Another recording with the same title is left alone.

## Human recording knowledge, 2026-09-20

- Recording: **50 Cent — WHO SHOT YA**, **24 Shots** (2003), track **06**.
- Library directive: **`mandatory_end_seconds=92`**.
- Forbidden interval: **[1:32, end of recording)**, in source time.
- Reason: abrupt beat/instrumental change already audible around 1:33;
  possible poorly spliced tracks (user observation, not independently proven).
- Complete the outgoing fade before 1:32. Overlaying the clean instrumental
  does not permit keeping the forbidden source underneath it.
- The Astra correction uses source end 91.95 seconds, trimmed before rate
  conversion, and shifts subsequent entries by 24 beats at 91.68 BPM.

The note itself is in `dj_notes/who-shot-ya.toml` since 2026-12-24.
Do not apply the cutoff to other recordings solely because the title matches.
