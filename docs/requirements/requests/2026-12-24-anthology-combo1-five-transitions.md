# Combo 1 on five transitions of Hip-Hop Anthology vol. 1

Received: 2026-12-24. Action: add (plan edit, plus what a six-hour set needs
before it can carry FX handoffs). Status: the plan is edited and every piece
was run silently on the decks. **Ernest heard all five that evening, with the
later timing, and likes them.** Branch
`feat/anthology-combo1`, merged to `master` the same day at Ernest's word.
**The timing in the table below was replaced that night** by the setting he
tuned on the Say I pair: `2026-12-24-combo1-ernest-pick-in-the-plans.md`. The
rest (fallbacks, tempo match, limits of a long set) still holds.

## Original intent (exact)

On 2026-12-24 the agent asked: "Want me to add combo 1 to those five
transitions in the hip-hop-anthology-vol-01 plan, after backing the plan up,
so you can audition each one?" Ernest:

> also please go ahead with this: "Want me to add combo 1 to those five
> transitions in the hip-hop-anthology-vol-01 plan, after backing the plan up,
> so you can audition each one? " but you don't need to backup the plan

Earlier the same morning he had heard combo 1 on the Say I experiment, liked
it, and asked that the level not drop between the songs
(`2026-12-24-combo1-overlap-keeps-level.md`). He had not yet said which
overlapped version he prefers, so these five are a first version for his ear.

## What was written into the plan

All five are switches between two versions of the same song. Each keeps its
start beat, its incoming cue and its original blend; the blend is now the
fallback (`fx_combo_fallback`) and plays if the effect cannot.

| No. | From → to | Old blend | Incoming enters | Outgoing | Why this shape |
|---|---|---|---|---|---|
| 36 | Right Back At You → Freestyle | 24 counts, one-beat jump | one beat before the old start (where the jump put it) | full 1 count, exit over old counts 0–16 | the record fades on its own from about count 12 |
| 52 | Life's A Bitch → Arsenal Mix | 32 counts | on the old start | full 4 counts, exit over 4–20 | the record fades on its own from about count 14 |
| 53 | Arsenal Mix → Remix | 24 counts, one-beat jump | one beat before the old start | full 9 counts, exit over 8–24 | the outgoing keeps its level; the exit ends where the blend ended |
| 68 | Crush On You → the Lil Doug version | 32 counts | on the old start | full 4 counts, exit over 4–20 | the record fades on its own from about count 16; the incoming's intro is quiet for 16 counts |
| 99 | About Me → About Me (Original) | 32 counts | on the old start | full 8 counts, exit over 8–24 | the outgoing keeps its level until about count 28 |

In every one the incoming rises on its channel fader over 16 counts from the
moment it enters; the outgoing's exit is 16 counts with the Echo (wet .50) and
the high-pass filter on its last 8, as he liked it; the two decks are
tempo-matched and beat-locked once, just after the incoming starts. The rides
before and after each handoff wait on the source clock, so the next blend
starts on the beat it was planned for.

No separate backup was made, as he said. `revert.py` in the evidence folder
puts the original blends back from what the plan itself keeps; run in check
mode it reproduced the earlier plan byte for byte.

## What a long set needed first

- **More than two handoffs in one run.** The runner refused a plan with more
  than two; the limit is now twelve.
- **A combo problem cannot stop or block the set.** With `--combo-failure
  continue` (the full-mix default): a failed start-up check or an effect unit
  that cannot be reserved prints a warning and the run starts; a handoff
  refused before its timeline started leaves the outgoing playing; in both
  cases the transition plays its original blend, started on its planned beat
  and checked against it. An audition still stops on any failure.
- **The cue slip found on no. 68.** Mixxx moves a paused deck that sits on its
  own beat-snapped cue or intro marker when quantize is switched off. The
  handoff switches quantize off, so that incoming song went from 0.2381 s to
  0.0131 s and the handoff refused. It now parks the incoming on its planned
  cue again.
- **A one-time tempo match.** The two versions of a song differ by up to
  0.089% in tempo. Without the match they drifted up to 15.7 ms apart during
  a handoff; with it, 0.00 ms. The song goes back to its own tempo after.
- **The plan checker** (`brain.backbeat_check`) now checks a beat-locked FX
  handoff at the beat its incoming enters, and never rewrites one.

## Evidence (silent; nobody listened)

Mac output muted, Mixxx master gain 0, every level restored and read back.
Files: `Data/claw-dj-reviews/anthology-combo1-2026-12-24/`.

- **Snares.** Both reads call all five "together" at the entry beat, and the
  four blends that follow them are unchanged and "together".
- **Each of the five**, run as an audition: armed, entry, tempo match, beat
  lock, Echo on, handoff complete, effect unit restored; beat phase of the
  incoming against the outgoing 0.00 ms throughout; the incoming back at its
  own tempo afterwards.
- **A whole chain** through the full-mix command (blend, handoff no. 36,
  blend, with the rides shortened in a test copy): both ordinary blends "came
  in on their planned beat".
- **Two forced failures** in that chain (effect list missing at start; the
  handoff refused at its gate): the run carried on, "its original 24-count
  blend instead", landed on its planned beat, next blend on its beat.
- **Dry runs** of the plan from the start and from transitions 36, 37, 52,
  53, 54, 68, 69, 99 and 100.
- **Tests.** Python 1,111 (22 new) with the same three failures as `master`;
  Rust 82 (1 new), clippy and fmt clean; strict lint on the edited prompts.

## Limits and what is not claimed

- No listening verdict exists for any of the five, or for the fallback path.
- Added the same evening: Ernest likes neither of the two overlapped Say I
  versions whose timing these five share, and by the same estimate the Echo
  here is just as buried. *Re-timed that night (see Status).*
- Nos. 68 and 99 blend two versions that share a backing track. Two copies of
  the same sound a few milliseconds apart can sound hollow while both are
  loud. The old synced blends had the same property.
- The Echo is less exposed than in the separated Say I version, because the
  incoming is already up. `--fx-wet` up to .75 is the knob for an audition.
- No. 68's level sags by about 4 dB (estimate) around the middle, because
  the incoming's own intro is quiet for 16 counts.
- The plan is hand-edited: pressing **Build** rebuilds it and loses these
  five, like the 2026-12-23 fixes.
- PDD: `pdd intent plan` was run read-only on the exact request
  (`also-please-go-ahead-with-this-want-me-to-add-co-427abe3f`). No apply,
  sync or certification; prompts, code and tests were edited by the agent.
