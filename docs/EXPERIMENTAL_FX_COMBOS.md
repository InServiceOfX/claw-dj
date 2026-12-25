# Experimental Phil Harris combos — audition guide

## Cheat sheet — combo 1 as a blend: Ernest's pick (2026-12-24)

> "this sounds like fire and is fantastic" ... "please help me remember these
> options!" ... "they serve as highly suggested guidelines"

```sh
.venv/bin/python -m hands.audition_transition \
  --plan experiment-christina-milian-cool-dre-say-i-etc --transition 3 \
  --incoming-lead-beats 32 --incoming-fade-beats 32 --fx-lead-beats 24 \
  --fx-wet .75 --fx-feedback .60
```

What that plays, in beats: deck 2 enters and rises over 32; deck 1 stays at
full for the first 16, its Echo and high-pass come on after 8, and it leaves
over the last 16.

These settings are saved in the Say I plan (transitions 3 and 4), so those need
no flags. The flags are for trying something else on a saved transition, or his
setting on a combo 1 transition that does not have it yet. On any ordinary blend,
`--combo1` plays it as combo 1 with his setting. Forgot them? They are the last
lines of `.venv/bin/python -m hands.audition_transition --help`.

Every count below is beats back from the moment deck 1 is gone; its fade is
the last 16.

| Turn this | To change | Range | **His pick** |
|---|---|---|---|
| `--fx-lead-beats` | when the Echo starts (above 16: deck 1 still at full) | 4 to 48 | **24** |
| `--incoming-lead-beats` | when deck 2 comes in; above 16 also holds deck 1 at full that much longer | 0 to 48, in fours above 16 | **32** |
| `--incoming-fade-beats` | how slowly deck 2 rises | 16 to 64 | **32** |
| `--fx-wet` | how loud the Echo is | 0 to .75 | **.75** |
| `--fx-feedback` | how long the repeats last | 0 to .65 | **.60** |
| `--fx-filter-rise-beats` | how slowly deck 1's bass is taken away | 1 to 64, not above `--fx-lead-beats` | 4 (left alone) |

- Heard and liked on six pairs: Say I 3, where he tuned it, and all five in the
  anthology ("even where it's not perfect, it's fine, largely because the
  backbeat matching is great", 2026-12-24). So the backbeat comes first: check
  the pair with `brain.backbeat_check` before the Echo.
- Start from these numbers for any combo 1 blend and change one only for a
  reason the records give: a song that fades out on its own, a verse, a quiet
  passage.
- Not liked, same pair, same evening: deck 2 up with the Echo only in the last
  8 beats of deck 1's fade (`--incoming-lead-beats 16` or `24` alone). Mixxx
  feeds a deck's Echo from behind its channel fader, so there it is buried.
- For a new pair, choose the start beat first and leave the numbers alone:
  keep deck 1's own fade-out and its last words clear of the Echo's start,
  keep the two loops and count 1 in step, and let deck 2's beat or verse
  arrive as deck 1 is gone. How that was done for six pairs:
  [2026-12-24 night request](requirements/requests/2026-12-24-combo1-ernest-pick-in-the-plans.md).
- The audition prints where the Echo switches on and where both faders stand
  then. Those are positions, not loudness.
- Rebuild the player with `-p clawdj-cli`; `-p clawdj` builds only the library.

Numbers, silent runs and limits:
[2026-12-24 evening request](requirements/requests/2026-12-24-combo1-echo-while-held.md).

## To try: the old voice over the new beat (2026-12-25, not heard yet)

From two TikTok clips Ernest sent. The new song comes in under the old one, the
old drums, bass and music leave, the old voice rides the new beat for a few bars,
then it goes out through the Echo of combo 1. An audition only: no plan changes.

```sh
.venv/bin/python -m hands.audition_transition --plan hip-hop-anthology-vol-01 \
  --transition 143 --voice-lead-beats 32 --start-beat 275
```

AZ feat. SWV, Hey AZ → A Tribe Called Quest, The Pressure. The first time, the old
song is separated into voice, drums, bass and music (about a minute, once per song).

| Turn this | To change | Range | Starts at |
|---|---|---|---|
| `--voice-lead-beats` | how long the voice stays after its band is gone | 8 to 32 | 32 above |
| `--band-fade-beats` | how gently the old drums, bass and music leave | 4 to 16 | 8 |
| `--start-beat` | on which beat of the old song the new one comes in (whole bars; it names the nearest that keep the backbeat) | | 275 above |
| `--fx-lead-beats` | when the Echo comes on; 16 keeps the words dry until the voice starts to fade | 4 to 48 | 24 |
| `--fx-wet`, `--fx-feedback` | how loud the Echo on the voice is, how long it repeats | 0 to .75, 0 to .65 | .75, .60 |

- This pair and the second one below ran from start to finish on the decks,
  silently: every part, fader and the Echo moved on its beat, and the two songs
  stayed locked. How it sounds is open.
- Any ordinary blend can be tried this way. `--combo1` alone plays it as combo 1
  with Ernest's setting and no voice part.
- Pick the pair by key first, then tempo, then the backbeat; the new song needs a
  stretch without a voice of its own. A second pair to try: 167 with
  `--voice-lead-beats 16 --start-beat 276`.
- Rules and limits:
  [2026-12-25 request](requirements/requests/2026-12-25-voice-over-the-next-beat.md).

## 2026-12-24 — Combo 1 on five anthology transitions (heard, all liked)

**No longer in the mix.** Each joined two versions of one song, Ernest took the
duplicates out, and the anthology built that night from 224 songs holds no combo.
The numbers below belong to the version before it, kept in the workspace's
`Data/claw-dj-backups/hip-hop-anthology-vol-01-with-combos-2026-12-24-evening/`.

At Ernest's word combo 1 was put inside five blends of
`hip-hop-anthology-vol-01`:
36 (Right Back At You → Freestyle), 52 (Life's A Bitch → Arsenal Mix),
53 (Arsenal Mix → Remix), 68 (Crush On You → the Lil Doug version) and
99 (About Me → About Me (Original)).

- **Re-timed the same night to his setting** (cheat sheet above). They start
  on beats 383, 264, 209, 352 and 288 of the outgoing song; each keeps its
  incoming cue. The first version, that morning, had the Echo on the last 8
  counts of the exit, where it is buried.
- 53 used to put the new song's count 1 on the old one's count 3; it now lines
  up. 99 used to sit 12 beats off the loop both versions share.
- The decks are tempo-matched and beat-locked once (`tempo_lock`,
  `phase_lock`). Silent measurement: 0.00 ms between them through all five.
- The old blend is kept in each event as `fx_combo_fallback`. In a full run
  (`--combo-failure continue`, the default) a combo that cannot run plays that
  blend on its planned beat, and a combo problem at start-up only prints a
  warning. An audition still stops on a failure.
- A run may now hold twelve handoffs (it was two).
- A handoff gets eight beats to prepare (it was two). His first try of 36
  stopped with "source-clock fade anchor already missed": the last checks take
  about 1.1 s, longer when the songs must come from the drive.
- To use the setting on another pair, try it with `--combo1` first.
- `python -m brain.backbeat_check --plan <slug>` now checks these blends too.
- A mix or audition started within about two seconds of another song used to
  lose its combos, because Mixxx was still showing that song's name in its
  window title. Fixed 2026-12-24.

Pressing Build on a plan loses hand edits, combos included. Why each
start beat, and what was measured:
[2026-12-24 night request](requirements/requests/2026-12-24-combo1-ernest-pick-in-the-plans.md).
How a long set carries a combo, and the two failures that were forced:
[2026-12-24 anthology request](requirements/requests/2026-12-24-anthology-combo1-five-transitions.md).

## 2026-12-24 — Combo 1 without the silent gap (heard: neither version liked)

Ernest heard the separated combo 1 exit on the rebuilt Mixxx and likes it, but
between the two songs the sound drops away ("where'd the sound go"). He asked
to bring deck 2 up as deck 1 comes down, or to run the Echo during a blend.
Both could be auditioned that morning; the plan kept the separated recipe until
his own setting replaced it the same night.

```sh
# deck 2 rises exactly as deck 1 falls (level dips about 3 dB halfway)
.venv/bin/python -m hands.audition_transition \
  --plan experiment-christina-milian-cool-dre-say-i-etc --transition 3 \
  --incoming-lead-beats 16

# deck 2 comes in two bars before deck 1 starts to fade (level stays full)
.venv/bin/python -m hands.audition_transition \
  --plan experiment-christina-milian-cool-dre-say-i-etc --transition 3 \
  --incoming-lead-beats 24
```

- `--incoming-lead-beats` now goes to 48. Above the exit length (16 here) the
  extra must be whole bars; the outgoing is held at full meanwhile, so its
  fade and Echo stay on the beats the plan chose.
- An overlapped entry is beat-locked once to the outgoing grid, just after it
  starts and while its fader is at about 1%. `--no-beat-lock` turns that off.
  Without it deck 2 lands one audio buffer (about 21 ms) late; with it, within
  0.1 ms. Grid phase only: no tempo sync, no seek.
- The audition prints an estimated combined fader level. It compares
  recipes; it is not a loudness measurement.
- Still worth trying on top: `--fx-wet .65` (the Echo is less exposed under a
  rising deck 2) and `--incoming-fade-beats 32` with a lead of 32.

Both snare reads put the two instrumentals' snares on the same grid beats at
this cue and anchor, and their drums within about 3 ms of their grids. The
library lists them in unrelated keys (G#m, Cm), so a longer overlap keeps two
melodies together for longer. None of this is a listening result. Request,
method and numbers:
[2026-12-24 request](requirements/requests/2026-12-24-combo1-overlap-keeps-level.md).

## 2026-12-24 — Rebuilt Mixxx installed; combo 1 runs on it

`/Applications/Mixxx.app` is now the fork's `master` (`0852e67f1a`) with the
dedicated control worker, so the handoff's first check passes on the app that
`open -a Mixxx` starts. In four silent runs (system output muted, master gain
at 0) of the Say I experiment plan, transitions 3 three times and 4 once,
combo 1 armed, switched its effect on, made the clean entry, completed the
handoff and restored the effect unit every time, inside the unchanged 50 ms
deadlines. This is a timing and plumbing result. **It is not a listening
result:** nobody has heard a combo on this build. The staged November app in
`build-arm64-make/stage` is no longer needed. Details: `docs/BUILD_MIXXX.md`.

## 2026-11-18 — Rebuilt Mixxx worker required; resolve output first

Handoff now refuses old GUI-thread API before writes. Rebuilt stage app is at
`repos/mixxxes/mixxx/build-arm64-make/stage/Mixxx.app` (original installed app
still old). Dedicated control worker + prioritized GUI-owned FX writes with ACK
after application;50ms unchanged. Idle max GET5.087ms / same-value SET1.110ms,
not an active-playback/FX-audibility pass. Startup currently blocked: saved
AirPlay unavailable, human must choose output (Mac mini Speakers or U27P4K/HDMI,
or reconnect AirPlay). Do not silently reconfigure, retry music, or run full set.
263 Python/27 Qt tests + Rust workspace passed; no playback/plan/default edits.
See [timing repair and evidence](requirements/requests/2026-11-18-combo1-control-worker-timing.md).

## Latest — audible combo1 liked; bounded preview knobs
Human says combo1 sounds good after current seam3/beat-ready-entry previews. Preview-only CLI --fx-wet .55; --incoming-lead-beats4 starts B one bar before outgoing gain0; --incoming-fade-beats24 slows B rise (always16+). Positive lead intentionally overlaps source beds via both temporary CENTER orientations; no sync/seek/key or old continuous CF recipe. Default full JSON stays wet.50/lead0/16+16. Fresh cleanup connections cover interrupted no-ID protocol streams and full-run Ctrl-C; synthetic tests only, not proof of original cleanup cause or real latency cure. Active-playback122.7/118.8/85.9ms RTT and sourcegate errors remain blockers; no50ms widening or retry-until-pass. New knobs unplayed by assistant; authoring guide/request2026-11-17-combo1-preview-controls.md has exact command.


## Latest: old overlapping handoffs rejected, repair awaiting ears
Current named plan seams3/4 now use earlier source candidates and separated16beat outgoing exit THEN16beat clean original-intro entry, A-only Echo/HPF wet.50 in last8exitbeats, only2beat filtered tail overlapping. No foreground beds/key bridge/sync; callout/unrelated seams preserved. Native is ARMED before source gate with calibrated epoch,50ms not relaxed; actual FX ACTIVE logs differ from preparation. Sporadic GUI/API stalls NOT proven fixed, no new live audition in repair pass. See named plan authoring/README.md and docs/requirements/requests/2026-11-17-rejected-say-i-handoffs.md; older “transport passed” overlap sections below are historical, not approval.


## Current named-plan integration (2026-11-17)
The Say I full-plan transition4 now dispatches a dedicated TWO-SOURCE echo_high_pass handoff at wet.50, not the standalone accent below. A-only FX, clean B,32beat transfer+2beat tail, original cue/source anchors; call-out earlier preserved. Short preview uses `.venv/bin/python -m hands.audition_transition --plan experiment-christina-milian-cool-dre-say-i-etc --transition 4 --lead-bars 2 --tail-bars 2` (`--dry-run` disconnects). One corrected-preparation live preview completed; human musical approval and full end-to-end run pending. .50 preferred/.55 optional/.60 too much on standalone excerpt. Known ACK latency unresolved,50ms retained. See plan authoring/README.md and scoped 2026-11-17-combo1-full-plan-handoff request; older integration prohibitions below are historical, combos2/3 still off.


**Status: implemented / unheard. Not approved mix recipes.**

The user explicitly wants empirical hip-hop/R&B iteration. Tutorial confidence,
genre comments, stored grids and software tests are not listening approval.

References:
- [Three-combo source, transcript and screenshot clusters](research/PHIL_HARRIS_THREE_COMBOS.md)
- [New EQ-blending reference — parsed only](research/PHIL_HARRIS_EQ_BLENDING.md)
- [Independent acceptance story](../user_stories/story__try_three_dj_combos_empirically_on_hiphop_and_rnb.md)

## What is implemented

- `core-rust/clawdj/src/fx_combos.rs`: pure validated event compiler, injectable
  monotonic-clock/control executor, absolute deadlines, preflight and stop path.
- `hands/fx_combos.py`: original-source notes/hash checks, empty-deck reservation,
  operator effect confirmations, decoder setup, Rust child lifecycle, native
  source guards, verified eject/restoration and reconnect cleanup.
- `clawdj fx-combo`: internal prepared-deck JSON protocol. Default compiles only;
  **never bypass the Python wrapper for live original music**.
- `docs/live_experiments/phil_harris_combos.py`: portable library lookups for two
  candidate recordings, with native stored BPM and explicit effect phase offset.
- PDD sources: `prompts/core/fx_combos_Rust.prompt` and
  `prompts/hands/fx_combos_Python.prompt`, mapped in `.pddrc`/`architecture.json`.
- Shared audition process guard recognizes these experiments and pitch-play so
  transition auditions do not silently take their decks.

Modes:

| Mode | Behavior |
|---|---|
| `baseline` | Same duration, 16-beat linear entry/exit, no effects |
| `echo_high_pass` | Echo default 0.75 **beats**, triangular HPF excursion returning to neutral |
| `slip_filter` | Explicit experimental slip-loop-roll adaptation with filter, 1-beat held/1-beat released pattern; roll size adjustable |
| `echo_fader` | Echo default 0.25 **beats** plus rhythmic channel-volume gates; requires `--deliberate-cuts` |

Every mode fades in over 16 beats, runs an 8-beat effect/control window, then
fades out over 16 beats. The grid phase offset delays the effect window and
final fade only; it never shifts an iconic source 0:00 intro. Normal faders
remain gentle. Only mode3's local effect window uses deliberately fast gates.
The pattern is a testable adaptation, not a reconstruction of every hand motion
in the TikTok. No automatic two-song transitions, sync, harmonic matching,
phrase inference or mix-plan integration is implied.

## Build and inspect without playback

From repository root:

```bash
(cd core-rust && cargo build --release -p clawdj-cli --offline)
.venv/bin/python -m hands.fx_combos --help

.venv/bin/python docs/live_experiments/phil_harris_combos.py \
  --song hiphop --combo baseline --dry-run
.venv/bin/python docs/live_experiments/phil_harris_combos.py \
  --song hiphop --combo echo_high_pass --dry-run
.venv/bin/python docs/live_experiments/phil_harris_combos.py \
  --song rnb --combo slip_filter --dry-run
.venv/bin/python docs/live_experiments/phil_harris_combos.py \
  --song rnb --combo echo_fader --deliberate-cuts --dry-run
```

The example resolves exact available originals (refuses duplicate ambiguity):
- `hiphop`: **50 Cent — In Da Club**, studio-album copy of *Get Rich or Die Tryin'*,
  stored native grid ~90.016813 BPM, first tick 0.260862s.
- `rnb`: **Joe — All That I Am**, 1997 album copy, stored grid ~84.362614 BPM,
  first tick 0.347143s.

Both start at original source0:00 by default. This is a short illustrative
excerpt, not a production verse-ending exit. Stored first ticks do not prove
snare identity or count1. Adjust `--cue-seconds` and `--phase-offset-seconds`
after hearing it, without moving an existing approved mix cue. The source-end
flag defaults to60s; the entire audition plus a two-beat safety margin must fit
strictly inside it. Authoritative decoder BPM must match the requested BPM
within0.1; no hidden tempo change.

Eight real-source dry runs (baseline +3 modes ×2 songs) succeeded, saved outside
Git in workspace
`Data/Public/Videos/TikTok/djphilharris_7697287199431216406_analysis/auditions/`.
Each includes exact source hash, score and event schedule. These contain local
source paths and should stay local. The software does not save a verdict.

For another exact indexed recording use `python -m hands.fx_combos --source ...
--cue-seconds ... --source-end-seconds ... --bpm ... --combo ...`. No music paths
are hardcoded in shared code.

## Live setup: do not skip

1. Stop all decks; disable AutoDJ; stop other mix/audition processes. Deck3 must
   be **empty**, not merely paused. No takeover. This is a standalone experiment,
   not a mid-set command. Ctrl-C/SIGTERM joins/stops the child and attempts cleanup.
2. Keep a safe monitoring/master level. The audition's channel peak defaults to
   .3; that is not loudness normalization or a hearing-safety guarantee.
3. For echo modes reserve an effect unit/slot (configurable `--unit`/`--slot`,
   defaults2/3). Load **Echo manually**. Enable the unit and disable other slots
   in that unit. Its mix_mode must be0 (Dry/Wet); that control does NOT choose
   pre/post-fader insertion. Remove other deck/sampler/microphone/aux/master/
   headphone routes from the unit. The tool refuses shared/unknown routes; it
   does not silently reconfigure them. The selected deck's route is saved/set/
   restored. No magic numeric effect-list index is used.
4. Visually verify the actual effect is Echo and confirm its post-fader tail
   behavior for this setup. `loaded=1` proves only that some effect is loaded.
   Supply `--confirm echo --confirm post_fader` only after that inspection.
5. For filter modes verify the selected deck's QuickEffect chain is a high/low
   pass filter with neutral .5 and HPF to the right. Then `--confirm filter`.
   A customized QuickEffect chain cannot be inferred from `super1` alone.
6. Live `slip_filter` additionally requires that the **whole recording** is
   allowed by current hard DJ notes. Rolling temporarily substitutes/disables
   native guard loops; a roll release restores points but not loop enable in
   this Mixxx source. The scheduler re-enables the guard after releases and
   mutes/stops before abort release. If the whole original is not allowed,
   live slip is refused even when the selected excerpt itself is allowed.
   This is a deliberate safety limitation, not a reason to weaken source rules.

Read-only check on 2026-11-17 found four stopped decks, AutoDJ off, deck3 empty,
and **EffectUnit2/Effect3 empty**. No effects were loaded/reconfigured and no
song played. Set up Echo first; do not add confirmation flags to bypass that.
Filter-chain identity and audible post-fader behavior also remain unverified.

## Listening update — stronger wet and unresolved timing (2026-11-17)

On the named Say I instrumental excerpt, Ernest dislikes wet.20 and prefers
.35/.40. Explicit wet range is now0..0.70, default remains.20; next trial.50,
then.60 if useful. Feedback.35/filterpeak.65/volume.3/source rules unchanged.
Larger wet is a Dry/Wet proportion, not more feedback or a longer echo.
Rust and plan-local wrapper enforce the expanded bound. Main mix unchanged.
User logs show BOTH successful runs and sporadic58.7–109.5ms deadline failures;
restart did not establish a fix. Keep50ms threshold, treat aborted runs as
incomplete, and do not promote into a two-track transition until reliable.
Native cleanup reported all decks stopped/selected deck ejected/FX restored.

The tutorial demonstrates a phrase-end FX treatment, not an explicit two-song
handoff recipe. Current single-track runner reverses the filter and disables
Echo before its later final fade. A two-track application needs separate authoring:
A-only effects, backbeat/phrase-matched B entry,16+beat gentle handoff, intentional
A tail clearance and no unnecessary filter/FX on B. No call-out-as-song change.

## First controlled audition

Start with the baseline; this one needs no effect confirmations:

```bash
.venv/bin/python docs/live_experiments/phil_harris_combos.py \
  --song hiphop --combo baseline --live
```

Then, **after the setup above**, run the same excerpt:

```bash
.venv/bin/python docs/live_experiments/phil_harris_combos.py \
  --song hiphop --combo echo_high_pass --live \
  --confirm echo --confirm filter --confirm post_fader
```

Repeat on `--song rnb` only after judging the first trial. Mode2:
`--combo slip_filter --confirm filter --live`. Mode3:
`--combo echo_fader --deliberate-cuts --confirm echo --confirm post_fader --live`.

Adjust one variable: `--wet`, `--feedback`, `--echo-beats`, `--filter-peak`,
`--roll-size`, `--gate-beats`, `--effect-beats`, `--phase-offset-seconds`, or the
chosen source excerpt. `--fade-beats` never below16. A lateness failure is a
refusal, not permission to raise timing tolerance until bad timing passes.

Listen for lyric intelligibility, lost bass/body, hat/snare clarity, echo-tail
clutter, click-free gating, slip return and phrase fit. With slower R&B, try
less wet/filter depth and fewer repetitions first; these are hypotheses, not
approved defaults. A successful house trial does not prove R&B fit, nor does
one failed R&B excerpt disprove the entire genre.

Record the exact source/hash, native-vs-half-time BPM convention, cue, phase,
score, baseline, single changed parameter, measured issues and Ernest's verdict:
**unheard / revise / reject / keep-for-this-excerpt**. No verdict has yet been
recorded. Only integrate after explicit listening approval and a separate
request to change the full mix.

## Containment and limitations

Original source only; no rendering, recording, library-note edits, saved cues,
master controls or existing plans are changed. A bounded native source loop
contains ordinary playback during a stalled/disconnected scheduler; it can
repeat indefinitely rather than become silent. Roll guard behavior is weaker
and therefore limited to unrestricted recordings. A persistent control outage
can defeat mute/stop/eject: the tool reports cleanup errors and cannot promise
silence. Stop Mixxx manually if that occurs. SIGKILL/power loss cannot run Python
cleanup. Control acknowledgments are not sample-accurate audible synchronization
or proof of faithful Pioneer effect topology.

## Evidence and PDD status

See tests/test_fx_combos.py, core-rust/clawdj/tests/fx_combos.rs and the shared
synthetic score fixture. Tests cover source restrictions, matched baseline,
finite validation, gentle fades, explicit gates, pulse pairing, prepared-state
refusal, absolute deadlines, late ACK/stall abort and cleanup/failure recovery.
Three prompts pass strict deterministic contract lint. No live/listening result
or semantic generation certificate is claimed.

The approved PDD intent apply preserved the original request/Product Intent but
timed out after45s before generation completed (local-only boundary). Scoped
new prompts/mappings and agent-authored code/tests were then materialized and
reviewed explicitly. Scoped sync dry-run reported **zero discovered units**,
not success. Baseline attempts failed because base/head lack
`.pdd/repository-id`. Do not claim full PDD synchronization/certification or
silently initialize/migrate repository identity to hide this unrelated tooling
blocker. No commit/push occurred. Original logs remain in the local archive.
