# Combo 1 without the silent gap: overlap that keeps the level

Received: 2026-12-24. Action: add (two handoff controls, one audition flag, one
readout). Affected accepted intent: the 2026-11-17 separated combo 1 exit,
which stays the saved recipe.
Status: implemented and merged to `master` on 2026-12-24 at Ernest's word
(from `feat/combo1-overlap-keeps-level`); verified silently. **Verdict, same
evening: Ernest likes neither lead 16 nor lead 24** and asks to hear the Echo
more while deck 2 comes up (`2026-12-24-combo1-echo-while-held.md`). The saved
plan is unchanged.

## Original intent (exact)

After auditioning transition 3 of `experiment-christina-milian-cool-dre-say-i-etc`
(The Game "Hate It Or Love It" instrumental into Christina Milian "Say I"
instrumental) on the rebuilt Mixxx, with the run completing:

> i like this! To improve upon this, is there some way, as you're switching
> between decks, to still somehow keep the overall volume at the same at the
> same high volume, because when you "lower" deck 1 there's some silence, like
> "where'd the sound go" whereas maybe as you're bringing down deck 1 then
> bring up deck 2 as well to keep the same level of volume? OR you're able to
> do this echo effect during this blended transition? if so let's try that?

## What it means

- Liked and kept: deck 1's gentle 16-beat exit with the Echo and high-pass
  filter in its last 8 beats.
- The problem: deck 2 starts only when deck 1 has reached zero, so the level
  falls to silence between the two songs.
- Asked for, as two options to try: deck 2 rises while deck 1 falls; or the
  same Echo exit inside an ordinary blend.

This does not re-approve the overlap Ernest rejected on 2026-11-17
(`2026-11-17-rejected-say-i-handoffs.md`): that one was off the count, ran
against a vocal and started inside the song's natural fade. This request is
for seam 3 only, two instrumentals, at the earlier exit point he has now
heard and likes.

## What was built

1. **Deck 2 can start before deck 1's fade.** `fx_combo.outgoing_hold_beats`
   keeps the outgoing at full for that many beats after the handoff starts and
   moves its whole exit later, unchanged. `incoming_lead_beats` may now be up
   to 48, never more than exit beats plus hold. In the audition,
   `--incoming-lead-beats` above the exit length sets the hold and moves the
   handoff start earlier by the same whole bars, so deck 1's fade and Echo
   stay on the beats the plan chose.
2. **One beat lock.** `fx_combo.phase_lock` presses the incoming deck's
   `beatsync_phase` once, 0.1 s after it starts, while its fader is at about
   1%. Grid phase only: no tempo sync, no sync mode, no seek, no nudge. In the
   audition it is on by default whenever a lead above 0 is asked for;
   `--no-beat-lock` turns it off.
3. **A level readout.** The audition prints the estimated combined fader
   level while the outgoing leaves (the two gains added as unrelated
   material; Echo, filter and the songs' own loudness are left out).

| Audition flags | Deck 2 enters | Estimated level |
|---|---|---|
| none (saved recipe) | when deck 1 is at zero | a silent gap |
| `--incoming-lead-beats 16` | as deck 1 starts to fade (beat 304) | lowest -3.0 dB halfway |
| `--incoming-lead-beats 24` | 2 bars before the fade (beat 296) | 0 to +1.0 dB |
| `--incoming-lead-beats 32 --incoming-fade-beats 32` | 4 bars before the fade (beat 288) | -1.0 to +1.0 dB |

## Evidence (silent; nobody listened)

Every live check ran with the Mac's output muted, Mixxx master gain at 0, and
every level restored and read back. Files:
`Data/claw-dj-reviews/combo1-overlap-2026-12-24/` (outside Git).

- **Backbeat at this cue and anchor.** The planner's drum read puts the snares
  on odd grid beats in both songs (confidence 0.96 and 0.89); the Beat This!
  lattice read agrees (confidence 1.0 both, whole song and window). Deck 2's
  cue beat 32 on any even deck 1 beat (288, 296, 304) lands the snares
  together.
- **Grids against drums.** Onsets sit +1.5 ms (Game) and -1.7 ms (Say I) from
  their grid ticks (median, wide band). Cross-correlating the two songs'
  onsets with the grids aligned peaks at -3 ms, well above the half-beat and
  one-beat alternatives. Same result with the CoreAudio and ffmpeg decodes;
  both files carry the same 576-frame priming.
- **Where deck 2 really lands.** Read from `beat_distance`, which Mixxx
  refreshes every audio buffer (`playposition` is refreshed only about 15
  times a second and cannot show this):

  | Run | Beat phase of deck 2 against deck 1 |
  |---|---|
  | lead 16, no lock | 20.8 ms late at entry, 22.5 ms late after 16 beats |
  | lead 16, lock | 0.02 ms at entry, 1.5 ms late after 16 beats |
  | lead 24, lock | 0.08 ms at entry, 2.2 ms late after 24 beats |
  | lead 32 rise 32, lock | 0.13 ms at entry, 3.0 ms late after 32 beats |

  The 21 ms is one 1024-frame buffer: a timed `play` takes effect at the next
  buffer. The slow drift afterwards is the songs' own tempos (100.016 against
  100.000 BPM); no tempo is changed.
- **Runs.** Six silent auditions completed (one before the change, five
  after: armed, entry, lock, Echo on, handoff complete, effect unit restored)
  inside the unchanged 50 ms deadline.
- **Tests.** Rust 81 passed (3 new), clippy and fmt clean. Python 1,089 tests
  (8 new) with the same three failures as on `master`. Strict contract lint
  passes for the three edited prompts.

## Limits and what is not claimed

- Heard 2026-12-24, evening: lead 16 and lead 24 are not liked. No other
  overlapped version has a verdict.
- The library lists the two instrumentals in unrelated keys (G#m and Cm). The
  longer the overlap, the longer the two melodies sound together.
- The lock aligns the two beat grids. That the grids sit on the drums and that
  the snares share grid beats was measured here for this cue and anchor only.
- Under a rising deck 2 the Echo is less exposed than in the separated
  version. `--fx-wet` (up to 0.75) is the knob; .65 and .70 were liked on the
  separated version in November.
- Seam 4 (instrumental into the vocal) is untouched.
- PDD: `pdd intent plan` was run read-only on the exact request
  (`i-like-this-to-improve-upon-this-is-there-some-w-e617d7a9`). No
  `pdd intent apply`, sync or semantic certification was run; the prompts,
  code and tests were edited by the agent and are on the branch for review.
