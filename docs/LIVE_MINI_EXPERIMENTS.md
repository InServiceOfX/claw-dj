# Live mini-experiments

How any agent (Claude Code, Codex, Grok Build, Hermes Agent, or another)
lets Ernest try **one piece of a mix live in Mixxx**, iterate on it with
flags, and keep only what he likes. Story:
[`user_stories/story__live_mini_experiments_on_a_section_of_a_mix.md`](../user_stories/story__live_mini_experiments_on_a_section_of_a_mix.md).

Until the harness has a built-in experiment command, an experiment is a
small Python script built on **`hands/live_kit.py`**, the shared toolkit of
the live moves Ernest has approved (prompt:
`prompts/hands/live_kit_Python.prompt`). Use it instead of copying code
between scripts.

> "It was a lot of FUN to do it like this." (Ernest, 2026-10-02, after nine
> live rounds found the Diana Ross reprise-first handoff)

## When to offer one

Offer an experiment instead of editing the full plan when the idea is new or
uncertain. For example:

- a transition or handoff you want to tune,
- a section to loop or re-enter,
- a layer on 2, 3 or more decks,
- a same-song trick such as the reprise first and then the intro.

A failed experiment is a good result. It costs a minute and leaves the full
mix untouched.

## Hard rules

- **Live only.** Deliver the demo as a JSON plan. Mixxx plays the original
  tracks and performs the transitions during the audition. The demo must
  never activate recording or produce a captured or rendered audio/video file.
- **Never touch the full mix while experimenting.** Don't change plan files,
  notes or `mix_plan.json` until Ernest says he likes the result.
- **Ernest runs it in his own terminal** so Ctrl-C works and he can rerun it
  with different flags. An agent should only start one itself if he asks,
  and should tell him how to stop it.
- **Leave Mixxx as you found it.** Save every control you change and restore
  it in `finally:`, on Ctrl-C too.

## Where scripts live

- **Per-plan scratch:** `brain/data/plans/<slug>/authoring/<name>.py`. It is
  gitignored, next to that plan's data. Use it for each new experiment.
- **Checked-in patterns:** `docs/live_experiments/*.py`. Copy one of
  these to start:
  - [`reprise_to_intro.py`](live_experiments/reprise_to_intro.py):
    a 2-deck same-song handoff with blend or jump mode, a source skip, and a
    full-song play-through, built on `hands.live_kit`. Ernest liked the
    result. Start here.
  - [`three_deck_layer.py`](live_experiments/three_deck_layer.py):
    3 decks at one tempo with per-deck pitch, low EQ, an entry time and
    shift flags. The idea was dropped, but the pattern is sound. It predates
    the toolkit, so it still carries its own helpers.

### What the toolkit gives you (`hands.live_kit`)

| Need | Use |
|---|---|
| Find a song without a drive path | `library_track(artist, title, hint)`, `track_from_library(...)` (grid from the library) |
| Grid beat <-> source seconds | `Track(...).at(beat)`, `.beat_at(seconds)` |
| Refuse playing decks, clean slate, put everything back | `Live.prepare(decks)` ... `finally: live.restore()` |
| Load and cue, tempo, pitch | `live.load(deck, track, beat, bpm=..., pitch=...)`, `live.start(deck)` |
| Timing by play position | `live.wait(deck, seconds)`, `live.automate(clock, track, b0, b1, lanes)` |
| Click-free in/out cuts | `live.cut([(group, key, target), ...])` |
| Skip or re-enter a song without a jump | `same_song_handoff(...)` |
| Blend two decks carrying the same riff | `eq_split_crossover(..., hold_beats=8, cross_beats=8)` |
| Loops, including tuned fractional ones | `exact_loop(live, deck=..., track=..., start_beat=..., beats=31.5)` |
| Bar-by-bar in/out patterns | `play_bar_pattern(...)` |
| Fade a song out gently | `fade_out(live, deck=..., clock_deck=..., clock_track=..., start_beat=...)` (16 counts, linear) |

Find the repo root by walking up to `pyproject.toml` (see the examples), so
a copied script runs from either location.

## Script checklist

1. **Docstring.** Say what plays on which deck, in source times and grid
   beats, plus the run command and the flags.
2. **`--dry-run`.** Print the timeline (cues, entry and handoff times, blend
   end, skips) without connecting to Mixxx. Warn when a distance between two
   positions is not a whole number of bars (multiple of 4 beats), and when a
   handoff runs past a known fade or end.
3. **Refuse to start** if a deck you need is already playing. Check that the
   decks exist (`[Channel3]` needs 4 decks shown in Mixxx).
4. **Clean slate on every used deck:** filter `[QuickEffectRack1_[ChannelN]]
   super1 = 0.5`, EQ `parameter1..3 = 1.0` (Mixxx unity), `pitch_adjust`,
   `volume`, `orientation = 1` (center). An interrupted mix can leave a
   filter closed, which made one experiment sound muffled (2026-10-02).
5. **Find tracks in the library, never by path.** Look up the exact `track_id`
   by artist and title in the library DB (`library_track()` in the patterns).
   When the library holds several copies (Ariana's song is on two deluxe
   editions), pass a folder hint and match the copy in the plan's
   `playlist.json`; the helper refuses to guess.
   A hardcoded `/Volumes/<drive>/...` breaks on other machines and fails
   `tests/test_collection.py` (it scans everything under `brain/`, including
   `authoring/` scripts).
6. **Load and cue** with `hands.run_mix_plan.load_deck(mixxx, deck, path,
   cue_seconds=..., expected_bpm=native_bpm)`. It verifies the cue and sets
   keylock and quantize on. Change tempo with `set_bpm_target`.
7. **Start in phase:** press play about 0.05 s before the target bar of the
   deck already playing, then set `beatsync_phase`. Quantize lands it on the
   beat. Time entries by polling `playposition * duration` against source
   seconds. Don't count beats.
8. **Skips and re-entries** use `beatjump_size` plus `beatjump_forward` or
   `beatjump_backward` with a multiple of 4 beats, so bars carry across.
9. **Blends** move both channel faders **gently**: a steady (linear) ramp
   over about 16 counts or more (`fade_out`, `GENTLE_FADE_BEATS`), never a 4-8
   count move, fading in as well as out, except for beat juggling, deliberate
   cuts and same-song handoffs. `Live.automate` **refuses** a faster fader move
   (`ValueError`) unless you pass `fast=True` with the reason next to it
   (`story__blend_with_gentle_faders_never_fast.md`). Swap bass by moving
   `parameter1` (incoming at 0 until halfway). Treat a zero-length
   blend as an on-beat cut. Never divide by it.
10. **Print a word at each event** (`reprise`, `intro in`, `bass swap`, …) so
   Ernest can tell what he's hearing.

## Make musical choices editable

Put musical choices in the JSON plan for a new demo. Older mini-experiment
scripts expose equivalent flags for these decisions:

| Flag | Why |
|---|---|
| `--handoff-beat` / entry beat | where the change happens, in that source's grid beats |
| `--blend-beats` (0 = cut) | how long the overlap is |
| `--<deck>-shift N` | whole-beat shift of one deck against the bed. Weak snare analysis often leaves the backbeat **one count off**, and `--ariana-shift -1` fixed exactly that |
| `--mode blend\|jump\|…` | two decks versus a jump on one deck |
| pitch / EQ / volume constants or flags | tuning a layer |
| `--no-full-song` | stop shortly after the interesting part, for quick repeats |

Default to the best values found so far, and put them in the docstring with
the date.

## Grid math

`seconds = first_beat_seconds + beat * 60 / bpm`, using the library DB's
`beat_phase` (or `phrases`) row for that exact `track_id`:

```python
from contextlib import closing
from brain import library_index
with closing(library_index.connect(library_index.current_index_path())) as db:
    row = db.execute("SELECT bpm, first_beat_seconds FROM beat_phase WHERE track_id=?", (tid,)).fetchone()
```

Snap Ernest's timestamps to the grid, keep jumps a multiple of 4 beats, and
prefer landing a little early (in the section before) over clipping a vocal
pickup. Live-drummed records can drift from a constant grid over minutes, so
offer a shift flag rather than trusting the grid blindly.

Trust Ernest's timestamps and the DJ notes over synced lyrics. The *I'm
Coming Out* lyric file shows singing in an intro that is instrumental to
0:43.

## Find where a sample comes from (sample-source alignment)

When one record samples, interpolates or remixes another, matching drum counts
is not enough: two decks blend as "the same instrumental" only when both play
**the same bar of the same riff at the same moment**. Measure it instead of
guessing (2026-10-03, Diana Ross *I'm Coming Out* -> *Mo Money Mo Problems*:
after many count-based attempts failed, this found the blend Ernest kept):

1. Decode both files (analysis only; nothing is played or published).
2. Compute chroma (which notes sound, drums mostly ignored) with
   `librosa.feature.chroma_cqt` (hop 512 at 22.05 kHz), normalised per frame.
3. Take the sampling record's sample-only stretch (e.g. Mo Money's intro,
   0:00-0:17.5, before the rap) and slide it across the source song.
4. Try several speed ratios: un-slowed, slowed to the sampling record's BPM, and
   slowed from the source's *live* local tempo. Old samples were usually slowed
   turntable-style. The best mean similarity gives **where** (source second for
   the sample's 0:00) and **how much** it was slowed. Repeats spaced by whole
   phrases (here every 4 bars) confirm it.
5. Blend in **unison**: start the sampling record at that point exactly when the
   source reaches the matched second (quantize off), at the source's live tempo;
   tune one deck so the riff pitches agree (here the source down 0.5 st, keylock
   on); then fade the outgoing deck slowly (Ernest liked 40 counts).

Result for this pair: Mo Money's 0:00 = *I'm Coming Out* 175.59 s (2:55.6), her
reprise at ~110.7 BPM slowed to 104.38 (score 0.953 vs 0.923 un-slowed). Live-drummed
sources drift from a constant Mixxx grid, so measure the source's live tempo
(here 110.73 BPM vs the grid's 109.25) and time the blend by it.

### Pitch: undo a turntable slowdown with keylock OFF

Mixxx's **keylock** (keep the key when the tempo changes) is on for every deck
on Ernest's setup. That is right for ordinary tempo changes, and wrong when a
sampling record is sped back up to its source.

Old samples were usually slowed **turntable-style**: slower *and* lower. Mo Money
plays *I'm Coming Out*'s reprise slowed from 110.73 to 104.38 BPM, which is
-1.02 semitones (`12 * log2(104.38 / 110.73)`). Chroma and the files' tuning agree
on it: the source sits a whole semitone above the sample.

- **With keylock on**, speeding the sampling deck to the source's tempo keeps it
  a semitone low. A pitch_adjust guess (+0.5 st) left the guitars half a
  semitone apart. Keylock was also time-stretching *and* pitch-shifting the
  rhythm guitar, which made it sound tinny.
- **With keylock off and pitch_adjust 0**, the same speed-up raises the pitch by
  exactly the amount the slowdown took away. The sample plays the source's riff
  at its real tempo **and** pitch, with no processing. Run the source deck at
  100% so it isn't processed either.

Ernest, 2026-10-04, on the Mo Money instrumental -> *I'm Coming Out* reprise
unison loop: "immediately with the pitch fix, keylock fix, sounds so much
better." Recipe:
1. Set keylock to 0 on the sampling deck while it still plays near 100%, so
   nothing jumps. Save it so it is restored afterwards.
2. Glide that deck to the source's live tempo. Expect a turntable-style pitch
   rise; do it where it is the only thing playing.
3. Start the source at 100% in unison on the matched bar (quantize off).
4. Nudge the start by ear in milliseconds.

Measure the pitch relation first (beat-synced chroma for the semitone shift,
`librosa.estimate_tuning` for cents) instead of guessing a pitch_adjust.

## The loop

1. The agent writes the script, runs `--dry-run`, and gives Ernest the
   command.
2. Ernest runs variants and reports what he hears, or pastes his terminal.
3. The agent adjusts defaults or adds a flag. Repeat.
4. **When he likes it, record it right away:**
   - **In DJ notes.** About the song in every mix → library note
     (`tracks.dj_notes`). Only this mix → the plan's note overlay. Write it
     as prose:
     - mark it human-verified, with the date,
     - give the source seconds and grid beats,
     - give the exact flags and the script path,
     - list what was tried and rejected.
     Don't write live `key=value` directive tokens unless the planner should
     act on them; the parser reads them anywhere in a note.
   - **In the script.** Make the winners its defaults.
5. **Fold it into the full mix only when Ernest asks.** Use existing
   directives where they fit. When the plan builder can't express the move
   yet (a same-song second-deck re-entry, a third deck), say so and record it
   as a gap in `docs/HANDOFF.md` rather than forcing it.

## Log

| Date | Experiment | Result |
|---|---|---|
| 2026-10-01 | Diana Ross hook over Ariana + Mo Money instrumental (3 decks) | Backbeat one count off; `--ariana-shift -1` fixed it; still dropped. The same shift was carried into the full mix's Ariana layer. |
| 2026-10-02 | *I'm Coming Out*: 2:55 reprise first, then the 0:00 intro on deck 2, then the song with the trumpet solo skipped | **Kept.** `--handoff-beat 368 --blend-beats 4` after nine rounds; recorded in the song's library note. |
| 2026-10-02 | Mo Money segment creative pass (Diana Ross bookends, Ariana in segments) | Diana Ross into Mo Money: an 8-bar loop with a filter thin-out did not work; a long 32-beat blend under her chorus was jumbled and jarring. Ariana 12 beats earlier on the instrumental (`--ariana-shift 12`) with the instrumental under verse 1 and chorus 1 alone: good. Full-range instrumental slam at chorus 2: not good. Gambino in-and-out pattern: in progress. |
| 2026-10-03 | *I'm Coming Out* -> *Mo Money Mo Problems*: riff crossovers, loop-drop, "I'm"-cued 2-deck blends | Did not sound right; loop-drop "sounds terrible" (the 1-bar loop is an effect on its own). **Kept: the unison blend** from sample-source alignment (Mo Money 0:00 = her 2:55.6, 110.73 BPM, her deck -0.5 st, 40-count fade). |
| 2026-11-29 | Strict 8-bar recipe **chorus → intro**: Maxwell *Sumthin' Sumthin'* chorus (3:06.70) → Maxwell *Dancewitme* intro (0:22.13), 32-beat blend | **Liked** ("I really liked this one"). `hands.audition_transition --plan <demos>/8bar-chorus-to-intro --transition 1`; recorded in both library notes. |
| 2026-11-29 | Strict 8-bar recipe **a cappella hook swap**: Majid Jordan *Tea & Coffee* drum-free hook (3:17.94) → Donell Jones *This Luv* 0:00, 32-beat blend | **Liked**, mostly as a move from a soft song with no clear backbeat into a syncopated boom-bap groove. `--plan <demos>/8bar-acapella-hook-swap`; recorded in both library notes. |
| 2026-11-29 | Strict 8-bar recipe **intro loop under entry**: Janet *Go Deep (Timbaland Full Mix)* chorus (2:31.25), its 0:00 intro looped 8 bars → SWV *I'm So Into You (Allstar's Drop Check Dance Mix)* 0:00 | **Off by one count.** Measured: Go Deep's snare is on odd grid beats, SWV's on even ones, so SWV's grid beat 0 is a backbeat. The planner saw the mismatch and withheld the jump because count 1 was unresolved. Rebuilt with the incoming `snare_align` ear override (first pass kept as `mix_plan.pass1-off-by-one.json`): **better**, "this transition and back beat matching is better now". |
| 2026-11-29 | **Tempo ramp** 88 → 93.02 BPM: Chris Brown *Yo (Excuse Me Miss)* instrumental, four-beat loop, 16-count ramp → Aaliyah *Try Again* instrumental, 16-count blend | **Liked.** Beat-1 launch offset +6.1 ms. `docs.live_experiments.tiktok_transitions --plan <demos>/tempo-ramp-88-to-93.json --live`. |
| 2026-11-29 | **Scratch-out**: Biggie *Unbelievable* instrumental → *One More Chance / Stay With Me* instrumental, four-bar blend, two scratch accents | **Liked.** Beat-1 launch offset +20.5 ms. `--plan <demos>/scratch-out-8-bar-intro.json --live`. |
| 2026-11-29 | **Hook swap**: Maxwell *Sumthin' Sumthin'* → *Dancewitme*, incoming under the eight bars before the outgoing chorus, mids then bass traded, 16-count faders | **Liked**, "mostly because backbeat / snare match was good". The first launch missed (−54.6 ms) and the retry (−16.0 ms) started the intro one bar late, so the hook landed a bar after the outgoing chorus downbeat. A retry now enters one bar into the intro and keeps the planned landing; that version is unheard. `--plan <demos>/hook-swap-maxwell.json --live`. |
| 2026-11-29 | **Scratch-out with preview and re-drop**: same Biggie pair; incoming intro cut in for four bars, spin-back, baby scratch, re-drop, then the liked blend and scratches | **Liked** ("I like it"). Launch offsets −2.7 ms, then −39.4 ms (retried a bar later) and +4.4 ms. `--plan <demos>/scratch-out-preview-redrop.json --live`. |
| 2026-11-29 | **Catch and drop**: Majid Jordan *Tea & Coffee* → Donell Jones *This Luv*; two baby scratches of the incoming kick, silent one-bar run-up, drop on the one, 16-count outgoing fade | **Liked** ("i like it"). Launch −31.9 ms, retried a bar later at −5.1 ms. `--plan <demos>/catch-and-drop-this-luv.json --live`. |
| 2026-11-29 | First batch run of seven unheard demos (`play_demos.sh new`) | **Two played, five failed.** Played: the 88 → 100 ramp with cuts (launch −4.6 ms) and the live vocal-over-instrumental layer (snares held within 6 ms); no verdict from Ernest yet. Failed: hook swap (launches −54.6 and −62.5 ms) and loop chops (+246.8 and −35.6 ms) stopped on the launch gate; both plain blends crashed in the duration check (a missing branch, no audible playback); tone play found a `clawdj` binary built before `pitch-play` existed. Fixed the same day: silent tempo alignment, the missing branch, a rebuilt binary, and a whole-audition test for every plan kind. |
| 2026-11-29 | **Live vocal over instrumental** (`hands.stem_layer`, first listen ever): UGK/OutKast *Int'l Players Anthem* a cappella over Wham! *Careless Whisper* instrumental, 75 s | **Liked** ("I really liked #6"), with the vocal to come down slightly. Heard at vocal +2.58 dB over the instrumental; the demo now sets +0.6 dB through `vocal_over_instrumental.py --balance-db` in the demo folder (unheard). Mixxx has since analysed both tracks, so the planner itself would now give +1.93 dB. |
| 2026-11-29 | The same layer with the vocal **7 dB under** the instrumental (`BALANCE_DB=-7.0`, his own choice) | **Liked most:** "this was what I meant by lower the volume of the vocal ... I really like this", "like a remix of the 2 songs and can stand on its own". He asked for the whole vocal track and then the instrumental to its end as its own mix: `play_demos.sh remix-players-anthem-careless-whisper` (about 5 minutes; simulated on the layer tests' fake deck, unheard). The layer feature itself is unchanged: the demo script sets the vocal gain and keeps the performer's final fade and stop away from the instrumental deck. |
| 2026-11-29 | **Full-length remix**: the whole UGK/OutKast a cappella over the *Careless Whisper* instrumental, then the instrumental to its end (`play_demos.sh remix-players-anthem-careless-whisper`) | **Liked at −4 dB** ("it's sounding great"), after −7 and −6 ("the last verse is slightly too soft"). Recorded on request with Mixxx's recorder (`RECORD=1`). The first take showed the instrumental pulled 3% slow once the vocal track ended (performer follows a stopped deck); the demo now holds the tempo from the last word. Product layer not changed. |

## TikTok tempo-ramp and scratch-out demos

[The audition runner](live_experiments/tiktok_transitions.py) executes two
JSON plans with the patched Mixxx control API. With `--live`, it discovers
an existing API or starts `/Applications/Mixxx.app` with the API enabled if
Mixxx is closed. If Mixxx is already open without the API, quit it and rerun
the command. The audition uses a configured Main output and decks 1 and 2. It refuses a
playing deck and replaces a stopped track left by an earlier audition.
It verifies the source fingerprints, checks launch phase while the incoming
deck is inaudible, and restores audio controls when the audition finishes.
Use Ctrl-C to end the audition early.

Run from the repository root:

```sh
.venv/bin/python -m docs.live_experiments.tiktok_transitions --plan ../../Data/Public/Audio/claw-dj-transition-demos/tempo-ramp-88-to-93.json --live
.venv/bin/python -m docs.live_experiments.tiktok_transitions --plan ../../Data/Public/Audio/claw-dj-transition-demos/scratch-out-8-bar-intro.json --live
```

Replace `--live` with `--dry-run` to inspect the cues and validate both source
files without connecting to Mixxx. Use `--port` for a control API port other
than 9995.

- **Tempo ramp.** Chris Brown's EP instrumental of “Yo (Excuse Me Miss)”
  loops a bar of its groove through a 16-count ramp from 88 to 93.02 BPM.
  At the settled tempo, Aaliyah's “Try Again” single instrumental enters at
  its drum arrival for a 16-count blend.
- **Scratch-out.** The “Unbelievable” instrumental from DJ Premier's
  `Unreleased Instrumentals Vol. 7` hands off to the 12-inch “One More
  Chance / Stay With Me” instrumental. After a four-bar blend, two short
  `scratch2` gestures use the outgoing deck's snare while the incoming
  groove continues. Edit the accent beats or gain in its plan.

- **Hook swap** (the drop swap from the tayxsounds note, for hip-hop/R&B).
  `hook-swap-maxwell.json` uses the pair Ernest liked as chorus → intro,
  Maxwell's “Sumthin' Sumthin'” → “Dancewitme”, moved eight bars earlier:
  “Dancewitme” comes up under the last eight bars before the “Sumthin'
  Sumthin'” chorus with no bass and its mids cut, the mids trade at count
  16, the bass trades from count 24, and its hook lands where the outgoing
  chorus would. Both channel faders take 16 counts. Edit `mid_cut`,
  `mid_swap_beat` and `low_swap_beat` in the plan. Liked on 2026-11-29 (see the log).

- **Scratch-out with preview and re-drop** (the first half of Deejay Pryme's
  clip). `scratch-out-preview-redrop.json` is the liked scratch-out plan plus
  `"preview": {"beats": 16, "gain": 0.8}`: the incoming intro is cut in over
  the outgoing record with its bass out and rides four bars, spins back,
  is baby-scratched in during one bar of the outgoing record alone, and
  drops on the one again into the same four-bar blend and scratch window.
  The cut-in and spin-back are deliberate fast fader moves. Liked on
  2026-11-29 (see the log).

- **Catch and drop** (levels 1–2 of DJ Stayhigh's scratch ladder).
  `catch-and-drop-this-luv.json` uses the pair Ernest liked as the a cappella
  hook swap, Majid Jordan's “Tea & Coffee” → Donell Jones's “This Luv”. Over
  the drum-free hook, the first kick of “This Luv” is baby-scratched twice;
  the record then runs up silently for one bar so its phase can be checked,
  and its fader is cut open on the one at full range while “Tea & Coffee”
  fades over 16 counts. Edit `scratch_offsets`, `gain` and `run_up_beats`.
  Liked on 2026-11-29 (see the log).

- **Unheard batch (2026-11-29).** Four more plan kinds in the same runner:
  `long-blend-volume-only-maxwell.json` (`"blend": {"style": "volume_only"}`,
  both faders over 32 counts, no EQ), `bass-swap-janet-swv.json`
  (`"style": "bass_swap"`, incoming up with no bass, the bass trades over
  eight counts around the middle, then the outgoing song fades),
  `tempo-ramp-88-to-100-cuts.json` (a 32-count ramp with `"cuts"`, eighth-note
  fader cuts on the loop from count 24; the runner widens Mixxx's tempo range
  for the run and restores it), and `loop-chops-tea-and-coffee.json`
  (`"chop"`, a one-beat loop of the outgoing vocal cut in on a sixteenth-note
  pattern over the incoming groove; no reverb, which needs a hand-loaded
  effect slot). The SWV plan enters from that file's grid beat 1, the
  one-beat shift Ernest approved by ear.
- **Launch alignment.** Mixxx starts a deck on an audio-buffer boundary, so
  a launch lands anywhere from about −65 to +25 ms against the 30 ms gate.
  The offset is systematic, not reading noise: the same plan gave −54.6 ms
  on its first launch in two separate runs. While the incoming deck is still
  silent the runner now bends its tempo by 6% until it is within 10 ms, and
  only a miss over 120 ms is relaunched on the next bar. Unproven live as of
  2026-11-29. A median-of-five reading alone (tried first) changed nothing.
- **Cheat sheet.** `Data/Public/Audio/claw-dj-transition-demos/README.md` lists every demo as
  its own command, grouped into unheard and liked.
- **All at once.** `Data/Public/Audio/claw-dj-transition-demos/play_demos.sh
  new | liked | all | NAME...` plays demos back to back (add `--dry-run`),
  including first listens of the existing live vocal-over-instrumental layer
  and tone play.

The mounted `USB322FD` disk supplies the original sources. Source
anchors were derived from the exact editions' kick and snare transients.
[Research source notes](research/tiktok-dj-transitions/README.md)
