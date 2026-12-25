# Combo 1: hear the Echo while deck 2 comes up

Received: 2026-12-24, evening. Action: add (the Echo may start while the
outgoing is still at full; three audition flags; one readout) and record a
verdict. Affected accepted intent: the overlapped versions of the same morning
(`2026-12-24-combo1-overlap-keeps-level.md`), which Ernest has now heard.
Status: implemented; merged to `master` by fast-forward on 2026-12-24 at
Ernest's word (from `feat/combo1-echo-while-held`, which carried
`feat/anthology-combo1`); not pushed. **Verdict, same evening:** he tuned it
himself to lead 32, rise 32, Echo 24, wet .75, feedback .60 and says "this
sounds like fire and is fantastic"; "they serve as highly suggested
guidelines". Heard on this one pair only.

## Original intent (exact)

Quoting the two commands of the morning (A: `--incoming-lead-beats 16`,
B: `--incoming-lead-beats 24`), Ernest:

> i liked neither A and B here: "[the two commands and the notes under them]"
> this was my last try: "ernestyeung@Ernests-Mac-mini claw-dj %
> .venv/bin/python -m hands.audition_transition --plan
> experiment-christina-milian-cool-dre-say-i-etc --transition 3 --fx-wet .75
> --incoming-lead-beats 8" or last sweep. Could we actually delay bringing
> deck 1 "down" we wanna hear the echo effect more while bringing deck 2 up or
> i.e. while bringing up deck 2 up we're even delaying brinign deck 1 down so
> we're still getting a lot of the echo from deck 1are there parameters to
> tune for that

## What it means

- **Verdict by ear:** A (lead 16) and B (lead 24) are not liked. The separated
  exit (lead 0) is still the one he has said he likes.
- His own closest try: wet .75 with lead 8.
- Asked for: deck 1 stays up longer while deck 2 rises, its Echo clearly heard
  in that time; and parameters to tune it.

He did not say why A and B fell short. That the Echo was buried is the agent's
reading of "we wanna hear the echo effect more", supported by the estimate
below.

## Why the Echo got lost in A and B

No flag could move the Echo. It always came on 8 beats into deck 1's fade
(grid beat 312). Mixxx feeds a deck's effect unit from behind its channel
fader (`ChannelMixer` → `processPostFaderAndMix`), so there the Echo is fed a
deck at 50% and falling. In A and B deck 2 was by then at 50% and 100%.

Offline estimate, Echo against everything else in dB, bar by bar from the bar
the Echo starts in:

| Version | Echo against the rest | Combined level |
|---|---|---|
| separated, wet .50 (liked) | -4.6, -2.9 | falls to a gap |
| A, lead 16 | -10.3, -20.6 | dips to -2.9 |
| B, lead 24 | -14.0, -21.0 | -0.2 to +1.6 |
| his last try, wet .75 lead 8 | -1.7, -9.3 | dips to -8.0 |
| **new, first command below** | -0.4, -1.2, -2.3, -2.6, -2.9, -5.2, -9.8, -17.0 | -0.6 to +2.7 |

## What was built

1. **The Echo can start during the hold.** `fx_combo.effect_start_beat` may be
   negative, down to minus `outgoing_hold_beats`: the Echo and high-pass
   switch on while deck 1 is still at full. The fade, the tail and the stop
   keep their beats. With a start at 0 or later the compiled events are
   exactly the previous ones.
2. **Flags, preview only** (counted back from the moment deck 1 is gone):

   | Flag | What it does | Range | Saved recipe |
   |---|---|---|---|
   | `--fx-lead-beats` (new) | when the Echo starts; above 16 = deck 1 still at full | 4 to 48 | 8 |
   | `--incoming-lead-beats` | when deck 2 comes in; above 16 also holds deck 1 at full that much longer | 0 to 48, in fours above 16 | 0 |
   | `--incoming-fade-beats` | how slowly deck 2 rises | 16 to 64 | 16 |
   | `--fx-wet` | how loud the Echo is | 0 to .75 | .50 |
   | `--fx-feedback` (new) | how long the repeats last | 0 to .65 | .35 |
   | `--fx-filter-rise-beats` (new) | how slowly the high-pass takes deck 1's bass away | 1 to 64, not above `--fx-lead-beats` | 4 |

3. **A readout.** Every combo 1 audition now says where the Echo switches on
   and where both faders stand at that moment.
4. A lead that would miss the bar is refused with the values that do work.

```sh
# Echo and deck 2 start together, four bars before deck 1 starts down
.venv/bin/python -m hands.audition_transition \
  --plan experiment-christina-milian-cool-dre-say-i-etc --transition 3 \
  --incoming-lead-beats 32 --incoming-fade-beats 32 --fx-lead-beats 32 \
  --fx-wet .75 --fx-feedback .5
```

Shorter: 24 in all three places. Echo first, deck 2 two bars later:
`--fx-lead-beats 32` with 24 for the other two. Longer: lead 40, rise 32,
Echo 40.

A slow rise of deck 2 (32, not 16) was chosen because with a rise of 16 both
decks stand at full under a loud Echo: about 3 dB louder in the middle and an
estimated sample peak of -0.1 dBFS, against -2.1 dBFS with the slow rise.

## Evidence (silent; nobody listened)

Files: `Data/claw-dj-reviews/combo1-echo-while-held-2026-12-24/` (outside Git).
Another app was playing on the Mac, so its volume was not touched: Mixxx's
only output is Main, its gain was held at 0 and read back as 0 throughout, and
it was restored only after all decks were confirmed stopped.

- **Runs.** Five silent auditions, exit 0, inside the unchanged 50 ms
  deadline: the command above, 24/24/24, Echo first 24/32, 40/40 with a
  16-beat high-pass, and the saved recipe.
- **What the decks did** (command above, read per beat): Echo on and deck 2
  started at beat 288; deck 1 at 100% until 304 while deck 2 went 0 to 50%;
  deck 1 0% and deck 2 100% at 320; stopped at 322.
- **Beats.** 0.01 to 0.02 ms apart at the entry, 2.2 to 3.7 ms at the end of
  the overlap (the songs' own tempos).
- **The saved recipe did not move:** Echo on at 4.799 s and deck 2 in at
  9.599 s, as this morning.
- **Tests.** Python 1,114 (3 new) with the same three failures as `master`;
  Rust 83 (1 new), fmt and clippy clean. Strict contract lint passes on the
  three edited prompts.

## Limits and what is not claimed

- One setting has a listening verdict (Status, above), on two instrumentals.
  The other shapes that were run here have none.
- The estimate decodes the two originals, applies Mixxx's stored ReplayGain,
  the faders, a high-pass and a feedback delay fed after the fader, and
  compares K-weighted level per bar. It ranks recipes. It is not a
  measurement of what Mixxx plays.
- **Bass.** The high-pass comes on with the Echo and takes deck 1's lows
  before deck 2's have arrived: an estimated 3 to 6 dB less below 120 Hz for
  about five bars. `--fx-filter-rise-beats 16` keeps it for the first
  four of them and makes that stretch about 1 to 2 dB louder.
- **Keys.** The library lists the songs in unrelated keys (G#m, Cm), and both
  now sound together for longer than in B.
- **The five anthology transitions have the same buried Echo.** They were
  authored that morning with A's and B's timing; the same estimate puts their
  Echo at -8 to -14 dB in its first bar and -19 to -26 dB in the second.
  Re-time them once Ernest has picked a setting here. They are not changed.
  *Later the same night: he picked, and all five were re-timed to it
  (`2026-12-24-combo1-ernest-pick-in-the-plans.md`).*
- Saving a changed feedback into a plan means changing it on every combo 1
  event of that plan: one run shares one Echo recipe (`validate_events`).
- Rebuild the player with `cargo build --release -p clawdj-cli --offline`.
  `-p clawdj` builds only the library and leaves the old player in place.
- PDD: `pdd intent plan` was run read-only on the exact request
  (`i-liked-neither-a-and-b-here-a-deck-2-rises-exac-da27d0f8`). No
  `pdd intent apply`, sync or semantic certification was run; the prompts,
  code and tests were edited by the agent and are on the branch for review.
