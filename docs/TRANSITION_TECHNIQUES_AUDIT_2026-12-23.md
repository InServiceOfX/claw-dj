# Transition techniques and combos: audit of 2026-12-23

Ernest asked for an audit of the "combos" and "techniques" we have for DJ
transitions, whether they need improvement, and what to adopt from the TikTok
notes and from wider research. This is the audit. Line numbers are for the
branch `fix/land-on-the-planned-beat`.

Nothing in this document has been heard. The fixes listed as done are tested
in software and, where stated, in silent trials on the real decks.

Sources: the code itself; `docs/research/tiktok-dj-transitions/`;
`docs/research/PHIL_HARRIS_*`; the two web research passes of this date,
[`research/HIPHOP_TRANSITION_TECHNIQUES_WEB_2026-12-23.md`](research/HIPHOP_TRANSITION_TECHNIQUES_WEB_2026-12-23.md)
and [`research/BACKBEAT_ANALYZERS_2026-12-23.md`](research/BACKBEAT_ANALYZERS_2026-12-23.md).

## 1. What a full mix can actually do today

| Family | In a full mix run | Notes |
|---|---|---|
| Gentle synced blend (`standard_blend`, `smooth_blend`, `sample_callback_blend`, `chroma_matched_blend`, `key_clash_blend`) | Yes | One fade loop in `hands/run_mix_plan.py`. The names differ only in length and moves. |
| Key bridge (`key_adjusted_blend`) | Yes | Shifts the incoming up to 2 semitones and glides back. |
| Tempo gap (`tempo_gap_blend`, `tempo_ramp_blend`, `halftime_backbeat_blend`) | Yes | No beat sync on a tempo gap, so no backbeat lock there either. |
| Gradual bass handover | Yes | The outgoing low EQ ramps out across the middle of the fade. |
| Low-pass sweep on the outgoing (`filter_sweep_out`) | Yes | |
| One-beat jump (`snare_align`) | Yes | Now verified after it is made. |
| Measured start (`backbeat_start`), millisecond nudge, centre hold | Yes, hand-authored only | The planner never chooses them. |
| Vocal over a bed, measured stem layer, same-song handoff, intro loop | Yes | |
| Album segue (cue repeat or echo of the last words) | Yes, by transition override | Loads Echo itself. |
| Openers (`echo_tease_drop`, `juggle_intro`, `juggle_brake_intro`) | Yes, by note | |
| Flourishes (`stutter_fill`, `censor_fill`, `loop_roll`, `transformer_cut`) | Yes, in the showcase profile | See problems 3 and 4 below. |
| Abrupt exits (`echo_out_exit`, `filter_drop_exit`, `brake_out`, hard cut) | Only with Ernest's `abrupt_reason` | Refused otherwise by planner and runner. |
| **Combo 1** `echo_high_pass` handoff | Only where hand-authored (the Say I experiment plan; on 2026-12-24 also five transitions of `hip-hop-anthology-vol-01`, gone since its duplicates were removed that night) | See problem 1. |
| **Combo 2** `slip_filter`, **combo 3** `echo_fader` | **No.** One-deck auditions on an empty deck | "Not a mid-set command" by design. |
| Pitch play, TikTok demos (tempo ramp, scratch out, hook swap, loop chops, catch and drop) | No. Standalone demos | `docs/live_experiments/`. |

## 2. Problems found

1. **Combo 1 cannot run on the Mixxx that is installed.** The handoff refuses
   the old control server before it touches anything: it requires
   `timing_thread: dedicated`, and `/Applications/Mixxx.app` (built
   2026-07-15) answers a plain `pong`. The rebuilt app at
   `repos/mixxxes/mixxx/build-arm64-make/stage/Mixxx.app` (2026-11-18) has the
   dedicated worker. Until Ernest switches to it, no combo can play inside a
   mix, whatever the plan says. That build also carries Mixxx's own fix for a
   "rare off-by-one beat issue with quantize and sync".
   **Resolved 2026-12-24:** at Ernest's request the fork's `master`
   (`0852e67f1a`) was built clean and installed as `/Applications/Mixxx.app`.
   Combo 1 then ran to the end 4 times out of 4 in silent runs of the Say I
   experiment plan. It has not been heard on this build. See
   `docs/BUILD_MIXXX.md`.
2. **A failed combo ended the whole run.** The handoff is strict on purpose
   (50 ms deadlines, no retry, no guessed timing) and it cleans up, but the
   error then stopped the mix. **Fixed:** the full-mix command now carries on
   with a plain gentle blend, or restarts the incoming song if both decks had
   been stopped. An audition still stops on the failure. The combo is never
   retried.
3. **A censor fill moved the blend three beats.** The gesture waits one beat
   and reverses for two; the anchor waits one more. An odd count puts the
   incoming snare on the outgoing kick, on every blend that used it. **Fixed:**
   padded to a whole bar, like the stutter fill.
4. **Three moves are labels only.**
   - `eq_dip_out_mid` and `eq_kill_out_high` do not dip the mids or cut the
     highs. Any of the three EQ names only switches on the low-EQ ramp. The
     branches that would move mid and high are never called.
   - `optional_loop_roll_out` sets a 4-beat loop and releases it 0.4 s later.
     The loop never wraps, so nothing is heard.
   - `bass_swap` as a "flourish" adds nothing: the low handover happens anyway.
   The playbook's scorecard still calls the bass swap "instant, midpoint"; the
   code has been gradual for months. Not changed here: wiring real mid and
   high moves changes how every blend sounds and needs Ernest's ear.
5. **The combo handoff still aborts on one slow fader reply.** The standalone
   combos got a wider limit for ramp steps on 2026-12-21 (150 ms for a fader
   or filter step, 50 ms kept for beat edges). The handoff used in a mix did
   not: every one of its steps is still held to 50 ms. Not changed here,
   because the 50 ms rule was Ernest's explicit instruction for the handoff.
6. **Combos 2 and 3 have no way into a mix.** They need an empty deck and
   refuse to take one over. To use them mid-set they need an "accent on the
   playing deck" form: run for one phrase end, restore every control, never
   stop the deck, and give up silently if a step is late.

Also fixed this pass, outside the combos: the cause of the occasional
one-count miss (a song parked one beat before its cue), with a landing check
that repairs it before the fade. See
[`requirements/backbeat-start-safety.md`](requirements/backbeat-start-safety.md).

## 3. What to adopt, in order

Ranked for Ernest's rules: continuous music, gentle faders, snares together,
vocals respected, 1990s to 2000s hip-hop and R&B with short intros.

| # | Technique | Why | What exists | What is missing |
|---|---|---|---|---|
| 1 | **Intro loop on the incoming** (research A2) | Most hip-hop records have 1 to 4 clean bars, not 8. Looping them makes the bed for a long gentle blend without talking over a verse. The most widely taught fix. | `outgoing_intro_loop_8_bars` loops the outgoing; `bed_loop` loops a bed. | A move that loops the incoming's vocal-free intro from the start of the blend and releases it on beat 1 of the outgoing's next phrase. Needs the intro length per song (lyric timeline already gives the first word). |
| 2 | **Outro loop on the outgoing** (A3) | The same, for records that end on a vocal or a fade. | Loop controls, `exit_before_seconds`. | A move that loops the last clean bar or two under the fade and takes the fader to zero before releasing. Never release into the ending. |
| 3 | **Real EQ blending** (Phil Harris 16-bar; research A1) | Bass cut on the incoming, bass swap on a phrase "1", then mids and highs of the outgoing taken away slowly. Today only the low EQ moves. | The gradual low handover. | Mid and high ramps, and the incoming entering with its low cut (Ernest's 2026-07-14 note says hip-hop needs the bass kept: try it on the outgoing side first). One variable per audition. |
| 4 | **Filter fade** (A5) | For busy overlaps and for swing that will not sit: the incoming enters high-passed, the outgoing is swept away. | `filter_sweep_out` (low-pass, outgoing). | High-pass "ghost-in" on the incoming, returning to neutral on a phrase "1". |
| 5 | **Combo 1 as a phrase-end accent** | Ernest liked it at wet .50 with a 16-beat exit and a clean 16-beat entry. 2026-12-24: he likes it on the rebuilt Mixxx but hears a silent gap between the songs. | The handoff, now safe to fail inside a mix. Since 2026-12-24 the incoming can start inside or before the exit, beat-locked once (`docs/EXPERIMENTAL_FX_COMBOS.md`). | 2026-12-24, evening: he likes neither overlapped version and wants the Echo clearly heard while deck 2 comes up. The Echo can now start while deck 1 is still at full (`--fx-lead-beats`). **He tuned it himself the same evening: "this sounds like fire and is fantastic".** His setting is the starting point for any combo 1 blend (cheat sheet: top of `docs/EXPERIMENTAL_FX_COMBOS.md`). He then heard the five anthology transitions and likes them all, "largely because the backbeat matching is great". |
| 6 | **Hook doubling** (A4) | Repeats an 8-bar hook to cover a 16-bar intro. | Beat jump, hot cues, the skip machinery. | A planned jump back 16 or 32 beats at a hook end, landing before a clean bar. |
| 7 | **Stem handover, one drummer at a time** (A8) | Removes vocal clashes and snare flams at the root. | Stem separation and measured stem layers. | Mixxx cannot make stems live, so this means prepared stems per song. Worth it for a few showpiece seams only. **2026-12-25:** the voice half of it can be auditioned (`--voice-lead-beats`, top of `EXPERIMENTAL_FX_COMBOS.md`); not heard yet. |
| 8 | **Drum-loop bridge** (A6) | The continuous answer to a key or tempo clash, instead of a cut. | Three and four deck layering experiments. | A neutral loop library and a third deck in the runner. |

Use sparingly, as moments: wordplay on a shared word, a tease of the next
record, drop on the four for a vocal pickup, the TikTok scratch-out over an
eight-bar intro. None of these should be a habit, and none is a repair.

Practice rules worth adopting as planner rules (research section B):

- The cue belongs on the first downbeat of the first full phrase, not the
  first transient. An early vocal gets its own cue.
- Leave out of the hook, not over a verse. Let the outgoing vocal finish its
  phrase. Two raps at once for 16 bars is the classic trainwreck.
- Match the snares, not the kicks. A flam means the phase needs a nudge of
  milliseconds, not a beat. A whole beat out needs a one-beat jump. These are
  different faults and the run log now tells them apart.
- Tempo within 4 to 5% for a blend. Beyond that, a bridge or a different pair.

## 4. Where the combos would go in the anthology

Candidate seams from the 2026-12-23 pass, all at phrase ends and none over a
verse: Right Back At You → Freestyle, Life's A Bitch → Arsenal Mix, Arsenal Mix
→ Remix, Crush on You → the Lil Doug version, About Me → About Me (Original).
All five were authored on 2026-12-24 at Ernest's word, as the Echo exit
inside the existing blend, each with its old blend kept as the fallback
(`docs/requirements/requests/2026-12-24-anthology-combo1-five-transitions.md`).
They first shared the timing of the two overlapped Say I versions he did not
like. The same night all five were re-timed to the setting he tuned by ear
(`docs/requirements/requests/2026-12-24-combo1-ernest-pick-in-the-plans.md`).
He heard them that evening and likes all five. They left the mix the same night,
when he removed the duplicates: each joined two versions of one song.

## 5. Checking a plan's backbeats

Since 2026-12-24 a Build ends with this check and settles what it can by itself.
The commands below are for a mix that must not be built again, and for the
measurement a newly added song needs once.

```sh
# once per plan, and again after adding songs (first run downloads an 80 MB model)
uv run --with beat-this --with soundfile python -m brain.downbeat_frames --plan <slug>

# every blend of the built plan, as it will play
uv run python -m brain.backbeat_check --plan <slug>

# correct only the blends that two independent reads call one beat apart
uv run python -m brain.backbeat_check --plan <slug> --write
```

After a run, `brain/data/runs/mix-<time>-<slug>.jsonl` has one line per blend
saying whether the incoming song came in on its planned beat and whether a
repair jump was needed.
