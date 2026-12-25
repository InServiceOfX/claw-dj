# Combo 1: remember Ernest's setting and put it in the plans

Received: 2026-12-24, night. Action: record a verdict, edit two built plans,
fix one fault found on the way. Affected accepted intent:
`2026-12-24-combo1-echo-while-held.md` (the settings) and
`2026-12-24-anthology-combo1-five-transitions.md` (the five transitions).
Status: done on branch `feat/combo1-ernest-pick`, local, not merged. **Verdict,
the same evening: he heard the five anthology transitions and likes them all**
("even where it's not perfect, it's fine, largely because the backbeat matching
is great"). Say I 3 he had approved before. Say I 4 and the call-out's new place
are still unheard.

## Original intent (exact)

> this sounds like fire and is fantastic: [the audition log of Say I
> transition 3] please help me remember these options! [...]
> .venv/bin/python -m hands.audition_transition --plan
> experiment-christina-milian-cool-dre-say-i-etc --transition 3
> --incoming-lead-beats 32 --incoming-fade-beats 32 --fx-lead-beats 24
> --fx-wet .75 --fx-feedback .60 they serve as highly suggested guidelines.
> please then apply to the mix plan we were talking about. [...] yes please
> merge but again great job! and i love the different settings you created for
> this!

## What it means

- The setting is approved by ear on one pair and is the starting point for
  any combo 1 blend. A guideline, not a rule.
- "The mix plan we were talking about" fits two plans: the Say I experiment he
  was auditioning, and `hip-hop-anthology-vol-01`, whose five combo 1
  transitions were waiting for his choice. Both were done.

## Where it is written down

- Cheat sheet with ranges: top of `docs/EXPERIMENTAL_FX_COMBOS.md`.
- Last lines of `python -m hands.audition_transition --help` (`COMBO1_PICK`).
- `AGENTS.md`, for every agent that authors a combo 1 blend.

In a plan the setting is: `outgoing_hold_beats` 16, `incoming_lead_beats` 32,
`incoming_fade_beats` 32, `effect_start_beat` -8, `wet` .75, `feedback` .60,
`phase_lock` on; `filter_rise_beats` 4 and `tail_beats` 2 were left alone.

## What changed in the plans

**Say I experiment.** Transition 3 is field for field what he heard, so it
plays that way with no flags. Two things had to follow:

- The call-out moved from 38.26 s to 76.66 s of the instrumental, the second
  time it plays the same hook. Its deck is still busy with the longer blend at
  the old place.
- Transition 4 (instrumental to the full song) had the separated exit with the
  silent gap he pointed out. It has his setting now, with the full song's
  first beat on beat 160 (it was 112, before the call-out's new place). The
  full song is cued on that first beat (0.39 s) instead of 0:00; the file is
  silent until 0.35 s. From 0:00 it would not enter on a whole beat, and any
  `--incoming-lead-beats` flag would have put it about one count off.

**Hip-Hop Anthology vol. 1.** The numbers are the same in all five; only the
start beat was chosen per pair. Incoming cues, fallbacks and the blends around
them are unchanged.

| No. | From → to | Starts on beat | Why there |
|---|---|---|---|
| 36 | Right Back At You → Freestyle | 383 (was 391) | the old rapper's last word ends just before the Echo comes on; same place in the shared loop; at full until beat 399, before the record fades itself |
| 52 | Life's A Bitch → Arsenal Mix | 264 (was 280) | bars and the 8-beat loop in step; the horn outro stays at full until 280, where the original blend began |
| 53 | Arsenal Mix → Remix | 209 (was 211) | count 1 on count 1 (it was on count 3); the old hook plays out to 225 and AZ's verse starts at 241, as the old song is gone |
| 68 | Crush On You → the Lil Doug version | 352 (was 368) | in step with the 32-beat loop; the exit is over by 384, before the record fades itself |
| 99 | About Me → About Me (Original) | 288 (was 300) | in step with the shared 8-bar loop (it was 12 beats off); the new intro lies under the old last hook and the verse starts at 320 |

## The fault found on the way

Mixxx puts the playing song in front of its name in the window title, and keeps
it there for about two seconds after the song stops. The start-up check for the
Echo looked for a window called exactly "Mixxx". So a mix or audition started
while, or just after, a song was playing lost its combos: a mix fell back to
the original blends with one warning line, an audition stopped. The check now
accepts both titles. Seen in a silent run, reproduced on purpose, and gone
with the fix under the same conditions.

## Evidence (silent; made before he listened)

Mixxx's main level was at 0 for every run and is back at normal. Files:
`Data/claw-dj-reviews/combo1-ernest-pick-2026-12-24/`.

- **Same as heard.** Transition 3 in the saved plan equals the audition he
  approved in every field that is played.
- **On the decks.** All five anthology transitions and Say I 4: deck 2 in on
  the planned beat, Echo on 8 beats before deck 1 starts down, deck 1 gone 32
  beats after the start; beats 0.00 ms apart in the five, up to 2.4 ms in Say
  I 4.
- **In a row.** Say I 3, call-out, 4; anthology 52, 53; and an ordinary blend,
  36, an ordinary blend. Both ordinary blends came in on their planned beats.
- **Snares.** Both reads call all five anthology starts and Say I 3 and 4
  "together".
- **His flags on top of the saved setting change nothing** on any of the
  seven, so repeating the command from memory is safe.
- **Tests.** Python 1,116 (2 new) with the same three failures as `master`;
  no Rust change; strict lint on the two edited prompts.

Estimate, from the song files, of how far the Echo sits under everything else
in its first four bars (dB; it ranks settings, it is not a measurement):

| Transition | Bar 1 | Bar 2 | Bar 3 | Bar 4 |
|---|---|---|---|---|
| Say I 3, as he likes it | -0.8 | -1.5 | -2.1 | -4.3 |
| 36 | +0.1 | -1.9 | -3.0 | -7.5 |
| 52 | +0.2 | -1.7 | -2.7 | -6.0 |
| 53 | -0.5 | -1.2 | -1.6 | -3.2 |
| 68 | -1.5 | -1.9 | -2.6 | -5.7 |
| 99 | -0.5 | -1.1 | -2.1 | -2.4 |

## Limits and what is not claimed

- No listening verdict for Say I 4 or for the call-out's place.
- He tuned the setting on two instrumentals. The anthology pairs have voices.
  In 53 and 99 the old song's last hook plays over the new one's intro, and
  53's intro has talking in it.
- 36, 68 and 99 share a backing track between the two versions. Two copies a
  few milliseconds apart can sound a little hollow while both are loud.
- 68's song drops to the voice alone for a few beats just as the Echo comes
  on. That is in the record.
- Count 1 in 52 and 53 comes from the songs' own structure (first beat, where
  the drums return, the same verse in both). The downbeat model says
  otherwise there.
- The full Say I's quiet intro lies under transition 4's fade; an estimate puts
  the lowest bar 5.5 dB down, just before its beat comes in. It was a 22 dB
  gap before.
- Pressing **Build** on the anthology still loses all hand edits.
- **Undo.** Both plans as they were: `Data/claw-dj-backups/combo1-ernest-pick-2026-12-24/`.
  The original blends, without combos:
  `Data/claw-dj-reviews/anthology-combo1-2026-12-24/revert.py --write`
  (checked again against the re-timed plan).
- PDD: `pdd intent plan` was run read-only on the exact request
  (`this-sounds-like-fire-and-is-fantastic-audition--dfde3977`). No
  `pdd intent apply`, sync or semantic certification was run; the prompts,
  code, tests and plans were edited by the agent.
