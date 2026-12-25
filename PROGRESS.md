# PROGRESS — current state & next steps (for any agent harness)

## 2026-12-25 — the 224-song anthology is built; why blends were "so close"; the old voice over the next beat

Ernest, 2026-12-24 at 23:37 and 23:42: merge and clean up, double-check the
transitions that got built, keep Deep Cover → Twinz and The Message → Dead
Presidents II together, build the mix from the songs he added, and judge six
TikTok videos. **Nobody has heard the new mix or the new technique.** Merged to
`master` on 2026-12-25 at his word (`fix/anthology-224-songs`, then
`feat/voice-over-next-beat`); not pushed.

- **Done at his word.** `feat/versioned-dj-notes` is in `master` (`ff9acdb`); the
  212 junk test bunches are out of his library (backup:
  `Data/claw-dj-backups/library-before-test-bunch-cleanup-2026-12-24/`).
- **The mix.** `hip-hop-anthology-vol-01`: 224 songs, 223 blends, built with "Mix
  to listen", every noted start, limit, passage and pair in place. 205 blends
  measure together. For his ear: 21, 93, 94, 97, 113, 114, 122, 124, 130, 153,
  154, 183, 186, 187, 190, 193, 211, 212. Before tonight's changes:
  `Data/claw-dj-backups/hip-hop-anthology-vol-01-as-built-2026-12-25/`.
- **Why "so close".** The snares one count apart was only one cause. In 11 blends
  Mixxx's beat lines sit 70 to 360 ms beside the music, a full mix started 8 of
  12 blends a bar early or up to two bars late, and a nudge landed 60 ms short.
  All three are fixed. On the decks, silently: 25 of 25 blends started on the
  planned beat, and the nudges land within 0.1 ms.
- **In place with the merge.** The player is rebuilt (`cd core-rust && cargo build
  --release --offline -p clawdj-cli`) and the plan has its last five timing fixes:
  87, 147, 148, 161, 212. The plan before those five:
  `Data/claw-dj-backups/hip-hop-anthology-vol-01-before-last-five-fixes-2026-12-25/`.
  A checkout from before the merge still starts blends beside their planned beat,
  and refuses those five nudges or gets them wrong.
- **An order for this mix only.** Album Intro → The Message → Dead Presidents II is
  a bunch in this plan and no shared note: "this ordering is just specific to this"
  mix (Ernest, 2026-12-25).
- **The videos.** Six write-ups in `docs/research/tiktok-dj-transitions/`. One
  idea was worth building: the old song's voice stays over the next song's beat
  and leaves on the Echo. `audition_transition --voice-lead-beats N`, 8 to 32. It
  needs no change to Mixxx. Run silently on the decks, start to finish, on 143
  (Hey AZ → The Pressure) and 167 (I'll Be There For You → One Love Remix): voice,
  drums and Echo each moved on their beat. How it sounds is open. Settings:
  `docs/EXPERIMENTAL_FX_COMBOS.md`.
- **Restart the editor** before pressing anything in it. The one running since
  2026-12-24, 23:04 still has the Build from before both merges, and that Build
  would replace this mix.
- **Written down.** `docs/requirements/requests/2026-12-25-anthology-224-songs-double-check.md`,
  `docs/requirements/requests/2026-12-25-voice-over-the-next-beat.md`, rules BL1
  to BL6 in `docs/requirements/backbeat-start-safety.md`. Prompts edited by hand
  with code and tests; no PDD apply, sync or certification was run.
- **Tests.** 1,236 Python tests (1 skipped) and 85 Rust tests pass.
- **Not possible yet.** Lifting vocals and treble for one passage, repeating a line.

## 2026-12-24 late — versioned DJ notes; Build settles one-beat misses

Ernest liked all five anthology echo transitions (36, 52, 53, 68, 99: "even
where it's not perfect, it's fine, largely because the backbeat matching is
great") and asked for versioned DJ notes that agents and the GUI pick up.
Merged to `master` the same night at Ernest's word, with
`feat/combo1-ernest-pick` below it; not pushed.

- **Notes.** `dj_notes/*.toml`: 58 songs and 10 order notes, his 35 typed
  library notes included. `python -m brain.shared_notes status | add | save`;
  the editor has them under Curate set. Rules: `AGENTS.md`, "DJ notes".
- **Already in his library** (added 2026-12-24; typed notes unchanged). Backup:
  `Data/claw-dj-backups/library-before-versioned-dj-notes-2026-12-24/`.
- **Build** follows starts, limits, skips and order, then ends with a second
  snare read (`backbeat_check.settle_new_build`). Trial on a copy, 189 songs:
  129 blends together, 57 marked "check by ear", none known to be apart. Nobody
  has heard it. A start from a note never slides.
- **Echo handoffs** get 8 beats to prepare instead of 2; his first try of 36
  had missed its beat. Checked silently on the decks.
- **His real plan** was rebuilt later that night, at his word (entry above). Build
  drops hand edits; the five echo transitions each joined two versions of one
  song, so they went with the duplicates.
- **Written down.** His exact words and the evidence:
  `docs/requirements/requests/2026-12-24-versioned-dj-notes.md`. The rule for
  corrections in a Build: `docs/requirements/backbeat-start-safety.md`, SR1-SR7.
  Prompts, `architecture.json`, a user story and the guides are up to date; no
  PDD apply, sync or certification was run.
- **Done since:** The Look Of Love is in, the 212 test bunches are deleted.
- **Not possible yet:** lifting vocals and treble for one passage, repeating a line.

## 2026-12-24 night — Ernest's combo 1 setting is in both plans (one pair heard)

He tuned Say I transition 3 himself ("this sounds like fire and is
fantastic"), asked to have the options remembered as "highly suggested
guidelines", and to have them applied to the plan. Merged to `master` with the
entry above; not pushed.

- **The setting.** Deck 2 enters 32 beats before deck 1 is gone and rises over
  32; deck 1 stays at full for 16, its Echo on after 8, then leaves over 16;
  wet .75, feedback .60. Written down at the top of
  `docs/EXPERIMENTAL_FX_COMBOS.md`, in the last lines of
  `python -m hands.audition_transition --help`, and in `AGENTS.md`.
- **Say I plan.** Transition 3 plays what he heard, with no flags. The
  call-out moved to the second hook (76.66 s of the instrumental), because the
  longer blend is still on its deck at the old place. Transition 4 had the
  silent gap; it has his setting now.
- **Anthology.** 36, 52, 53, 68 and 99 re-timed: same numbers, start beats
  383, 264, 209, 352, 288 chosen per pair. Old blends still kept as fallbacks.
- **Fixed on the way.** A mix or audition started within about two seconds of
  another song lost its combos: Mixxx was still showing the song in its window
  title and the start-up check could not find the window (`ui_labels`).
- **Checked silently.** All six changed transitions, and three runs in a row
  (Say I 3, call-out, 4; anthology 52, 53; blend, 36, blend). Both snare reads
  agree on all of them.
- **Tests.** Python 1,116 with the same three failures as `master`; no Rust
  change; strict lint on the two edited prompts.
- **Open: his ear.** Only Say I 3 has been heard. Next: the five, Say I 4 and
  the call-out's new place. **Build** still loses the anthology's hand edits.
- **Undo.** `Data/claw-dj-backups/combo1-ernest-pick-2026-12-24/`.

Why each start beat, numbers and limits:
`docs/requirements/requests/2026-12-24-combo1-ernest-pick-in-the-plans.md`.

## 2026-12-24 evening — Combo 1: Echo while deck 1 is still up (heard: "fire")

Asked by Ernest after hearing this morning's overlapped versions of the Say I
experiment's transition 3: **he likes neither** (lead 16, lead 24). He wants
deck 1 brought down later and its Echo clearly heard while deck 2 comes up,
and parameters to tune that. Merged to `master` by fast-forward on 2026-12-24
at his word (from `feat/combo1-echo-while-held`, which carried
`feat/anthology-combo1`); not pushed.

- **His pick, by ear, the same evening** ("this sounds like fire and is
  fantastic"; "highly suggested guidelines"):
  `--incoming-lead-beats 32 --incoming-fade-beats 32 --fx-lead-beats 24 --fx-wet .75 --fx-feedback .60`.
  Cheat sheet: top of `docs/EXPERIMENTAL_FX_COMBOS.md`.
- **New flags.** `--fx-lead-beats` (when the Echo starts), `--fx-feedback`
  (how long it repeats), `--fx-filter-rise-beats` (how slowly deck 1's bass
  goes). Table with ranges: top of `docs/EXPERIMENTAL_FX_COMBOS.md`.
- **Why the Echo was lost.** It always came on half-way down deck 1's fade,
  and Mixxx feeds a deck's Echo from behind its channel fader. Offline
  estimate: 10 to 21 dB under everything else in the two versions he disliked,
  3 to 5 dB under in the one he likes, 0 to 5 dB under for six bars now.
- **In the handoff.** `fx_combo.effect_start_beat` may be negative, down to
  minus `outgoing_hold_beats`. At 0 or later nothing changes.
- **Checked silently.** Five runs on the decks, all inside the 50 ms deadline;
  deck 1 at 100% with the Echo on for 16 beats while deck 2 rose to 50%. The
  saved recipe hit its old times exactly.
- **Rebuild the player with `cargo build --release -p clawdj-cli --offline`.**
  `-p clawdj` builds only the library and leaves the old player in place.
- **The five anthology transitions had the buried timing.** Re-timed the same
  night (entry above).
- **Tests.** Python 1,114 with the same three failures as `master`; Rust 83,
  clippy and fmt clean; strict lint on the three edited prompts.
- **Open.** Nothing here; his pick went into both plans (entry above).

Request, numbers and limits:
`docs/requirements/requests/2026-12-24-combo1-echo-while-held.md`.

## 2026-12-24 — Combo 1 on five anthology transitions (unheard)

Asked by Ernest ("please go ahead", no backup needed). Merged to `master` the
same day. **Nobody has heard any of the five.** The plan file `brain/data/plans/hip-hop-anthology-vol-01/mix_plan.json`
is edited in place; pressing Build still loses hand edits.

- **The five.** 36 Right Back At You → Freestyle, 52 Life's A Bitch → Arsenal
  Mix, 53 Arsenal Mix → Remix, 68 Crush On You → the Lil Doug version,
  99 About Me → About Me (Original). Audition:
  `.venv/bin/python -m hands.audition_transition --plan hip-hop-anthology-vol-01 --transition 36`.
- **Shape (replaced the same night, top entry).** Same start beat and incoming
  cue as before. The incoming rises over 16 counts; the outgoing stays up 1 to
  9 counts, then a 16-count exit with Echo and high-pass on its last 8;
  tempo-matched and beat-locked once.
- **Safe in a stream.** Each event keeps its old blend (`fx_combo_fallback`).
  In a full run a combo that cannot run, or an effect unit that cannot be
  reserved at start, costs only the effect: the old blend plays on its planned
  beat. Forced twice in silent runs. An audition still stops on a failure.
- **Code.** Up to twelve handoffs per run; `tempo_lock`; the incoming is
  parked again after quantize goes off (Mixxx moved one song from 0.2381 s to
  0.0131 s); rides may wait on the source clock and hand over to an ordinary
  blend (`source_clock_ready_beats`); the plan checker covers beat-locked
  handoffs. The Rust binary was rebuilt.
- **Undo.** `Data/claw-dj-reviews/anthology-combo1-2026-12-24/revert.py --write`
  (optionally with transition numbers) puts the old blends back from the plan
  itself; in check mode it reproduced the earlier plan byte for byte.
- **Tests.** Python 1,111 with the same three failures as `master`; Rust 82,
  clippy and fmt clean; strict lint on the edited prompts.
- **Open.** Superseded the same night: re-timed to the setting he tuned (top
  entry).

Request, table and limits:
`docs/requirements/requests/2026-12-24-anthology-combo1-five-transitions.md`.

## 2026-12-24 — Combo 1 can overlap without a gap (heard: neither version liked)

Asked by Ernest after auditioning the Say I experiment's transition 3 on the
rebuilt Mixxx: he likes the Echo exit, but the level falls to silence between
the songs. Merged to `master` by fast-forward on 2026-12-24 at Ernest's word
(from `feat/combo1-overlap-keeps-level`). **Verdict, same evening: neither lead
16 nor lead 24 is liked**; see the top entry. The saved plan is unchanged.

- **Try it.** Same audition command plus `--incoming-lead-beats 16` (deck 2
  rises as deck 1 falls) or `--incoming-lead-beats 24` (deck 2 comes in two
  bars before the fade; the level stays full). The audition prints an
  estimated combined fader level for each.
- **New in the handoff.** `fx_combo.outgoing_hold_beats` holds the outgoing at
  full so the incoming can start before the fade; `incoming_lead_beats` goes
  to 48; `fx_combo.phase_lock` aligns the incoming's beat to the outgoing's
  once, right after it starts. Defaults are unchanged: with neither field the
  compiled event list is identical to before.
- **Why the lock.** A timed `play` takes effect at the next audio buffer.
  Measured silently on the decks: 20.8 ms late without the lock, 0.02 ms with
  it. Read `beat_distance` for this; `playposition` is refreshed only about 15
  times a second.
- **Measured for this pair.** Both snare reads agree the snares share grid
  beats at this cue and anchor; the drums sit within about 3 ms of the grids.
- **The Rust binary was rebuilt** (`core-rust/target/release/clawdj`). The
  branch's Python needs it; `master`'s Python also runs with it.
- **Tests.** Rust 81 passed, clippy and fmt clean. Python 1,089 with the same
  three failures as `master`. Strict lint passes on the three edited prompts.
- **Open.** Nothing here; the top entry carries on from the verdict.

Request, numbers and limits:
`docs/requirements/requests/2026-12-24-combo1-overlap-keeps-level.md`.
Evidence: `Data/claw-dj-reviews/combo1-overlap-2026-12-24/`.

## 2026-12-24 — Mixxx rebuilt from the fork's `master` and installed in /Applications

Asked by Ernest: rebuild and reinstall Mixxx so that combo 1 can run. Done on
this Mac. **Nothing was heard.** Every check ran silently (system output
muted, Mixxx master gain at 0, deck volumes at 0) and every level was put
back. No code changed. These notes were merged to `master` by fast-forward on
2026-12-24 at Ernest's request (from `docs/mixxx-rebuild-2026-12-24`); not
pushed.

- **Installed.** `/Applications/Mixxx.app` is now the fork
  `repos/mixxxes/mixxx`, branch `master`, commit `0852e67f1a`
  (`2.7-alpha-450-g0852e67f1a`, built 2026-12-24). Its ping answers
  `control_api_version 2`, `timing_thread dedicated`,
  `owner_thread_deck_count true`. `open -a Mixxx --args --control-api-port 9995`
  starts this copy. `Mixxx Stock.app` (official 2.5.6) was not touched.
- **Why a real build was needed.** The July app answered a plain `pong`. The
  November staged app had the worker thread but not `list`,
  `list_builtin_effects`, `select_builtin_effect` or the deck-count flag that
  the Rust client uses. `master` had never been compiled in full on this Mac.
- **How.** Recipe and details: `docs/BUILD_MIXXX.md`. cmake 4.4.5 and ninja
  1.13.2 were installed with Homebrew. The build fetched Mixxx's pinned
  dependency bundle `mixxx-deps-2.7-arm64-osx-rel-ee6dc7fe` (checksum
  verified). Build folder `build-arm64-2.7`; 1,161 steps in about 3 minutes.
  Nothing was changed or committed in the fork.
- **Tests on the build.** The fork's 6 control API tests and its 3 real-mixer
  runs driven by `core-rust/clawdj/examples/mixxx_decks.rs` pass; that closes
  the "clean build" gate in the fork's `docs/control-api-mixer.md`. Mixxx's
  own suite: 1,313 pass. Not passing, all in upstream code the fork does not
  touch: 4 controller-script timer tests; 1 first-sound test, which the older
  build fails with the same numbers, so decoding is unchanged; 1 QML start-up
  test that crashes the test program. Two more fail only after other tests
  and pass alone.
- **Checked on the installed app, silently.** All 506 controls claw-dj names
  exist. Same decoders, same speaker and latency, same access to the two
  music folders. 30 of 30 reloads parked on the cue. 18 of 18 judged blend
  starts landed on the planned beat, on the same ten anthology seams and with
  the same readings as on the July app. 6 of 6 parked-early faults and 3 of 3
  dropped jumps were repaired. One full pass through `run_plan`.
  **Combo 1 ran to the end 4 times out of 4** (Say I experiment plan,
  transitions 3 and 4) inside its 50 ms deadlines. The library database is
  unchanged apart from one play count from the tests.
- **Rollback.** `Data/claw-dj-backups/mixxx-app-before-reinstall-2026-12-24/`
  holds the July app as a zip, verified identical.
  `Data/claw-dj-backups/mixxx-settings-before-reinstall-2026-12-24/` holds the
  settings and library database from before the new app first ran.
- **Found on the way: quit Mixxx from its own menu.** A quit request from
  outside the app (a script, `osascript`) ends Mixxx at once without its
  normal shutdown, so settings changed in that session are not saved. Both
  builds do this. The agent's quit of the July app therefore dropped any
  preference changes made inside Mixxx between 12-21 and 12-24. The library
  database was not affected. The new build has not yet done a normal
  save-on-quit; the settings backup above covers that first one.
- **Known difference.** Nine Apple Audio Unit effects time out while the new
  build starts and show no parameters. All nine are in the hidden effect
  list; claw-dj uses built-in effects only.
- **Evidence:** `Data/claw-dj-reviews/mixxx-rebuild-2026-12-24/` (build and
  test logs, the control comparison, the silent test output and scripts).
- **Next.** Combo 1 can now be authored on anthology seams
  (`docs/TRANSITION_TECHNIQUES_AUDIT_2026-12-23.md`, section 4), one audition
  each. Combos 2 and 3 still need an in-mix form. The playlist editor that
  was already running still has old code; restart it before any Build.

## 2026-12-23 (evening) — Why a blend was sometimes one count off; landing check; plan checker; combo audit

Merged to `master` on 2026-12-23 at Ernest's word ("yes please go ahead"): a
fast-forward from `45817a5` of the four commits of work found in the tree
(`fix/pending-mix-fixes-2026-12-23`) and then `fix/land-on-the-planned-beat`.
Not pushed by the agent. **Nothing here was heard.** Mixxx was used silently
(both channel faders at zero) with Ernest's permission.

- **Root cause of the occasional one-count miss.** The start sequence is exact
  (112 of 112 silent starts). About one load in forty left the incoming song
  parked exactly one grid beat before its cue: Mixxx re-seeks a fresh deck to
  its own beat-snapped intro marker, and the runner accepted anything within a
  second as "verified". The log even said `cue 0.60s verified at -0.06s`. A
  third of the anthology's songs have a first beat far enough in for that to
  be a whole beat. Detail: `docs/requirements/backbeat-start-safety.md`,
  2026-12-23 follow-up.
- **Fix 1.** `cue_deck` parks a cue within 12 ms and puts it back until it
  holds. Never raises, never touches quantize.
- **Fix 2.** `hands/landing.py`: after every ordinary synced start, before the
  fade, the runner reads which beat the incoming deck came in on and jumps it
  back if it is a clean beat off. Every blend now prints a `landing:` line.
  `--landing fix|check|off`. One line per blend also goes to
  `brain/data/runs/mix-<time>-<slug>.jsonl` (`hands/run_log.py`).
- **When Ernest reports a blend off by a count, read its `landing:` line
  first.** "came in on its planned beat" means the plan is wrong (use the
  checker). A repair or a warning means the run slipped.
- **The 0.6 s pause before the one-beat jump is gone.** It changed nothing in
  48 silent starts; it was treating a parked-early song, which cancels the jump.
- **Plan checker.** `uv run python -m brain.backbeat_check --plan <slug>`
  measures every blend of a built plan with two reads: the planner's drum read
  and a snare lattice from Beat This! frames (`brain/snare_lattice.py`,
  `brain/downbeat_frames.py`). `--write` toggles the one-beat jump only where
  both reads say one beat apart. Frames:
  `uv run --with beat-this --with soundfile python -m brain.downbeat_frames --plan <slug>`.
  Frames for both hip-hop plans (276 songs) are stored beside the library index.
- **State of the two hip-hop plans:** no blend is called one beat apart by
  both reads. Anthology: 74 together, 34 likely together, 1 disputed (121
  Follow The Leader → Juice), 1 likely apart (119 Hardcore → Terrordome), 8
  unknown (43, 88, 89, 91, 92, 108, 109, 113). Sunday: 95 together, 39 likely,
  1 disputed (85), 4 likely apart by the new read alone (61, 126, 154, 155),
  one half a beat out (129), 17 unknown. These are the ones to audition.
- **R&B finding.** Many slow jams are gridded at twice their tempo (60 BPM at
  120). The planner's odd/even snare question does not apply to them; that is
  most of what it got wrong on vol. 2. The lattice read handles it. Build uses
  it since 2026-12-24.
- **Combos.** A failed FX handoff no longer ends a full mix (`--combo-failure`,
  default `continue`; an audition still stops). A censor fill is padded to a
  whole bar (it was three beats, an odd count). **Combo 1 cannot run on the
  installed Mixxx at all:** it needs the rebuilt app with the dedicated control
  worker. Audit and what to adopt: `docs/TRANSITION_TECHNIQUES_AUDIT_2026-12-23.md`.
- **Left for Ernest:** Say I (Clean) in R&B vol. 2 and 3 asks for 0:00. The
  start he approved on 2026-10-22 was the rare parking at 0.3686 s (2 loads in
  30). It now always starts from 0:00. Pinning the cue to 0.368617 s would
  play the approved start every time.
- **Branches cleaned up.** Nine stale local branches deleted after a bundle
  backup: `Data/claw-dj-backups/branch-archive-2026-12-23/`. The two work
  branches above were deleted once merged. Kept, unfinished:
  `feat/snare-align-blends`, `wip/snare-align-blends-rebase`.
- Tests: 1,081, with the same three failures as on `master`
  (`test_audition_starts_only_on_press_and_steps_by_number`, two in
  `test_plan_integration`). Rust: 78 pass.

## 2026-12-23 — Hip-Hop Anthology vol. 1: one-beat seams corrected, Heaven & Hell moved late

Ernest: "some of the transitions are beautiful ... some transitions for
backbeat matching is off by 1 count"; "Heaven & Hell ... should be played more
toward the end". `brain/data/plans/hip-hop-anthology-vol-01/mix_plan.json` was
edited in place. **Measured and dry-run only; no changed seam has been heard.**

- **Do not press Build on this plan.** The artifact is hand-edited (October
  exits, December opening, this pass). The changes are not mirrored in
  `notes.json` / `transitions.json`, so a Build re-times it and loses them.
  Backup, and the measuring scripts:
  `Data/claw-dj-backups/hip-hop-anthology-vol-01-before-backbeat-pass-2026-12-23/`.
- **Cause.** This plan predates `backbeat.snares`. Where count 1 was
  unresolved the planner withheld the correction, and the October review
  removed 53 more, so those seams played as they fell: some together, some one
  beat apart.
- **Fix.** `snare_align` on 50 existing seams, chosen by two separate reads
  (the planner's percussive read and a kick/snare-band read) at each seam's
  real start beat and cue. The planner's rule and the band read were both right
  on all 8 hip-hop seams Ernest has judged; on slow R&B they are weaker. 66
  seams keep their exact timing, including The Message -> Dead Presidents II.
- **The jump depends on the start beat.** It is right or wrong for one exact
  start beat and cue. Do not copy it between plans or keep it after a reorder.
- **Firm Family (seams 5 and 6)** has a double-time grid whose real beats are
  the ODD grid beats (snare on grid 1 and 5 of 8). `measure_real_beats` said
  even. Its cue and exit moved one grid beat, which is half a real beat.
- **Heaven & Hell** went from song 5 to song 101, before North Star (Jewels),
  its album neighbour (78.0 -> 79.3 BPM). New seams: 4, 100, 101.
- **Still doubtful, left alone:** 119 (Hardcore -> Terrordome: Terrordome's grid
  is half a beat out until about beat 450, which a one-beat jump cannot fix),
  88 and 89 (Feel My Pain, no clear snare), 121 (Follow The Leader -> Juice).
- **Not done:** the three FX combos. They abort when a beat edge is late, and
  an abort would stop a set this long. They need a path that restores the deck
  and carries on before they go in a full mix.

## 2026-11-29/30 — Hip-Hop Sunday by ear: one-beat seams, album segue, Warning and Drugs

Branch `feat/echo-last-words-segue` (on top of the merged stem-layer work).
Ernest listened live and by audition; what he said is quoted.

**Off-by-one seams: what they are.** A blend whose body says `bar_guessed`
is one the planner left alone on purpose (since 2026-10-23) because count 1
is unresolved. There are two kinds, and the plan now says which
(`backbeat.snares`):

- `one_beat_apart`: the snares measure one beat apart and the correction is
  withheld, so the blend plays kick on snare. Ernest heard **six of six** of
  these "off by 1 beat" (Legal Drug Money → Warning, Knowledge God → Who Shot
  Ya, One More Chance → I Really Want To Show You, that → What You Want,
  Warning → Drugs, Supa Star (Instrumental) → Streets Is Watching; snare reads
  from 0.29 to 0.92). With an incoming `snare_align` note the first one he
  re-heard was right: "transition backbeat matches great job".
- `together`: the snares already coincide and only the count is unknown.
  A jump there breaks a blend that matches.
- The one blend he praised unprompted (What You Want → Lookin' At Me) was
  `matched`.

**My mistake, corrected.** I batch-added `snare_align` to 19 seams by
comparing the two songs' raw snare parities. That is only the mismatch test
when the anchor and the cue are both even; five of the 19 were `together`
seams (the cue or anchor was odd) and the jump would have broken them. They
were removed before anyone heard them. Use `backbeat.snares`, never the raw
parities. `backbeat.one_beat_jump` is true when the plan jumps.

**State of the plan.** 18 `one_beat_apart` seams carry the jump: his six by
ear (the Warning → Drugs one is now a segue) and the ones where both reads
the planner used are 0.5 or higher, his rule ("fix only the seams where both
sides read 0.5 or higher, i rather be cautious"). 28 are left for his ear,
8 more are double-time grids. The jump is an incoming-track note, so **it
goes stale when the song before changes**: after any reorder, check each
noted song still follows the same song.

**Album segue** (`hands.run_mix_plan.perform_album_segue`, set per pair with
`transition set --technique album_segue --effects '{"album_segue": {...}}'`):
the outgoing record plays at full level to `outgoing_end_seconds`, its dry
signal closes over 40 ms and the deck stops, and the next record starts from
its cue. Optional `repeat` (a cue repeat of the last words, no effect
needed) and `echo` (only a chosen window feeds Mixxx's Echo; the repeats
ring on). The first echo was silent because **no Echo was loaded**: the FX
combo code empties unit 2 after itself, and the old "loaded once by hand"
convention no longer holds. The segue now loads Echo by its position in this
machine's `effects.xml` (17 here; read every time, never hard-coded), uses it
only if the slot is empty or already holds Echo, and puts the unit back as
found. The older `echo_out_exit` move still skips silently without an Echo.

- *Opening:* Nas "Album Intro" from 0:00, whole, into "The Message" from
  0:00 at 2:22.4, with "it was written" (2:20.9–2:21.75, word times from a
  local Whisper pass) cue-repeated twice. He asked for "a basic cue" after
  the silent echo. Unheard in this form.
- *Warning → Drugs:* "we want to hear Biggie's last verse and last word ...
  echo out". Measured: Warning's beat stops at 2:50.6, "hold on, I hear
  somebody coming" ends at 2:52.2, the skit starts about 2:52.4. Library note
  now `mandatory_end_seconds=172.35` (it was 172, which clipped "coming").
  Warning plays to 2:52.26, "coming" feeds the Echo, Drugs starts from 0:00.
  Drugs's library note: bring it in from the very start (`cue_seconds=0`).
  Unheard.

**Other plan changes he asked for.** The running order is pinned by one
ordered bunch of all 166 songs (he likes the order "for the most part").
Careless Whisper with the UGK vocal and the slow run moved to the 76–80 BPM
pocket after "Can I Live". Supa Star (Instrumental), which he "really
like[s]", is its own song between "22 Two's" and "Streets Is Watching".

**Later the same night.** Ernest heard two of these and approved them:
Warning → Drugs ("this is fire, great job!!!") and Supa Star (Instrumental) →
Streets Is Watching with the one-beat jump ("good job here because Streets is
Watching is very syncopated actually"). Both are recorded in the plan as
heard. He asked for a third "it was written" cue on the opening (set;
unheard). He does not want a trimmed `.wav` of Warning ("we should mix live
please"), so ending skits now use **`exit_before_seconds`**: the planner
bounds the song exactly as `mandatory_end_seconds` does, but the original
file plays and nothing is cut. See `docs/SOURCE_AUDIO_BOUNDARIES.md`.
Warning's library note is `exit_before_seconds=172.35`.

**2026-11-30, live in the full mix.** Two more `one_beat_apart` seams heard
off by one (The Message → Dead Presidents II, Dead Presidents II → Get Lifted
(Erick Sermon's Remix); he likes both pairings, recorded on the pairs). That
made eight of eight, two of them with a 0.29 read, so the confidence cut-off
predicted nothing and Ernest chose **"Fix all 26"**. 25 got the jump from
measurement (each note says so); transition 135 (Get 'Em Daddy → Careless
Whisper) did not: both grids there are double-time, so one grid beat is half
a real beat. All 45 blended `one_beat_apart` seams now jump, no other seam
does, and the set of songs with a `snare_align` note equals the set of seams
that jump. Pitfall hit on the way: two tracks share the display name "Group
Home — Supa Star", so a lookup by label put one note on the wrong record
(caught by the check, never played). **Take track ids from
`segments[n].to_track_id`, not from `to_track` labels.**

**Tests.** `tests.test_album_segue` 9, `tests.test_alignment_safety` (the
`snares` field). Full suite 971 run, the same 3 failures as master here.

**Not done.** A pair-keyed home for the one-beat jump (so reorders cannot
strand it). Nothing in the Mix page shows `snares` yet. The segue's timing
reads the 15 Hz position, so its events can land up to about 70 ms late.

## 2026-11-29 (night) — Stems layers inside a mix plan; Hip-Hop Sunday vol. 1 pass

Branch `feat/stem-layers-in-mix`, uncommitted. **Nothing here has been heard:
Mixxx was not started.** Restart the editor (`./scripts/start.sh`) before
pressing Build again: the running one still has the old code and would rebuild
the plan without any of this. Request and decisions:
[docs/intents/request__stem_layers_inside_a_mix_plan.md](docs/intents/request__stem_layers_inside_a_mix_plan.md).
No `pdd intent` run; the prompts carry dated decision sections.

**What a mix plan can do now.** An acapella-over-instrumental pair in a built
plan is played as the Stems page plays it, on the mix's own two decks:

- *Build.* `brain.mix_stem_layers.attach` (called from `plan_mix_build.build`)
  plans each `vocal_over_bed` pair with `plan_layer` and stores the layer on
  the transition as `stem_layer`. The plan lists every pair under
  `stem_layers`. A pair that cannot be measured keeps the old beatsync layer
  and the list says why.
- *Run.* `hands.stem_layer.run_layer_in_mix`, called from
  `run_mix_plan.perform_transition`. The instrumental is already playing and
  keeps playing; its tempo moves at most 1% a second, its gain and mids over
  four seconds; the vocal waits for its bar and moves by whole bars if the mix
  is late. Afterwards the instrumental returns to its own tempo and level and
  the next blend runs as usual.
- *Choices per pair,* in the acapella's DJ note: `layer_level_db`,
  `layer_tempo` (`match_vocal` default, `match_instrumental`, `compromise`),
  `layer_alone_bars` (8), `layer_count_shift` (2 or -2 to A/B count 1),
  `layer_vocal_from`, `layer_vocal_to`.
- *Choosing the pair.* Make an ordered bunch: instrumental, then acapella. An
  ordered bunch is now one unit to the order optimizer (entered on its first
  song, left on its last; `MixGraph(exits=...)`), and an acapella never seats
  it. **Rebuilding an older plan with active bunches can give a different
  order than its last build** (50 Cent tribute, heavy rotation, cooldown
  vol. 2 and 3 have bunches; their built plans are untouched).
- *Two new bare note flags:* `mix_opener` and `mix_closer` pin the ends of a
  mix without `opener_style`'s trick or `full_track`'s "play it whole". The
  closer is appended after ordering, so the blend into it is not optimized; a
  bunch that should end the mix is usually better left unpinned.
- *An acapella at another speed.* "Hey AZ (Acappella)" runs 0.42% slow against
  the 12-inch's Dirty Version, so the planner could not time it and called
  its backbeat unverified. `align_to_sibling` now finds such a speed
  difference (within 1.5%) and uses it only when both halves then agree.
  Vocal measurements re-run once (cache key `vocal|v6`).

**`hiphop-sunday-vol-01` (166 songs, Mix to listen, optimizer only).** Rebuilt
in place; the plan as Ernest built it is in
`Data/claw-dj-backups/hiphop-sunday-vol-01-before-stem-layers-2026-11-29/`.

- *The first build paired the acapellas wrongly:* Hey AZ over the 99 Problems
  instrumental, Criminology over Supa Star's. Now, all measured layers:
  - UGK/OutKast *Int'l Players Anthem* over *Careless Whisper*, opening the
    mix: the vocal's tempo (77.8 BPM, instrumental +2.3%), vocal -4 dB (his
    number), count 1 at the instrumental's 27.3 s.
  - Raekwon *Criminology* over *99 Problems (Prodigy Remix)*: the
    instrumental's tempo (100.6, vocal +2.0%), calculated level (+1.9 dB), as
    he played and saved it.
  - AZ *Hey AZ* over *Square Biz (Instrumental)*: 103.7 BPM, between the two
    (vocal +10.6%, instrumental -8.7%). The records are 21% apart, so every
    choice stretches something; this one is a guess. `layer_tempo=` in the
    Hey AZ note changes it.
- *West End Girls (Montreal Instrumental)* is a short sample: 32 counts in,
  64 alone, 32 out, from the top (`ride_beats=64; trust_ride_beats`), between
  the Hey AZ layer and the original *Square Biz*, which ends the mix.
- *Order.* Three bunches: the opening run (Careless Whisper with the UGK
  vocal, then *Get 'Em Daddy*, Nas *Album Intro*, *Wet Wipes*, *Canal Street*,
  *What You Gonna Do?*, *Tribute*, *Legal Drug Money*, *Warning*, *Dead
  Presidents II*, *Get Lifted (Erick Sermon's Remix)*: 70 rising to 87 BPM);
  99 Problems with Criminology; Square Biz instrumental, Hey AZ, West End
  Girls, Square Biz. The first build had a 15% tempo drop into *Get 'Em
  Daddy* mid-set (score 0.42); the largest step between songs is now 7.8%,
  plus 8.5% from Careless Whisper into *Get 'Em Daddy*. No tempo-gap blend
  is left.
- *Thirteen blends lengthened* with per-pair overrides
  (`transitions.json`, each with its reason). Eleven leave a song whose Mixxx
  grid is double-time (140 to 188 for a real 70 to 94 BPM): "32 beats" there
  was 16 counts, about 10 seconds; they are 64 now (48 where the blend was
  24). The blend out of Careless Whisper was 16 grid beats, 6 seconds; it is
  40 (20 counts), which leaves about 7 seconds of the record. The blends out
  of the other two instrumentals went from 20 to 32. **Gap: the builder
  counts a blend on the outgoing grid and does not know a doubled grid halves
  it.**
- *Backbeat as built:* 80 matched, 69 with count 1 guessed, 12 unverified, 1
  locked. Nothing was nudged or jumped by me.
- *Left alone, worth a listen:* the same song twice in a row at 13/14 (*I
  Shot Ya* remixes), 48/49 (*Supa Star* and its instrumental), 78/79
  (*Loungin*), 112/113 (*Shook Ones* freestyle into Pt. II); the low-scoring
  blends *Get 'Em Daddy* → *Album Intro* (key clash), *Hardcore* → *Another* →
  *Mentirosa*, *Politics As Usual* → *Can I Live*.
- *Checks.* `python -m hands.run_mix_plan --plan hiphop-sunday-vol-01 --dry-run`
  passes (497 events). Running time is about 10 hours as built.

**Tests.** `tests.test_mix_stem_layers` 21 (the layer on the simulated decks
of `tests.test_stem_layer`, attachment, runner hook, speed alignment, bunch
ordering); `tests.test_stem_layer` 67. Full suite 961 run; the 3 failures
(`test_audition_starts_only_on_press_and_steps_by_number`,
`test_cli_parser_exposes_every_required_command_family`,
`test_editor_refresh_uses_active_paths_and_persists_selected_port`) fail the
same way on master in this checkout.

**Not done.** No live run, so the in-mix layer's timing against a real Mixxx
is unproven (the fake decks have no 15 Hz position lag in the main tests).
The single-transition audition of a layer seam goes through the same code
but was not exercised. `core-rust`'s `stems pair` was not touched.

## 2026-11-29 — Live JSON auditions using the USB322FD originals

Ernest requires demos as JSON for native Mixxx playback. Demo runners must
never start audio or video capture. The [two audition plans](docs/LIVE_MINI_EXPERIMENTS.md#tiktok-tempo-ramp-and-scratch-out-demos)
are in `Data/Public/Audio/claw-dj-transition-demos/`. They use
Chris Brown → Aaliyah instrumentals for the 88 → 93.02 BPM ramp and
“Unbelievable” → “One More Chance / Stay With Me” instrumentals for the
four-bar blend and scratches. Plan dry runs verify SHA-256 source identity
and show the cues. Both plans completed in the isolated Mixxx instance
with the recorder off and its output directory unchanged. The accepted
launch offsets were −18.2 ms (ramp, after one muted retry) and −25.9 ms
(scratch). The decks were left empty. The playback command now discovers
the active control API and starts the patched Mac app when closed.
The regular app answered at port 9995. 73 focused tests passed.

**Listening results, same day.** Three more demo plans cover the strict 8-bar
recipes. They are two-song `mix_plan.json` files built by the existing strict
planner and played with `hands.audition_transition`, in
`Data/Public/Audio/claw-dj-transition-demos/8bar-*/` (rebuild one with the
`build_recipe_demo.py` beside them). Ernest liked **chorus → intro** (Maxwell
*Sumthin' Sumthin'* 3:06.70 → *Dancewitme* 0:22.13) and the **a cappella hook
swap** (Majid Jordan *Tea & Coffee* 3:17.94 → Donell Jones *This Luv* 0:00),
the second mostly as a move from a soft song into a boom-bap groove. Both are
in the songs' library notes as prose. **Intro loop under entry** (Janet *Go
Deep* → SWV *I'm So Into You*) was off by one count: the two snares sit on
opposite grid parities and the strict path withheld the jump because count 1
was unresolved. It is rebuilt with the incoming `snare_align` ear override. On the re-listen the snare-aligned pass was better ("this transition and back beat
matching is better now"). The tempo-ramp/scratch runner now refuses only a
playing deck and replaces a stopped track left by an earlier audition. Known
gap: the two kinds of demo need two different commands. Ernest also heard and liked the
tempo ramp and the scratch-out (launch offsets +6.1 ms and +20.5 ms), so all
five demos are ear-approved as single seams. None is in the mix builder's
ordinary choices yet.

**Next demos and the builder change.** The same runner gained a third plan
kind, a hook swap (`hook-swap-maxwell.json`, unheard): the incoming song
comes up under the outgoing build and its hook lands where the outgoing hook
would. Ernest approved making these transitions selectable by the model and
by hand, with a Transitions page; the request is recorded as intent
`choose-transitions-by-model-or-by-hand-with-a-tr-a5b9978e`. The first apply
stopped at its model step because the only configured API provider (xAI) was
out of credit; PDD's direct model calls can instead use the existing
`codex login` subscription with `PDD_MODEL_DEFAULT=chatgpt/gpt-5.5` and
`PDD_ALLOW_INTERACTIVE=1`. That route answered (`chatgpt/gpt-5.6-sol`), and the
apply then stopped for review: the older Product Intent entry “Can you make
it so the button Build mix plans allow for more turns?” does not say what
“turns” means. Commit `d0bf1d4` settled it as a one-answer review, but the
entry was never clarified; Ernest has to confirm before the apply can go on.
The hook swap's first live run stopped with “Mixxx clock stalled”: the launch
wait had a fixed 8 s limit and the lead-in was 16 counts (9.8 s). The limit now
covers the lead-in. Ernest then heard and liked the hook swap, mostly for
the backbeat match; that run's launch was retried, so the hook landed one bar
late. A hook-swap retry now enters one bar into the intro and keeps the
planned landing (unheard). A second new plan, `scratch-out-preview-redrop.json`, adds the
preview, spin-back and re-drop before the liked scratch-out; Ernest heard and
liked it. About half of today's launches needed the one-bar retry (offsets
−55 to +20 ms against a 30 ms gate), which is worth a look. A third new plan, `catch-and-drop-this-luv.json` (baby-scratch
tease, silent run-up, drop on the one), was heard and liked. An unheard batch
followed: a faders-only long blend, a gradual bass swap, an 88 → 100 ramp with
rhythmic cuts, and one-beat vocal loop chops, plus first listens of the live
vocal-over-instrumental layer and tone play. `play_demos.sh new` in the demo
folder plays them back to back. The first batch run played two of seven; the
failures and fixes are in the experiment log. The launch now aligns the silent
incoming deck by a brief tempo bend (unproven live). `core-rust/target/release/clawdj`
was rebuilt from this checkout because the September binary lacked `pitch-play`.

**The live vocal-over-instrumental layer was heard for the first time and is
the favourite.** UGK/OutKast's *Int'l Players Anthem* a cappella over Wham!'s
*Careless Whisper* instrumental: liked at the planner's level, then liked more
with the vocal 7 dB under the instrumental, "like a remix of the 2 songs" that
"can stand on its own". He asked for a full-length version, the whole vocal
then the instrumental to its end, as its own mix. That exists as a demo
(`remix-players-anthem-careless-whisper`) built around the unchanged
performer. He played it at −7, −6 ("the last verse is slightly too soft") and
−4, kept −4 as the default ("it's sounding great") and asked for a WAV.
`RECORD=1` in front of the command has Mixxx's own recorder capture the live
performance: `~/Music/Mixxx/Recordings/2026-11-29_09h33m27s.wav` (300 s, peak
−2.2 dBFS; he has not played the file back). The first take
(`2026-11-29_09h25m52s.wav`) exposed a fault he had been hearing without
remarking on it: **when the vocal track reaches its end before the layer
does, `hands/stem_layer.py` keeps steering the instrumental at a stopped
vocal deck and pulls it 3% slow** (77.9 → 74.4 BPM measured in the take; the
performer's "held the snares within 2159 ms" line is the same thing). In a
normal layer that covers the last bar and the whole fade. Not fixed in the
product (prompt-owned). The demo holds the instrumental's tempo from the
vocal's last word at its eight-second average; the second take plays out at
the record's own tempo (deck speed x1.00, measured), which itself eases from
about 78 to 76 BPM over its last 20 seconds.

**Saved remixes, 2026-11-29 (late): a layer he likes can be saved and replayed
exactly.** Ernest: "As a user if I like something I'd like to save it ... just
the .json or whatever needed for mixxx to replay it, with the options i chose."
Uncommitted; the running editor must be restarted to get the routes and the
Save button. Replay has been dry-run from the files and through a second
editor; **no saved remix has been replayed live yet.**

- *Two are saved:* `brain/data/remixes/criminology-over-99-problems.json` and
  `criminology-over-that-s-the-way-love-goes.json` (Raekwon "Criminology"
  a cappella; both at the instrumental's tempo, fade after the vocal, level
  +1.9 dB as calculated). He played both live to the end from the page. I made
  the files from a re-plan with his options, which printed the same lines he
  pasted; the running editor could not save them itself.
- *What a file is.* `brain/stem_remixes.py`: one readable JSON per remix
  (gitignored with the other human decisions): name, both tracks, vocal start,
  bars of instrumental alone, count shift, ending, tempo mode, the vocal level
  as a number (a calculated level is kept as what was heard), and the complete
  layer plan with both beat maps. Never audio. A name in use gets " 2", " 3";
  nothing is overwritten; only Remove deletes a file.
- *Replay.* `hands.stem_layer.run_saved_remix` and
  `python -m hands.stem_layer --saved-remix FILE [--dry-run]` play the stored
  plan unchanged: no planning, no measuring. Before Mixxx is touched it checks
  that each track's file is there and that a separated part's stems still
  match its song. `--saved-remix` cannot be combined with any planning option.
- *What can be saved.* Only the last ordinary layer that was planned (dry run)
  or played to its end without failing. The page's layer session keeps its own
  copy (the child process hands its plan back through `--save-plan` to a
  temporary file); a client can never send a plan. A play stopped early, a
  failed or refused attempt, and a replayed saved remix are not saveable. Every
  new attempt clears the previous copy.
- *Page.* A name field (suggested "<vocal title> over <instrumental title>")
  and one **Save this remix** button under the layer buttons; a **Saved
  remixes** list, newest first, each with Play (needs the same "Play in Mixxx
  now" tick), Plan, Load (puts the pair and choices back in the form) and
  Remove (asks first). Routes: `GET /api/stems/remixes`, and
  `POST /api/stems/remixes` with exactly one of `{action: save, name}`,
  `{load|plan, remix_id}`, `{play, remix_id, play_now: true}`,
  `{remove, remix_id, confirm: true}`; 400, 404, 409 and 422 as the prompt lists.
- *A false "mix running" refusal, fixed.* `running_mix_processes` matched any
  process whose command line contained a runner's name, so my PDD job (its
  `--text` quotes `python -m hands.stem_layer`) blocked his Play. It now looks
  only at the program a process actually runs. Regression test added;
  `AUDITION-PROC-1` in the audition prompt.
- *PDD.* Intent `stems-save-a-remix-and-replay-it-65f1e7ba` planned and
  applied first (about 17 minutes); the code was written afterwards, to the
  prompts. Decisions recorded at the end of `prompts/brain/stem_remixes_Python.prompt`.
- *Tests.* `tests.test_stem_layer` 67, `tests.test_plan_frontend` 13, story
  tests 10, `tests/browser/stems_page.cjs`, `tests.test_audition_transition`
  29. Full suite 882 run, the same 10 unrelated failures.

**Stem separation, 2026-11-29 (evening): any full song can be split into stems
and layered live.** Ernest: "I'd like to be able to do live stem separation, or
at least have a mix plan that can do so. If this is feasible let's do it,
modify the mixxx code if necessary." All uncommitted; unheard in Mixxx. The
running editor must be restarted (`./scripts/start.sh`) to get the new routes.

- *What is and is not possible (measured).* Mixxx has no real-time separation,
  and Demucs cannot run sample by sample, so nothing separates inside the audio
  engine. The installed fork already plays Native Instruments stem files: a deck
  that loads a `.stem.mp4` reports `stem_count` 4 and exposes
  `[ChannelN_Stem1..4]` `volume` and `mute` (drums, bass, other, vocals) through
  the control API. **No Mixxx source change was needed.** Mixxx only treats the
  file as stems when it carries the `moov/udta/stem` manifest atom; five stereo
  streams alone load as an ordinary track.
- *Speed and quality.* Demucs `htdemucs` on the CPU: 60 to 80 seconds for a
  5-minute song; the four parts add back up to the song about 29 dB below it.
  The Apple GPU (PyTorch MPS) is 3 to 4 times faster and returns **wrong audio**
  (parts only 3 dB below the song apart), so the worker is CPU-only and refuses
  to write a file whose parts do not add up. `demucs-mlx` exists on PyPI and is
  untried.
- *Where things live.* `brain/stem_separate_worker.py` is a standalone uv script
  (`uv run --script`, its own environment: PyTorch and Demucs are not in
  `pyproject.toml`; 4 threads, `nice 10`). `brain/stem_separation.py` (the
  name the PDD apply chose) runs it as the one background job (`start`,
  `status`), finds full songs (`list_sources`) and keeps the cache in
  `~/Music/claw-dj/stems` (`CLAWDJ_STEMS_DIR`): one lossless ALAC
  `Artist - Title [key].stem.mp4` (about 140 MB) plus `<key>.json` per song,
  keyed by the source's path, size and modified time. The original is never
  modified. `python -m brain.stem_separation make TRACK_ID | list | id ROLE TRACK_ID`.
- *Two parts, two ids.* A song with current stems adds two read-only rows:
  `separated:vocal:<key>:<song path>` and `separated:instrumental:<key>:<song path>`.
  The layer planner, the performer and the page select a part by that id. A
  full song given by its ordinary path as the instrumental is still the old
  full-mix bed (mids dipped, nothing muted).
- *Timing.* ffmpeg's decode, librosa's decode and the stem file agree to the
  sample (0 samples of lag, measured), so a separated part uses its song's own
  beat map and snare with offset 0. No cross-correlation.
- *Levels.* A separated part is quieter than its song and Mixxx levels the song.
  The stem file gets a ReplayGain tag (-18 LUFS reference, from ffmpeg's
  `ebur128`); Mixxx reads it on first load (checked: the deck's `replaygain`
  control showed the tag's value). `_separated_levels` in the planner works out
  how loud each side really plays. With no level set the vocal sits about 2 dB
  over the instrumental, as a studio acapella would. `load_part_mono` averages
  left and right itself: ffmpeg's own mono downmix reads 3 dB hotter than
  librosa's.
- *Stems page.* "Make stems from a full song": search full songs
  (`GET /api/stems/sources?q=`), choose one, press the single Make stems button
  (`POST /api/stems/separate {track_id}`, `GET` for progress). One job at a
  time; another song meanwhile is 409. A mix or a layer that is playing is
  **not** a reason to refuse (the PDD decision STEMS-SEP-3): the worker runs
  at low priority instead. Whether Mixxx's audio stays clean while a song
  separates is untested. The song's separated vocal and separated
  instrumental then appear in the two lists. Picking the vocal loads the stem
  file on deck 2 with drums, bass and other muted; the instrumental, on deck 1
  with the vocal muted. Each deck's stem mutes and volumes are snapshotted
  before the load and put back afterwards. The performer checks the stem file
  against the song's file before touching Mixxx and again just before the
  first play. A full song picked as the vocal before it has stems fails with a
  plain message naming Make stems, and `needs_stems` / `stems_action`. The page
  dispatches `separationstart`, `separationprogress` and `separationcomplete`
  on `#page-stems`.
- *Compromise tempo.* Now the plain average of the two tempos, as the prompt
  and story always said; the code had used the geometric mean (0.08 BPM apart
  for 100.9 and 93.0).
- *Not built, on purpose.* No saved mix plan and no full-mix planner behaviour
  changed. Using stems inside a set's transitions (dropping the outgoing vocal
  under a blend, an instrumental bridge) waits for his verdict on separated
  layers.
- *Known gaps.* Separation quality is the model's: a sax or a guitar lead can
  leak into the vocal part (Careless Whisper's sax does). An instrumental that
  Mixxx has never analyzed plays without ReplayGain the first time; the plan
  assumes that, and a second play may differ by the gain Mixxx then applies.
  Reading each deck's `replaygain` control just before play would settle it.
  The row hint still says "No BPM yet" for a separated song although planning
  works without it. Librosa's unaided tempo was wrong for "A Milli" (99.8, real
  about 76) and "ATLiens" (97.0, real about 78): analyze such a pair in Mixxx
  before planning.
- *Pairings to hear.* Nine a cappella-over-instrumental pairs are in the demo
  folder's `play_demos.sh` (`pairs`, or one `pair-...` name each; listed in its
  `README.md`). Each was checked with a real dry-run plan. They play through
  `hands.stem_layer` itself at -4 dB, so they are also the first live listen of
  the product's level, ending and hold-tempo code. The last one,
  `pair-players-anthem-separated-careless-whisper`, is the stems test.
- *PDD.* Intent `stems-separate-any-full-song-into-stems-and-laye-13971a6b`
  planned and applied (prompt work only, about 16 minutes). It added
  `prompts/brain/stem_separation_Python.prompt`, a story, a contract and a
  story test, and rewrote the crate, plan, layer, API and page prompts. I had
  written the code while the apply ran, in a different shape, and then
  reshaped it to the prompts: module name and functions, `/api/stems/sources`,
  ids for the parts, plan field names, one Make stems button, no refusal
  during live play. Decisions the prompts could not know are recorded at the
  end of the separation and plan prompts (`STEMS-CACHE-1..8`,
  `STEMS-PLAN-SEP-1..5`); the main one is that count 1 stays "guessed".
- *Tests.* `tests.test_stem_layer` 54, `tests.test_plan_frontend` 11, story
  tests 8, `tests/browser/stems_page.cjs`. Full suite 864 run, the same 10
  unrelated failures. Real checks: the 7'' "Careless Whisper" separated
  through the CLI; the background job run end to end on a 14-second excerpt
  in a scratch folder (real separator, manifest and tag present, source
  untouched); the routes and dry-run plans through a second editor on port
  8799. One silent run in real Mixxx (master gain 0, both decks from the stem
  file, right lanes muted, snares within 10 ms, state restored) was done with
  the code **before** the reshape; a repeat afterwards was not possible
  because a deck was playing.

**Stems page, 2026-11-29 (later the same day): opens from its button, and the
live layer gained four things Ernest asked for.** All uncommitted; the running
editor must be restarted (`./scripts/start.sh`) before the server side works.

- *The button.* `nav-stems` had no click handler since the page shipped
  (efcb7cf); it opened only from a `#stems` link. Fixed in
  `brain/web/playlist.html`.
- *Vocal level.* `plan_layer(vocal_level_db=...)`, `--vocal-level-db`, and a
  dB field on the page. Blank or null leaves the balance to the planner and is
  never read as 0. The louder side is turned down, never boosted. The page
  remembers the last number in the browser. His numbers for UGK over
  *Careless Whisper*: −4 for the whole song, −7 for a short excerpt; they are
  that pair's numbers, not defaults.
- *Ending.* `ending="fade_after_vocal"` (default) or `"play_out"`: the
  instrumental plays to the end of its recording at the same level, no fade.
- *The slowdown.* The performer steered the instrumental at a vocal deck that
  had stopped at the end of its file, dragging it about 3% slow. It now holds
  the instrumental's tempo (its average over the last eight seconds) from the
  last word of a whole vocal track; a chosen section is followed until its
  file runs out. The "held the snares" figure counts only the time the vocal
  was sounding. `StoppingMixxx` in `tests/test_stem_layer.py` is a fake deck
  that stops at its track end; the old performer fails on it (0.993 against
  1.030), the new one holds.
- *Tempo choice.* `tempo_mode="match_vocal"` (default, the voice is not
  stretched), `"match_instrumental"` or `"compromise"`. No tempo difference is
  refused any more: the plan warns in plain words which deck is moved past 8%.
  A deck's `rateRange` is widened only when needed.
  Example he gave: *Back To Life* a cappella at 100.9 over *Outta Control* at
  93.0 plans at 100.9, 93.0 or 96.9 BPM.
- *Analyze this pair.* `POST /api/stems/analyze {vocal_id, bed_id}` analyzes
  the pair plus up to three full mixes of the vocal's song (the layer reads
  the vocal's tempo from a full mix). `brain.enrich_set.run_track_analysis`
  runs the same steps as Curate's job **without** `export_phrases` or
  `rewrite_similarity`: `run_enrich` writes `phrase_analysis.json` and
  `chroma_similarity.json` for whatever tracks it is given, so pointing it at a
  Stems pair would overwrite the active plan's files. A plan or play that
  fails for want of a tempo carries `analyze_action` and plain words, never a
  command-line flag.
- *Scale of the gap.* Only 8 of 489 vocals and 39 of 2,830 instrumentals had a
  BPM, so "Best instrumentals for this vocal" ranks a tiny pool. Analyzing the
  rows shown by a search, or all stems as a long background job, is not built.
- *The tick.* Play without "Play in Mixxx now" ticked sends nothing; the page
  now says "Not started" and outlines the box.

**Not heard yet:** none of the new performer code has played in Mixxx. The
play-out and the held tempo were heard only through the demo wrapper; the
tempo-match modes (a stretched vocal deck, a widened range) have never played.

**PDD:** three `pdd intent apply --no-sync` runs on the Codex subscription
updated the Stems prompts, `architecture.json` and Product Intent, and added
`prompts/brain/web/stems_JavaScript.prompt`, two stories, two contracts and two
story tests (adapted to this repo's pytest-free lane like the existing one).
Each of the three Stems prompts ends with a "Decisions recorded 2026-11-29"
section holding what the code does where the generated wording was vaguer or
wrong (no set-file export, the eight-second held tempo, the follower). The code
was written by hand to those prompts, not regenerated: the layer prompt does
not describe the beat-by-beat follower in enough detail to regenerate
`hands/stem_layer.py` safely. An unrelated rewrite of the pop-up prompt in the
first run was reverted.

**Tests:** `tests.test_stem_layer` 36, `tests.test_plan_frontend` 9, and
`tests/browser/stems_page.cjs` (Playwright, mocked server). Full suite: 842
run; the only failures are `test_obs_control` (real sockets, sandbox) and
`test_plan_integration`'s CLI list (`clip` is missing from its expected set),
neither touched here. Wanted in the product, not built: a vocal level the user sets, and
an ending where the instrumental plays out. The demo folder's `README.md` is
Ernest's cheat sheet of commands. `chatgpt/gpt-5.5` is not served on this ChatGPT plan; use
`PDD_MODEL_DEFAULT=chatgpt/gpt-5.6-sol`.

**The PDD apply finished and was shelved.** Ernest confirmed the October
“more turns” request is settled, and that is recorded in Product Intent. The
transitions apply then ran from his one-line question: it produced a story and
page prompt for the label-only behaviour, rewrote ten existing prompts and
`architecture.json` (about 2,100 lines added), and stopped before a 65-module
global sync on its own budget limit. No code was generated. Everything it wrote
is kept unapplied in [docs/sessions/2026-11-29-transition-demos/](docs/sessions/2026-11-29-transition-demos/README.md)
with the plan Ernest actually approved. How to build that plan is undecided. Remaining research demos, in order: scratch-out
with preview and re-drop, catch-and-drop entry, crossfader rhythm on a
one-beat loop, a larger ramp with cuts, and first listens of the existing
tone play and live vocal-over-instrumental layer.

[Liora's track-digging tutorial](docs/research/tiktok-dj-transitions/itslioramusic-7707375157072973087/README.md) adds a local MP4 source archive,
timestamped ASR, 14 screenshots, and a candidate shortlisting workflow.
Discovery metadata guides selection. The exact local edit, musical cue and
backbeat still need verification.

## 2026-11-28 — BPM ramp and scratch-out TikTok research

The [transition research index](docs/research/tiktok-dj-transitions/README.md) adds Lilian Bilotta's measured
136 → 165 BPM loop ramp and Deejay Pryme's eight-bar intro rewind and
scratch-out. Each ingest includes source hashes, frame evidence, audio and
on-screen timelines, and a hip-hop/R&B audition workflow. Prefer Pryme's
four-bar blend plus four-bar scratch window as the first comparison.
Originals and local ASR are in `Data/Public/tiktoks/`. Research only.
Mixxx and the mix planner have no runtime changes from this batch.

## Latest — incoming lead 10/12 allowed; severe FX stall remains

Ernest requested lead10/12, native and Python preview now permit 0..16 beats;
lead16 starts at outgoing fade start, no negative-time action or cue change.
Completed .75/lead8/fade32 log pasted twice is one apparent attempt, plus
.75/lead8/fade28 completed. A separate .70/lead8/fade36 failed at FX activation:
QuickFilter ACK 890.2ms (RTT882.7ms), so active-playback timing remains
unreliable despite dedicated worker, 50ms unchanged. No listening acceptance
inferred. Saved JSON unchanged, no auto playback. Details
`docs/requirements/requests/2026-11-18-incoming-lead-12.md`.

## Curate scan meter and log (2026-11-27, branch `fix/scan-stops-check-again`)

- Rebased onto master. Backend recovery is master's (`scan_pid`, dead/legacy owner
  recovery, R8–R11 in `prompts/brain/library_index_Python.prompt`); the branch's
  older Oct 15 backend was dropped in favour of it.
- New here: `brain/web/playlist.html` Curate shows a scan meter and a terminal-style
  log under **Check for new music** (Discovering → Reading tags → Finishing → Done /
  Stopped), driven only by existing `/api/ingest` fields.
- Story: `user_stories/story__when_a_scan_stops_i_can_check_for_new_music_again.md`
  (linked from the mount story). Tests: `tests/test_collection_frontend.py`,
  `tests/test_scan_status_lock.py` (dead pid releases, live pid stays).

## 2026-11-18 — Automatic crossfader preview

Ernest wants AI-operated Mixxx, not manual crossfader use. Optional
`--crossfade-start-beats` (relative to outgoing fade, 0..16 here) and
`--crossfade-beats` (full travel 16..64) schedule source-epoch Rust movement.
Python temporarily routes deck1 LEFT/deck2 RIGHT after checking outgoing side,
verifies incoming side before restoring saved orientations. Channel gains still
apply and can combine with the crossfader curve; this is not old forced sync.
No options preserves prior behavior/plan. Strict50ms/cleanup unchanged, extra
writes may still fail under active playback. 55 Python tests, Rust workspace,
clippy/release and offline dry-run passed, no audio played. See
`docs/requirements/requests/2026-11-18-automated-crossfader.md`.

## 2026-11-18 — Timing backend repaired; audio-output/startup still blocked

Mixxx TCP/control work moved off GUI to a dedicated worker; FX writes retain
GUI-owned engine-pipe access via high-priority events and ACK AFTER application
(no early ACK). Loads stay asynchronous on GUI, shutdown joins before managers
are destroyed, same-socket response order retained. Python/native handoff refuse
old runtime API before writes; expected scheduler errors now concise, not false
success. Idle240 GETs improved max73.805ms/median5.016ms ->5.087ms/.335ms;
240 same-value SETs max1.110ms, zero>50ms. This is NOT active-playback proof;
a long GUI FX handler can still exceed the unchanged50ms and must abort.

263 Python tests, Rust workspace/fmt/clippy/release,27 Qt control/server tests
(4 new),4 strict prompt lints and reproduction/full-plan --port1 dry-runs passed.
No assistant playback, source/notes/grid/plan changes, versions/commits/pushes.
Full JSON hash still c277a249dae8fa0e8bc03cfc87df6877f7966cc036b7cf86fc18d8b3f2b295b1.
Built/signed stage/Mixxx.app running; /Applications app untouched/OLD. Startup
shows no outputs: saved AirPlay absent; current devices Mac mini Speakers and
U27P4K/HDMI. ASKED HUMAN which output; don't silently choose or save empty audio
config. Need completed startup, actual Echo identity and deliberate short-run
validation before readiness claim. No long mix or retry-until-pass.
Details: docs/requirements/requests/2026-11-18-combo1-control-worker-timing.md.
PDD repository-id baseline blocker unchanged.

## 2026-11-17 — Combo1 liked; preview-only strength/entry/rise controls
Human likes combo1 after several seam3 auditions including19.445578 entry, but supplies122.7/118.8/85.9ms RTT failures, mixed33+27.1ms filter lag, one sourcegate miss and cleanup value/Unrestored cascade. Timing UNRESOLVED. New CLI --fx-wet .55, --incoming-lead-beats4, --incoming-fade-beats24 (all independent, preview-only; saved full JSON unchanged). Positive lead explicitly permits foreground overlap via both temporary CENTER orientations; default lead0 remains separated. Always16+beat fades and50ms ceiling. Fresh independent FX/deck/full-run stop cleanup avoids stale pre-interrupt ACK stream, with missing-value/poisoned-socket regressions. Negative lead-bars rejected, no -1 clamp. 261 focused Python tests, Rust workspace8handoff+armedCLI integration, fmt/clippy/release,4strictprompt lints,4preview variants/fullplan --port1 disconnected and release compile-only passed. Full JSON hash unchanged c277a249dae8fa0e8bc03cfc87df6877f7966cc036b7cf86fc18d8b3f2b295b1. No assistant playback. Request:2026-11-17-combo1-preview-controls.md; authoring README has command.


## 2026-11-17 — Improved by ear; Say I beat-ready entry refinement
Ernest says repaired transition3 “sounds better”, asks incoming Say I where beat is already playing. ONLY incoming instrumental cue changed0->19.445578s/grid32 in SAME track/preload/transition JSON, strict30ms retained. Game exit/Echo/fader shape/callout/transition4 and all other seams unchanged. Current source windows confirm stronger full-beat energy at19.45s. New cue not yet heard; same short --transition3 command. No playback/source/global-note changes/versions/commit/push. Request2026-11-17-say-i-beat-ready-entry.md.


## 2026-11-17 — Human rejected the old seams; separated-exit repair
The old overlapping “transport passed” recipe BELOW is now explicitly REJECTED by ear. Fixes live in same named JSON: earlier source exits on BOTH3/4,16beat gentle A exit then16beat clean original-intro B entry, only2beat filtered Echo tail overlaps; wet.50 in last8exitbeats. Game old226s was already in natural fade; new182.567s->192.166s. Say I new67.4456s->77.0456s after preserved callout. No key bridge/sync/guessed offset, other seams unchanged.
Native arming/calibrated source epoch now includes dispatch delay in unchanged50ms; removed redundant crossfader sweep, added actual FX ACTIVE markers, TCP_NODELAY hygiene. Intermittent109.9/148.4ms API stalls remain unproven fixed. No new music playback; source analysis/dry-runs + fake/API-mock tests/release build only. Use SHORT transition3 preview then4, not long --start-at3, until heard. Details in request2026-11-17-rejected-say-i-handoffs.md and plan authoring/README.md.


## 2026-11-17 — Combo1 applied to the full-plan Say I handoff
- Real supported transition.fx_combo path + Rust fx-handoff; wet.50, outgoing-only Echo/HPF,32beat gentle A/B transfer +2beat tail, incoming remains live. Call-out/other transition recipes unchanged. Keep next vocal exit on original source anchor.
- Shared full-run / exact-event short preview; one live preview completed after fixing preparation headroom (first attempt safely refused before B start). Both decks stopped/FX2 restored afterward. No full-run musical approval;50ms late-ACK issue unresolved. No recording/versions/commits/pushes.
- Latest preferences: .50 best on standalone excerpt; .55 useful option; .60 too much; .35/.40 liked; .20 disfavored. See scoped request and plan-local authoring guide.


## 2026-11-17 — Stronger combo1 wet allowed; intermittent timing NOT resolved

User's listening verdict: wet.20 disliked/too subtle, wet.35 and.40 liked on THIS
Say I instrumental excerpt. .45/.70 attempts previously failed the arbitrary.40
software cap. Explicit wet bound now0..0.70 in Rust, prompt and local run_combo1
wrapper; default.20 unchanged. Recommend .50 next then .60, ONE parameter change;
feedback.35/filterpeak.65/volume.3/50ms deadline/source rules unchanged. No new live
playback in this pass. Stronger settings .45/.50/.60/.70 disconnected dry-runs pass;
>.70,40,nonfinite/negative fail before setup. Invalid wrapper input now argparse2,
not a traceback. Rust regression proves only mix events change with stronger wet.

Logs show intermittent109.5ms/filter9.950s,58.7ms/volume20.150s,85.1ms/volume20.000s
late-ACK failures mixed with successes. Duplicate pasted logs not additional trials.
Restart did NOT fix reliability. All reported cleanup stopped/ejected/restored;
root cause unproven, no timing tolerance relaxed, no claim transport timing fixed.
Keep separate from the musical preference; do not promote to full mix yet.

Source rechecked: first video says use echo+HPF towards phrase end; it is an FX
combo demonstration, NOT an explicit complete two-song transition lesson. Current
single-track accent resets filter/Echo before its later fade, not an echo-tail
handoff. Proposed two-track adaptation: A-only FX, phrase/backbeat-matched clean B,
16+beat transfer, A held filtered while exiting, tail then reset. No autoapply.
Full mix/callout plan unchanged, combos2/3 off, no recording/version/commit/push.
122 focused Python tests,14FX Rust tests+workspace suite,clippy/fmt,2strictpromptlints
pass; release rebuilt. Request2026-11-17-combo1-stronger-wet-and-transition-context.md.
PDD read-only plan routed irrelevant lexical candidates; known repository-id baseline
blocker remains, scoped manual prompt/code/test update, no semantic-sync claim.


## 2026-11-17 — ACTUAL combo1 separate-runner audition completed; verdict pending

Supersedes failed-only live status below. Ernest authorized the separate runner.
Gracefully restarted idle/empty Mixxx with API9995; matched baseline and actual
`echo_high_pass` both completed24s without timing errors, threshold unchanged50ms.
Source THIS plan's Say I instrumental, cue20.045600907s/100BPM; effect at9.6..14.4s,
volume.3/wet.2/feedback.35/echo.75beats/HPFpeak.65. Current manifest-derived Echo
selector was verified against runtime UI Echo label; QuickFilter preset/identity
and main-output post-fader source topology verified. Unit2 isolated for this run.
No human audible-tail or musical verdict yet. NOT added to full plan; run_mix
--start-at3 STILL has no combo1. User's callout/overlay run is separate evidence.

Cleanup recovered after discovering loaded_effect0 does not unload: use native
slot clear1/0. Verified slot2/3 empty/disabled, original unit2 mix/mode/routing,
all4 decks stopped and deck3 ejected. No source/global-note/fullplan changes,
recording/rendering/versions/commit/push. No combos2/3. Current local guide:
plan authoring/README.md; temporary verified operator-session script
`/tmp/clawdj_combo1_session.py` (clear cleanup corrected). Await Ernest feedback.


## 2026-11-17 — Say I call-out repaired in place; live baseline still blocked

User: try three combos one at a time on `experiment-christina-milian-cool-dre-say-i-etc`;
call-out must overlay another track, never solo; direct plan edits/no saved versions.
Plan now has6 foreground songs+one full11.76s callout over Say I instrumental,
explicit `callout_overlay` event, no standalone callout body/transition. Bed continues
at unchanged source exit190.445578s; vocal album loads on deck1 afterward, Jackie
lands on deck2. Other handoffs preserved. New `hands/callout_overlay.py`, prompt,
16 fake tests and dispatcher/preflight; runtime errors stop both legacy decks.
Role is plan-local, global notes unchanged. Generic regeneration is NOT callout-aware:
do not rebuild this hand-authored WIP. Current guide and round1 commands:
`brain/data/plans/experiment-christina-milian-cool-dre-say-i-etc/authoring/README.md`.

Round1 helper auditions only the plan's Say I instrumental: baseline / echo_high_pass,
not call-out or full mix. Two disconnected dry-runs passed. TWO actual baseline
attempts failed: first BEFORE Play, loop1768022vs1768024 from1-ULP serde_json drift
(reproduced, fixed float_roundtrip, exact guard unchanged); retry late ACK, unresolved.
Do not report successful playback or listening approval. Diagnostics now name key,
scheduled time and lateness; no third live attempt. Default Echo2/3 still empty;
manual Echo/filter/post-fader identity setup still required. All4 decks stopped,
deck3 ejected after attempts. No rendering/recording, source/global notes edits,
saved plan versions, commit or push. Combo1 not installed in full plan;2/3 untouched.

Validation:121 focused Python tests; Rust workspace incl2 new numerical regression
tests, clippy-Dwarnings/fmt,3 strict prompt lints,22event full-plan dry-run. PDD baseline
still blocked by missing repository-id; no semantic sync claim/implicit migration.


## 2026-11-17 — Three experimental combos implemented; second EQ reference parsed

User follow-up authorized implementing the previous three combos for empirical
hip-hop/R&B iteration. `hands/fx_combos.py` + Rust `fx_combos.rs`/`clawdj fx-combo`
provide original-source standalone auditions, matched baseline, 16-beat entry/exit,
parameterized echo/filter/roll/gating, explicit cut permission, prepared-deck
checks and cleanup. Guide: `docs/EXPERIMENTAL_FX_COMBOS.md`. Portable example:
`docs/live_experiments/phil_harris_combos.py --song hiphop|rnb --combo ...`.
Eight real-source connection-free dry runs passed for 50 Cent In Da Club (studio
album) and Joe All That I Am (1997 album). No live listening result: status
**implemented/unheard**. Slip mode is an explicit loop-roll adaptation, live
refused for any source with a hard restriction anywhere in the recording.

New supplied TikTok7683561103367867670 renamed to
`djphilharris_7683561103367867670_eq-blending_16-bar-bass-swap.mp4`. Transcript,
word times,106 clustered stills/five sheets and viewer are in its sibling
`_analysis/` outside Git. Research/transcript in
`docs/research/PHIL_HARRIS_EQ_BLENDING.md`; no new EQ-policy implementation.
User-supplied genre comment is a hypothesis, not verified evidence.

Fresh checks:65 focused Python tests,13 new Rust tests + workspace tests,
clippy `-D warnings`, fmt, three strict prompt lints and diff whitespace pass.
Read-only Mixxx check: all4 decks stopped, AutoDJ off, deck3 empty, but reserved
unit2/slot3 has no effect loaded. No live mutations, playback, recording, source
or plan edits, commit/push. Echo/filter identity and audible tail/phase need
operator calibration and human listening. PDD apply preserved intent then timed
out; scoped sync discovered0 units; baseline blocked by missing base/head
`.pdd/repository-id`. New specs/mappings/code/tests exist, no full PDD semantic
sync/certificate claimed. Logs and exact dry-run scores are in local archives.

### Earlier intake snapshot (superseded by implementation above)

Renamed the supplied TikTok 7697287199431216406 outside Git; extracted local
Whisper transcript/word timestamps and 37 full-resolution clustered stills with
three labeled contact sheets. See `docs/research/PHIL_HARRIS_THREE_COMBOS.md` and
`docs/requirements/requests/2026-11-17-phil-harris-three-combos.md`. Candidates:
echo+HPF, slip/beat-pad+filter, echo+rhythmic channel-fader gates. User explicitly
wants iterative hip-hop/R&B trials. Beat-jump vs slip-roll semantics, effect
identity/control scaling and deliberate-cut scope need careful calibration.
Read-only PDD intent plan complete; interpretation awaits meaning approval before
runtime changes. Branch `feat/phil-harris-fx-combos`; no code implementation,
software-test claim, live connection, playback, plan/library edit, commit or push.
Media decoded cleanly; three contact sheets visually inspected. Local viewer:
`Data/Public/Videos/TikTok/djphilharris_7697287199431216406_analysis/index.html`
relative to the workspace root.

## 2026-11-06 — Phil Harris reference screenshots moved here

The four public research stills now live in
`docs/research/screenshots/djphilharris/`, linked from the Phil Harris note.
The archive README records source/timecodes and the unchanged SHA-256 hashes.
Companion claw-work cleanup removes its current-tree copies and stale binary
manifest entries; original notes/auto-captions stay there. Documentation/assets
only: no runtime, plan, music-library or playback changes.

## 2026-11-05 — Tone-play cross-machine handoff (documentation only)

Added `docs/TONE_PLAY_AGENT_HANDOFF.md`, a portable Phil Harris research note
and `agent/tone-play-skill/SKILL.md`. Inspection at base118c218 found the existing
Python wrapper / Rust pitch-play scheduler; the handoff starts with reuse and
synthetic reproduction, then an explicitly authorized audition/measurement.
It preserves original-source live performance and PDD ownership. No runtime,
saved mix, source/library, live playback or capture changes; no fresh pitch-play
test/audio/listening result claimed. Committed as `855954f` on
`bots/tone-play-handoff`; no push. The companion video-production skills/tooling
belong in claw-work.

## 2026-11-05 — Stems and optional GUI theme merged

Ernest merged `feat/vocal-instrumental-crate` first (`5e1cbd0`), then
`feat/retro-ux-theme` (`1589f70`) into local `master`. Both features are
included; their merge order requires no feature rollback. Removed conflict
markers accidentally committed in these two documentation files and retained
both feature sections below.

Before merging, the rebased theme passed 10 tests; the stems branch passed
151 focused Python tests and the Rust workspace tests. These were separate
branch checks, not a combined post-merge test run. The theme still needs a
live-GUI check, and live vocal/instrumental layering still needs listening
validation. The measured-start retry is also merged (`e984a5d`); its live
confirmation remains pending. Older dated implementation/test notes below
are historical and do not establish new listening approval.

## 2026-11-05 — Silent measured-start retry reviewed for requested commit

The November 1–2 runtime, tests, requirements and prompt changes form one
fix on `fix/measured-backbeat-silent-relaunch`. Fresh validation: all 40
measured-start tests pass; the runner/audition/alignment/source-cutoff suite
ran 123 tests with one skip and three editor database errors. Those three
pass with a temporary collection registry, SQLite index and crate export.
Both changed prompts pass strict deterministic lint. No live playback or new
listening approval. Local `.claude/worktrees/` is excluded from the commit.
See `docs/HANDOFF.md`; the earlier “Not committed” notes describe those dates.

## 2026-11-02 — Silent relaunch may cross a tight measured window by one snare

Joe — And Then... → Joe — Sweeter Than Sugar (transition 159) printed the
relaunch line, then stopped: the next snare put the 32-beat fade about 0.9s
past a 30s measured window. The first start still refuses a blend outside
that window. The one silent retry may extend the fade by at most one real
backbeat cycle. 40 measured-backbeat tests pass. No live playback. Resume
with `./scripts/run_mix.sh --start-at 159`. Not committed.

## 2026-11-01 — One silent relaunch when Play is slower than the quantize write

Ernest's live mix stopped at event 331/812, transition 109: Maxwell —
Sumthin' Sumthin' → Maxwell — The Urban Theme. Play was sent 1.3 ms before
the deadline, the Play request took 25.1 ms, and the snare was +37.2 ms.
The incoming deck was still silent. The runner now stops that deck, restores
the original cue, and sends Play once more on the next legal snare, using
the measured lateness as extra lead (clamped to -20..+80 ms). That lead is
kept for later measured starts in the same run. A second miss, a miss over
80 ms, or a jump after quantize returns still stops the mix. The 30 ms
guard, cues, and plan bytes are unchanged. `tests.test_measured_backbeat_start`
39 tests pass. No live playback was started. Resume with
`./scripts/run_mix.sh --start-at 109` (replays Sumthin' Sumthin' from its
cue, then continues). Not committed.

## 2026-10-31 — Vocals-only and instrumental tracks: Stems page and live layers (unheard)

Merged into local `master` via `feat/vocal-instrumental-crate` (`5e1cbd0`). Story:
`user_stories/story__when_i_pick_a_vocal_and_an_instrumental_mixxx_plays_them_together_live.md`.

- **Track type:** `brain/stems.py` and Rust `stems.rs` share one classifier, checked against
  the same cases in `tests/fixtures/stem_kinds.json`. It catches Accapella/A Capella/Acappela
  and "Remix Instrumental"/"(Inst)"/Karaoke. It keeps Kelis "Accapella", "L.A. Cappella",
  12-inch "(Vocal)", TV Track and Dub as full mixes. On the Elements library that is 467 vocals
  and 2,326 instrumentals (was 412 and 1,766), and no old stem became a full mix.
  - 2026-11-01 (Ernest): every song on an instrumentals album counts as an instrumental, even with
    vocal chops; a titled acapella stays vocal. The album tag or the file's own folder decides,
    never a parent folder like "Compilations & Instrumentals". On the USB322FD library this adds
    236 instrumentals (Dre *2001 (Instrumentals Only)*, *Only Built 4 Cuban Linx (Instrumentals)*,
    *Soul Pride: The Instrumentals*, …); vocals are unchanged.
- **Hand override:** `track_kind=<kind>` in the global DJ note (`plan_notes` carries it).
  Set it with `python -m brain.stem_crate set-kind TRACK auto|vocals_only|instrumental_only|full_mix`
  or the type menu on each Stems row.
- **Lists:** `python -m brain.stem_crate list [--kind vocals|instrumentals] [--search Q] [--json]`;
  `... beds VOCAL_TRACK` ranks instrumentals. GUI: the new **Stems** page has two scrolling
  lists with ▶ preview, a type menu, "Best instrumentals for this vocal", "Use preview
  position", "Plan (dry run)" and "Play together in Mixxx" (needs a tick first).
- **Live layer:** `python -m hands.stem_layer --vocal V --bed B [--vocal-from S] [--count-shift ±2] [--dry-run]`.
  - Beat maps are made per record; a drifting live/tape bed is fine.
  - The acapella borrows its full mix's beats by cross-correlation, and both halves must agree
    within 20 ms. Snares on 2/4 are exact; count 1 is labeled guessed, with an A/B of ±2 beats
    and never ±1.
  - The vocal plays at its own speed and the instrumental deck rides its tempo at 20 Hz.
    Crossfader center, ReplayGain or measured loudness; a full-mix bed dips mids 0.35 / highs 0.7.
  - A 16-beat fade, never a cut. Nothing is rendered.
- **Real dry run** (UGK "Int'l Players Anthem (Explicit Acappella)" over Wham! "Careless
  Whisper (Instrumental)", 12-inch):
  - the acapella aligns to the explicit full mix within 4 ms;
  - the instrumental drifts about 600 ms over the song, and its beat map puts 82% of beats
    within 20 ms of a drum hit.
- **Not heard yet.** First listen: Stems page → pick both → set the start of André's verse with
  "Use preview position" → Plan → Play. If count 1 is off, try Count 1 "2 beats later/earlier".
- **LLM and runner:** the order-review sheet tags `type` and lists `layer_beds`. New
  `vocal_over_bed` layers last the whole vocal. A full-mix bed (`bed_loop`) in the runner now
  dips its mids/highs; instrumental beds such as the approved Get Up layer are unchanged.
- **Proposal only:** `docs/proposals/STEM_SEPARATION_DEMUCS.md`.
- **Tests:** 764 Python tests OK (1 skipped). Rust: `cargo test --workspace`, clippy
  `-D warnings` and fmt are all clean.

## 2026-10-31 — GUI: Classic stays default; optional 16-bit adventure style

Merged into local `master` via `feat/retro-ux-theme` (`1589f70`). Story:
`user_stories/story__when_i_open_the_gui_i_can_pick_classic_or_a_16_bit_adventure_style.md`.

- The header has a **Classic | 16-bit** switch. Classic is the default and is
  unchanged apart from the switch.
- The 16-bit style lives in `brain/web/theme_adventure.css`, served by the
  existing `/web/<file>` route as `text/css`. Every rule is scoped under
  `html[data-ui-theme="adventure"]`, so nothing can reach Classic.
- The look: wooden header, parchment panels, pixel borders and a dark-blue
  text box for the green enrich log. Body text is about 1px bigger, and track
  rows keep their density.
- It uses no images, network fonts, game assets or names.
- The choice is saved in `localStorage` key `clawdj.uiTheme`, wrapped in
  try/catch, and applied before first paint. Blocked storage stays Classic.
  No page logic changed.
- Tests: `tests/test_ui_theme.py` has 10 tests, including Node runs of the
  switch script. The full unittest suite ran 748 tests, all OK (1 skipped).
- Headless-Chrome screenshots of static copies matched Classic's row density.
- Not yet checked against the running GUI with live data.
- At 420px both styles share the same existing horizontal overflow in the
  New music and toolbar rows; this change didn't cause it.

## 2026-10-31 — Interrupted scan recovery implemented and activated

Branch `fix/interrupted-scan-recovery` extends the committed R&B fixes. Curate
was displaying stale 0/4000 discovery progress from 01:36:18 after an editor
restart at 01:36:57. The legacy row had no PID. No scan worker was active.

New scans record their PID and clear it on success or handled failure. Status
recovers dead owners and ended local workers. A legacy no-PID row requires
an older start than this editor, no local scan worker, and lsof proof that
only this editor holds the database; unknown ownership and other holders
remain protected. Atomic comparison prevents clearing a competing new scan;
a bounded write timeout preserves active writers. A status-only schema read
no longer suppresses the next required additive migration. Curate resumes
progress polling when reloaded during a genuinely active scan.

521 isolated DJ/collection/scan regressions pass, including a real second
process holding a temporary database and behavioral Node initialization
checks. Three strict prompt checks pass. The isolated runner now preserves
real collection-path resolution instead of overriding away collection-switch
behavior. No bulk metadata scan, model call or actual playback was run.

After confirming the GUI and Mixxx idle, restarted only the GUI on localhost
8787/control9995. PID37644 now returns running=0 and an honest interrupted
message. All113207 available tracks (113469 total), roots and indexed size
totals match; current plan/notes/transition hashes unchanged, mix ready/not
stale. Refresh Curate and Check for new music is enabled. No automatic scan.
Recovery backup/evidence: `Data/claw-dj-backups/interrupted-scan-recovery-20261031-022350`.

The old unmerged scan branch's PID recovery alone would not clear this exact
legacy record. Its separate progress-meter/log redesign was not pulled in.
The updated workflow contract, intent and independent story accompany code.


## 2026-10-30: TikTok DJ-transition research ingested (docs only)

Ernest asked for three TikTok DJ-transition videos to be ingested as notes. Added
`docs/research/tiktok-dj-transitions/` (per-video notes, timestamped
transcripts, 720px screenshots, and an index mapping each technique to claw-dj),
plus a short "Outside references" section in `docs/DJ_TRANSITIONS_PLAYBOOK.md`.
Proposals only: a `drop_swap` technique (drop-to-drop with MID and LOW EQ
trades), a `loop_chop_rhythm` flourish, and beat-quantized scratch releases.
No code or behavior changed. Branch `bots/tiktok-dj-transitions` (bot account
yeung-assistant). Originally recorded as PR opened at Ernest's request; now included in master via PR #1 (`c1931c3`).
## 2026-10-30 — Three TikTok DJ references archived (research only)

See `docs/research/tiktok/README.md`: @lilianbilottaa (one-beat acapella loop/reverb/rhythmic crossfader), @djaystayhigh (scratch practice progression), @tayxsounds (drop swap/drop alignment/low-EQ handoff). Downloaded public media outside Git, inspected semantic keyframes, recorded URLs/hashes/timestamps and caption availability. Only tayxsounds supplied captions; no independent audio transcription or listening verdict. No product code, saved mix, library note, playback or Mixxx-control changes. References do not override gentle faders, no-abrupt-exit rules, source boundaries or human-approved mixes. Next is audio verification and selection of one opt-in experiment, not automatic adoption. Branch `docs/tiktok-learning-intake`; committed locally to preserve this pass during integration with the latest master. No push.

Both research passes cover the same three videos. Preserve their separate evidence trails: `tiktok-dj-transitions/` contains the folder-based ingest and screenshots; `tiktok/` contains the complementary caption-backed notes and media hashes. Audio/transcription limits are pass-specific, not a claim that the other pass lacks transcript artifacts. Rebased `docs/tiktok-learning-intake` onto `origin/master` with both progress entries retained.

2026-10-30 — Requested commit and local branch audit: runtime/intent/tests committed as5b19d79 (13 relevant files). Current deadline fix still needs live confirmation;456 regressions and resume109 dry-run pass. Saved plan SHA80855a878b2e30419c68108db9920dfefde12427f6d89813e13aa46dca1c224d remains unchanged. Fresh origin/master and local master are2cbbe7c. Reviewed all21 local branches:12 merged pointers and5 patch-equivalent/superseded pointers recommended for deletion after review. Keep current fix/master, scan recovery and the substantial unmerged rhythm/Arrange-note branch. Scan recovery:7 targeted tests pass, only2 documentation conflicts in simulated merge. Rhythm branch:39 Rust+50 Python tests and Node UI checks pass, but15 merge conflicts and old15Hz/60ms/permissive runtime policy require staged integration with current safeguards. Full list and evidence: docs/LOCAL_BRANCH_AUDIT_2026-10-30.md. No rebase, merge, branch deletion or push performed. No agent playback or OBS changes.


2026-10-30 — Full-run109 intermittent launch deadline fixed (live retest pending). Ernest reported event331/812 stopping at+38.8ms. The previous fix still polled until the target was already passed, adding read/write/engine delays before Play. A new transport/engine-queue/callback simulation reproduced failures (including true phase>30ms despite an approximate clock check). Timestamped source samples now define a host launch deadline; project sample receive time, compensate half a bounded preflight write RTT, refresh ahead of time, and avoid TCP reads in the final interval. Stalls/slow control writes refuse before Play; post-start30ms checks/cleanup remain. Further failures include Play RTT and send-offset diagnostics; full CLI errors are concise. No cue/model/approval/artifact changes: SHA80855a878b2e30419c68108db9920dfefde12427f6d89813e13aa46dca1c224d remains current.109/159/235 approvals retained.

456 isolated regressions pass;36 measured-start tests include transport delay sweeps, scheduler stalls, excess-write latency, extra-count engine faults and CLI safe-stop handling. Real-model/fake full812-event checks pass. Actual ./scripts/run_mix.sh --dry-run --start-at109 passes with488 remaining events: reloads Sumthin' Sumthin' on deck2 and Urban Theme on deck1, starts Sumthin from its original cue, preserves absolute fade anchor and all later events. User may resume using ./scripts/run_mix.sh --start-at109. No actual playback/OBS control or claims of new human verification. Backup Data/claw-dj-backups/rnb-cooldown-mix-vol-02/launch-deadline-20261030-211824. User subsequently explicitly requested relevant commits and a local-branch merge/deletion audit; no rebase/merge/delete/push performed as part of that audit.


2026-10-29 — ALL THREE REQUESTED REPAIRS APPROVED AND INSTALLED. Ernest kept the235 one-count-later comparison and requested the full current mix ready immediately for ./scripts/run_mix.sh.109 and159 remain exact;235 now carries explicit approved_launch_delay={beats:1,author:human,approved:true,quote:...}. Detector measurements and cue19.6337s unchanged; next launch equals the heard probe's original next-start result plus exactly1 real beat. Phase verification uses that human-approved target with30ms guard, with truthful log wording. All268 other audition setups/events identical; all270 tracks/order and gentle fades preserved. No generic Build/reorder; full existing authored artifact updated in place.

Active R&B installed SHA80855a878b2e30419c68108db9920dfefde12427f6d89813e13aa46dca1c224d. Backup Data/claw-dj-backups/rnb-cooldown-mix-vol-02/install-three-approved-20261029-091659. Human235 verdict and exact approved artifact saved privately.452 isolated regressions pass; numerical equivalence to the heard comparison, negative approval/extra-jump guards, fake real-model starts/full812-event execution pass. Both prompt checks0 errors/warnings. The actual ./scripts/run_mix.sh --dry-run succeeds through all812 events, active correct270-track/269-transition plan, no missing paths. Estimated21hr18min printed by runner. GUI refreshed PID68589 ready/not-stale; source revisions current. No agent live playback, OBS changes, recording, commit/push. User can now run ./scripts/run_mix.sh. Earlier235 pending/rejection statuses and SHA14b67bf are historical/superseded; private comparison script intentionally refuses the newly installed plan to prevent applying the offset twice.


2026-10-29 listening update (supersedes prior pending statuses): Ernest approved159: "a159 is good keep it";109 remains approved. He rejected235: "still off, i think by1 count." Saved exact human verdicts/private recipe records and journal entries; installed plan SHA14b67bf975c7e5296cc8c1edcbfab98fb52c67ed760142f753241b2d8fbf9fcc remains byte-identical. All other seams frozen.

For235, a bounded multiband/HPSS recheck supports strong periodic transients but does not establish snare identity; do not report a verified1-count correction. Private audition_235_one_count_comparison.py delays only235's launch one beat (~612ms at98BPM), retaining cue19.6337s and32-beat gentle fade. Process-local explicit hypothesis; no production code/model/artifact changes, no after-start seek or installation. Its30ms residual is against the TEST TARGET, not proof of matching snares. CLI dry-run/fake helper/full-transition checks pass; normal audition preflight/cleanup retained. At8ms simulated TCP latency a full trial could safely refuse36.2ms; guard retained. Await human verdict before any promotion. No playback/recording, rebuild, commit or push. Private snapshot mix_plan.10-29-approved-109-and-159-235-rejected.json preserves exact current artifact.


2026-10-29 listening update: Ernest approved a109 (Maxwell Sumthin' Sumthin' → The Urban Theme): "a 109 sounds better, let's keep it." Exact installed plan SHA14b67bf975c7e5296cc8c1edcbfab98fb52c67ed760142f753241b2d8fbf9fcc retained byte-for-byte. Human verdict and heard recipe saved privately in audition.10-29-maxwell-109.verdict.json and plan journal. 159 (Joe And Then… → Sweeter Than Sugar) and235 (New Edition If It Isn't Love → Lloyd I Want You Remix) remain pending; audition159 next. Do not rebuild or retune109.


## 2026-10-29 — Follow-up: Mixxx clock sampling corrected

Ernest's live audition109 stopped at +32.3 ms (30 ms limit). Earlier fake
controls did not model Mixxx's 15 Hz playposition updates. Launch/verification
now unwrap audio-callback beat_distance with exact grid origins and compare
timestamped deck samples at a shared instant. Do not relax the guard or seek
after play. Only origin metadata added to the three existing repaired events;
all266 other audition recipes, all cues/notes/locks and gentle blends preserved.
Current installed SHA `14b67bf975c7e5296cc8c1edcbfab98fb52c67ed760142f753241b2d8fbf9fcc`; former54c4891 is backed up
as before-live-clock-followup.json in the original repair backup directory.
448 isolated regressions pass, including15 Hz sampling/TCP delay and true
engine-phase checks; real-model fake runs pass. CLI reports safe phase errors
without a traceback. Human listening is still pending: retry a109 first;
no generic Build. No agent playback/recording or commit/push.


## 2026-10-29 — Three R&B backbeat repairs installed; live listening pending

Ernest requested exact diagnosis before edits, repair only109/159/235, no
other approved seam changes. Read Desktop logs October22/28; active R&B has
270 tracks/269 transitions/812 events. Maxwell October23 candidate was never
installed: active Urban Theme still cued9.7274s. OBS and all Mixxx decks/recorder
idle; no playback/recording during this repair. New branch
`fix/three-rnb-backbeats-2026-10-29`; no commit/push. Prior dirty hip-hop
progress/handoff additions preserved.

Initial installed SHA (superseded by the clock follow-up above) `54c4891a666040572c2c1ad5d0f4ff98d26dd48a9f6fd3c41a66ca21a21d2b2b`:
-109 Maxwell Sumthin' Sumthin'→The Urban Theme: requested0:00, strict20ms.
-159 Joe And Then…→Sweeter Than Sugar: requested0:00;154-grid=77 musical BPM,
 tempo-only target150-grid=75 musical BPM during overlap.
-235 New Edition If It Isn't Love→Lloyd I Want You Remix(feat.André3000&Nas),
 Street Love track15: keep recording/cue19.6337s; both grids98, no re-grid/swap.

Shared source-time snare fits and opt-in start replace unchecked grid seeks:
source-clock body anchors avoid extra ride time from preload/settle delays;
stopped-deck tempo-only sync preserves cue; actual tempo and snare phase must
verify within30ms before fade. No after-start beatsync/jump/nudge. Models do
not certify musical count1. Ear-approved legacy recipes remain unchanged.
Only the three transition events change; accompanying targeted load metadata,
three outgoing body flags and two entry-compensation counts preserve later
recipes. All266 other audition setups/events identical; all31 prior note
records/pair overrides/order preserved; three agent repair notes added.
Inputs current, GUI ready/not-stale. Refreshed idle GUI with same8787/9995
settings so it loads current runner; no browser opened, plan unchanged by refresh.

Tests:419 baseline;443 expanded isolated regressions including24 new tests;
full812-event fake runner, actual model/helper checks on advancing fake source
clocks, all3 supported CLI dry-runs; two strict prompt checks0 errors/warnings.
Whole-plan load/wait I/O mocked; no new human listening verdict. Exact PDD
intake recorded; no broad apply/sync or model semantic certification claimed.
Standing no-groove→ballad, iconic-intro0, noSWV/Sorry rules recorded; new source
path supersedes blanket “off-one means add snare_align” advice for new repairs.

Private report `Data/claw-dj-candidates/rnb-cooldown-mix-vol-02/BACKBEAT_REPAIR_2026-10-29.txt`,
models/manifest/checks and reconstruction scripts beside it. Backup:
`Data/claw-dj-backups/rnb-cooldown-mix-vol-02/repair-three-backbeats-20261029-071008`.
User tests, separately: `.venv/bin/python -m hands.audition_transition --plan
rnb-cooldown-mix-vol-02 --transition N --lead-bars 4 --tail-bars 4`,
N109/159/235. Expect “measured backbeat
start” and phase-check logs. Arrange→Refresh; do not generic Build. All repairs
are installed predictions pending Ernest's ear. Propose any Lloyd re-pair or
alternate recording before changing it.

## 2026-10-27 — Expanded hip-hop anthology reviewed in place (WIP, unheard)

Ernest requested review/refinement after a new Build. Rechecked actual state:
121 recordings, not yesterday's98; active pointer is now hip-hop-anthology-vol-01.
Started on clean master (human branch switch/merge), created
`feat/hip-hop-anthology-review-2026-10-27` before edits. No commits/pushes.

Installed revision-checked editorial artifact in the same named plan:
SHA `a2724159684987832f42f8284e856f17f5109cc2cfb66840b639bdc9160a9d7c`.
121 exact original recordings /120 transitions /365 events; all121 effective
notes available and empty, no saved transition approvals or active bunches.
Only11 new adjacencies: move fast island plus Around The Way Girl LP into
closing LL/Firm/Public Enemy/Rakim run ending Juice; Make It Hot joins the
~87BPM Junior MAFIA/Case pocket. All recordings/remixes retained once.
Nas requested0:00 uses recognized strict `cue_tolerance_ms=20` (yesterday's
artifact used unrecognized `cue_tolerance_seconds`). Opening two selected
spoken scenes retain native tempos without forced sync/pitch bridge.
Withheld53 inherited pair-specific/uncertain automatic timing corrections;
no guessed snare jump/nudge added. Retained8 cached-LRC exit proposals and
added5 provisional late-verse/hook/outro choices plus Get Me Home's new exit.
None are listening-approved; source-zero verification is not musical count1.

**Unresolved priority seams:** #8 edited Affirmative Action has a mismatched
LRC exceeding source duration; #66 Give Up The Goods still fades during the
last verse with insufficient natural outro room. Do not certify these as
verse-safe or repair by hard cut. Hear exact sources to choose real exits.
Also hear #1/2 dual spoken opener, #74 Guillitine→Luv U Better, #93/94/102
late exits, #112 Get Me Home→Mama Said, and #119/120 closing joins.

Evidence/report/reconstruction and verified pre-edit plan/input/runtime/journal
backup: `Data/claw-dj-candidates/hip-hop-anthology-vol-01/`, specifically
`REVIEW_2026-10-27.md`, `review-manifest.2026-10-27.json`,
`installed.2026-10-27.json`, `tools-2026-10-27/`,
`backup-before-review-2026-10-27/`. All365-event dry-run/fake-control execution
(sockets forbidden, load/clock mocked), all120 audition specifications and125
runner/alignment/double-time/audition regressions pass. Source fade budgets
retain >=1s indexed file-end room; some margins are small and need listening.
Active pointer and R&B artifact unchanged; no playback/recording/rendering,
model calls, library edits, product/runtime/prompt changes. Plan stays WIP.
Arrange→Refresh, not generic Build, to preserve this authored artifact.

## 2026-10-26 — Worktree audited and committed; artist-footage R&B videos ready

Ernest explicitly requested review/commits of every accumulated modified and
untracked source file, especially the no-abrupt-cutoff and original-source
pitch-play stories, plus finished promotional MP4s using related artist footage.

Reviewed all54 original dirty/untracked files; kept the relevant implementations,
tests, prompts, accepted intents, dated listening records and reusable demo kit.
No new ignore rule, discarded user work, generated media or secret was staged.
Three existing test files were updated for broader isolated coverage and stale
fixtures. File-by-file disposition and limitations:
`docs/reviews/WORKTREE_AUDIT_2026-10-26.md`.
Source commits on `feat/review-backbeat-audition`:
`99cd95d` gentle exits/evidence-gated counts;
`8965dd1` isolated opt-in pitch-play experiment;
`1a344ce` profile display;
`fc3a9f9` provisional sourced popup candidates;
`e1ed711` reusable original-music demo toolkit;
`5fc2642` regression coverage/fixtures.
This documentation commit completes the audit. No push, tag or merge requested.
The dated cutoff-story example now reflects the approved2026-10-22
Pacifico→Sorry→Ghetto placement, Sorry cue0, never next to SWV.

Verification: full isolated Python suite681 tests OK, one optional export test
skipped because this FFmpeg lacks libsoxr; expanded DJ workflow419 pass;
Rust46 pass, fmt and Clippy(-D warnings) pass; six strict deterministic managed
prompt checks have0 errors/0 warnings; diff/credential-pattern checks pass.
`.env` stays ignored/untracked; `.env.example` stays tracked. Pitch play remains
an approved **first-scope experiment**, NOT live-auditioned/audio-measured and
NOT a generic Build gesture. Provisional popup facts remain verified:false.
Demo copy no longer promises instant plans or automatic future-plan learning.

**Finished artist-footage gallery, replacing the prior title-card pictures:**
`Data/claw-dj-candidates/rnb-cooldown-mix-vol-02/promotion-2026-10-26/production/index.html`.
Four short MP4s55.70/53.41/58.17/30.74s, three longer TikTok alternatives
70.50/68.21/72.97s; total363.2MB. Same stable finished filenames.
Real Mixxx music from the seven saved captures is unchanged by the picture edit
(decoded PCM MD5 verified for all7). Complete32-count blends, labeled montage
jumps, concise hooks, viewer questions and twitch.tv/clawdj/LA business-hours
CTA. Related music-video footage is publicly sourced from Apple promotional
previews after public YouTube CDN downloads returned403. No cookies/DRM bypass.
Janet Again/Sisqo Thong Song/Ginuwine Pony/Ashanti Rock Wit U/Majid Body Talk
are explicitly **related artist footage** where the mix uses another song;
no lip-sync, endorsement or rights-clearance claim. Sources/hashes/shot timings
in `footage-sources.json`; readable `CREDITS.md` and `UPLOAD_NOTES.md` beside
outputs. Followed Monoclaw short-form-viral-content/Noe hook-retention guidance;
no reach guarantee or fabricated listening verdict.

All7 outputs full-decoded, probed1080×1920 H.264High30fps/AAC48kHz stereo,
checked picture boundaries, absence of unintended ≥200ms internal silence,
retained measured audio levels, inspected opening/middle/end frames.
Verification/gallery/current storyboards updated; temporary render folders and
partial downloads absent. Private production recipes/assets stay outside Git.
No upload/publication, new live playback or OBS write in this picture-edit pass.
R&B saved plan SHA remains
`ef58a4264382389bd00fd291ca8a91cb735985758b884d5098adbeb2cc20a061`.

## 2026-10-26 — R&B clips COMPLETE: fresh Mixxx captures and seven musical videos

Ernest clarified explicitly: **make the recordings from
RnB-cooldown-mix-vol-02; you have access to Mixxx**. This supersedes the prior
existing-recording blocker below. Do not ask him for an old VOD again.

Used idle Mixxx control API9995 and its native WAV recorder. Checked all decks
stopped, recorder idle, and OBS stream/record outputs inactive before each
capture. Read all11 effective notes for included sources. Captured saved
transitions222/223,174/175,65/66,106 via the unchanged real audition runner
(4bar lead/tail, same cues/sync/EQ/backbeat/faders). Seven original source WAVs
in Mixxx's configured container recording directory; exact paths/hashes in
capture-manifest. The recorder flushes one final~43ms block after status falls:
final evidence uses closed-file durations/hashes. Controls restored; recorder
and decks stopped. No OBS writes, generic Build, plan edits or uploads.

**Finished listening/download gallery:**
`Data/claw-dj-candidates/rnb-cooldown-mix-vol-02/promotion-2026-10-26/production/index.html`.
Four Shorts: Sorry-neighbors55.70s; Robin/Janet/Jesse53.41s;
BodyTalk/Sisqo/Ginuwine58.15s; Ashanti/Say I30.74s.
Three longer TikTok edits:70.50/68.21/72.95s. All include real recorded music,
motion/title cards, confirmed twitch.tv/clawdj + LA business-hours CTA, and
YouTube destination. Two-handoff montages explicitly say “Later in the set”.
They retain each full32-count blend. Say I remains requested0:00.

Final7 MP4s total~35.5MB:1080×1920 H.264 High30fps/yuv420p,
stereoAAC48kHz320kbps target. Every output full-decoded; audio loudness/true-peak,
absence of unintended internal ≥200ms silence, intended picture boundaries,
and exported frames checked. All7 source lead-ins independently matched the
original songs by waveform correlation0.9597–0.9965; corrected control-clock
timestamps to the recorded audio. Source recordings retained unmodified.
No new human listening verdict is claimed; these are fresh executions of the
saved approved recipes. `verification.json`, `edit-manifest.json`,
`capture-manifest.json` and final storyboards provide evidence. Current
lossless recording reel `recorded-handoffs.wav` is4:58 of seven independent
takes, NOT a full270-track continuous mix. Removed superseded silent previews.

R&B source artifact remains byte-identical:
`ef58a4264382389bd00fd291ca8a91cb735985758b884d5098adbeb2cc20a061`.
No commit/push/publication. Private production scripts retained beside outputs;
no product implementation or prompt/manifest/Pi changes.

## 2026-10-26 — R&B promotion production follow-up: picture previews ready

Ernest authorized making the proposed promotional clips. Four 12s
1080×1920 H.264/30fps **picture-only** motion previews, source cards,
captions, edit manifest, assembly script, storyboard and local preview page:
`Data/claw-dj-candidates/rnb-cooldown-mix-vol-02/promotion-2026-10-26/production/`.
Each preview explicitly says recording needed and has no audio stream.
Full decode/probe checks pass; extracted frames inspected; picture edits at4s
and8s confirmed. These are NOT finished musical clips; no listening/levels
claim applies to silent previews. Actual A/V assembly path unexercised.

Confirmed Twitch URL **https://www.twitch.tv/clawdj** from Ernest's direct
original request in docs/intents/intent__pop-up-music-facts-and-ernest-s-commentary-over--71fbe377.md.
Public past-broadcast listing via yt-dlp returned zero entries. Local Mixxx
recordings stop September2; Movies/candidate/export/likely download searches
found no verified October vol-02 recording. OBS read-only status unavailable;
no writes attempted. Async question asks Ernest for actual recording path or
VOD URL. This missing source blocks musical clips, not a new approval gate.
Do not silently reconstruct approved live audio from originals or substitute
an old set. Assembly is prepared to retain full32-count transitions and label
the middle montage cuts; targets ~55.6/53.3/57.9/30.6s.

R&B plan SHA remains
`ef58a4264382389bd00fd291ca8a91cb735985758b884d5098adbeb2cc20a061`.
No playback, recording, live plan edits, upload, publication, commit or push.
Keep source missing status explicit; once media supplied, locate and verify
the actual handoffs, render/inspect/listen, then report finished files.

## 2026-10-26 — Hip-hop Anthology vol-01 reviewed; R&B promotion briefs ready

Ernest requested musical refinement of his already-built 98-track
Hip-hop-Anthology-Vol-01, advice on external verse/chorus timestamps, and
R&B vol-02 short-form ideas using Monoclaw/Noe Murillo guidance.

Installed a revision-checked **WIP listening candidate** in the same named
hip-hop-anthology-vol-01 artifact; SHA
`7ef0e8ac30ef81a139bd2410ef8b788ea97fc2e43f723aa08c4685e017aec17c`.
All 98 recordings retained, 97 transitions / 296 events. All 98 effective
notes read through a stable read-only library snapshot: currently empty.
Moved faster records into the closing chapter to remove the 115.7→86.8 BPM
Juice/Right Back At You reset; 16 new adjacencies remain explicitly unverified.
Nas Album Intro now requests 0:00 with strict20ms cue; spoken opener handoff
uses native tempos without forced sync. Kept other cues, removed unmeasured
pitch/filter bridge recipes, retained gentle fades including double-time
count budgets. Eight cached-lyric-guided exit edits are provisional, NOT
human/audio-verified section boundaries. Reading LRC found Black Girl Lost /
Fa Ha outros mislabeled verse and a Throw Your Guns chorus inside a heuristic
verse. No library/cache metadata changed. No new guessed count shifts.

Private report, candidate, full dry-run log, manifest, installer and verified
pre-edit state backup:
`Data/claw-dj-candidates/hip-hop-anthology-vol-01/`.
Report `REVIEW_2026-10-26.md` lists all tracks, edits and priority auditions:
1 opener, 38 Throw Your Guns, 40 Imagine That, 61 Black Girl Lost,
84 Fa Ha, 89 Feel My Pain, 96 Terrordome, 97 Follow The Leader.
Full296-event dry-run, deck/load/preload identity checks, source fade budgets
and98 runner/double-time/alignment regression tests pass. No Mixxx playback,
recording, heavy analysis, provider call, commit or push. Plan inputs still
match source_revs; no freshness stamp on unrelated plans. Generic Build may
replace these authored artifact decisions; refine/audition the same artifact.

GUI selection remains **rnb-cooldown-mix-vol-02**, byte-for-byte unchanged;
current R&B SHA `ef58a4264382389bd00fd291ca8a91cb735985758b884d5098adbeb2cc20a061`.
Its hand_edit_2026_10_25 field is present; earlier Q-running notes below are
historical, not today's verified active identity. To run the reviewed Hip-hop
mix explicitly: `./scripts/run_mix.sh --plan brain/data/plans/hip-hop-anthology-vol-01/mix_plan.json`.
It still needs listening; simulation does not certify pleasant sound.

Private R&B campaign:
`Data/claw-dj-candidates/rnb-cooldown-mix-vol-02/promotion-2026-10-26/CLIP_BRIEFS.md`.
Four Noe-framework briefs: Pacifico→Sorry→Ghetto, Robin→Janet→Jesse,
Body Talk→Sisqo→Ginuwine, Ashanti→Say I from0. Preserve heard recipes;
Janet/Sorry approvals concern energy/vibe, not perfect backbeat claims.
45–59s two-handoff montages require clearly labeled middle cuts; continuous
two-handoff cuts are ~3–4min, not90s. Platform sources checked2026-10-26:
YT Shorts max3min, claimed >1min Shorts blocked per current official help;
TikTok route/account limits differ. YouTube Related video + channel profile
Twitch link is the intended funnel, not nonclickable Shorts comment URLs.
Actual October recording/VOD and confirmed Twitch URL still needed for
timecodes/rendering; async question sent. No media rendered or published.

External lyrics/section timestamps should be priors mapped to the exact
recording with local alignment/version evidence, confidence and human
overrides. Current LRC last-line times are not true vocal ends. No enrichment
product feature was added. Preserve all unrelated Pi/Claude edits.

## 2026-10-25 — actual Hey Lover/Shanice repair S ready; active Q still running

Ernest repeated that live transition2 remains off1 count and explicitly asked
**please fix**. Earlier10-24 diagnosis wrapper never changed the active plan;
its +/-2grid trials were too coarse for the measured local phase. User now
wants the supported saved-plan correction, not another A/B-only handoff.

Read actual short source blend windows at nice19/single-thread, no playback,
render, cache/library writes or model calls. `hey-shanice.10-25-source-windows.json`:
Hey Lover at grid292/308 has snare parity1/confidence.944/.788. Shanice cue
window32 and follow-on64 both show real beats on ODD grid ticks (phase1),
snare parity1 in real beats, confidence.720/.915 versus other.155/.309. Cue32
starts on the offbeat half of the double-time grid. **Post-sync +1GRID tick to33**
puts Shanice on a real non-snare; next snare35 is1real beat after start, matching
Hey Lover309 after fadeanchor308. +2grid (one audible count) leaves the offbeat
phase wrong. This is source-based local backbeat correction, not new perfect
count1 detection or human listening approval. Correct prior coarse advice.

Prepared full supported S outside repo:
`Data/claw-dj-candidates/rnb-cooldown-mix-vol-02/mix_plan.10-25-S-hey-lover-shanice.json`,
SHA `0e4aef9bdfade32f69f42afdc85f09afc6e9010169de5a536a982cb1346b4ccc`.
- Actual transition2 adds existing `snare_align` after sync, not a private
  adapter/unsupported directive. 32-count gentle blend/EQ/native tempo unchanged.
- Shanice cue stays10.265s/grid32, now strict20ms to reject silent wrong seeks.
- Shanice body534→533 compensates the +1grid advance; outgoing anchor599 and
  Shanice→SWV transition unchanged. Bar-guard compensation tested over20 first
  counted indices. Hey Lover fade308/source210.247816s remains unchanged.
- Only these execution changes plus Hey Lover assessment metadata. All268
  other transition events and31 active pair audition recipes preserved; all270
  effective notes read and hashed. All8 heard Janet/Sorry/Say I/Sisqo control
  sequences still match; full812-event fake runner and dry-run pass. Repaired
  seam emits exactly one beatjump_1_forward immediately after beatsync, strict
  cue forwarded; both decks stop in simulation. Fifteen safety regressions pass.
- No product Python/prompt/manifest or Pi edits needed; existing supported
  behavior suffices. No generic Build or fresh LLM review.

**NOT INSTALLED YET:** actual full Q still running when checked (do not rely on
old PID17456/17457; recheck). Live SHA remains
`16c4700f6f9ccd920fe17a82792ebb5d2d5b3420ef6c82571d323fdd04d4626e`.
All active state/notes/locks/journal bytes untouched. Source revisions already
stale from prior inputs; no blanket freshness restamp. Unrelated Maxwell R still
private/uninstalled. An async status question asks Ernest to report when he
stops the mix; never infer elapsed time as approval or kill his playback.

Private `tools-2026-10-25/install_S.py` is ready: verifies base/input/effective-note
hashes and simulation evidence, refuses active runners, then verified external
backup of all state files, two pending AGENT note overlays/pair intent (not fake
human approval), atomic S publication and journal. --check-only verified ready/
busy; fake busy refusal proves no plan/state/journal writes. No new audition
required before installation under repeated explicit request. Once run stops,
agent should execute installer and run normal run_mix.sh --dry-run, update this
status to installed with new SHA/backup. Can also be human-run from repo root:
`.venv/bin/python "$HOME/.openclaw/workspace/Data/claw-dj-candidates/rnb-cooldown-mix-vol-02/tools-2026-10-25/install_S.py"`
Then normal `./scripts/run_mix.sh`. No old R/N/P/Q installers.

## 2026-10-24 — Hey Lover → Shanice off1 count; isolated diagnosis ready

Ernest hears live Q transition2 (#10/812), Boyz II Men Hey Lover → Shanice
I Love Your Smile, **off by1 count**. Treat this as a human negative verdict,
not approval of any correction. Later Shanice body534→531 bar-guard message
occurs after the handoff; it does not establish the cause of the earlier error.
Direction (early/late) remains unknown. Keep this musical pairing for now;
no re-order/cut/filter exit proposed.

Live active Q SHA `16c4700f6f9ccd920fe17a82792ebb5d2d5b3420ef6c82571d323fdd04d4626e`
remains unchanged. Current input revisions differ from its historical source
revisions; no freshness stamp or input/journal write was made. Pending Maxwell
R remains private/uninstalled. Read both current effective song notes read-only.
Shanice has a double-time187.881 BPM grid, real~94:1 audible count=2gridbeats
(~0.639source seconds), not the fixed one-grid snare_align jump (~halfcount).
Hey Lover fade anchor remains308/source210.2478s; Shanice cue10.265s/grid32.
Shanice → SWV exit599, SWV approved400-start/44-count/12-hold, other approved
pairings and all active plan/notes/locks/journal bytes are untouched.

Prepared private unheard `audition.10-24-hey-lover-shanice.json` and
`audition_hey_lover_shanice.py` in Data/claw-dj-candidates/rnb-cooldown-mix-vol-02/.
Use **the private wrapper**, not JSON alone: the wrapper inserts an explicit
post-sync2-grid jump on incoming deck2 for flags+1/-1. JSON contains only the
original smooth32-count gentle blend. No production move/runner feature was
added. Existing run_audition handles port validation, busy runner/deck refusal,
4bar lead/tail, real event path and Ctrl-C/stop/neutralize cleanup. Private setup
adds strict20ms cues on both decks (outgoing setup normally drops source-load
cue options; wrapper forces them for this experiment only). Direct2-grid
forward/backward controls avoid changing persistent beatjump_size, no millisecond
nudge or incoming cue offset. No original track/cue/exit is modified.

First test --shift-counts0: precise requested cues with NO phase jump. If it
aligns, do not add a shift. If stilloff, compare --shift-counts1 and-1. Neither
direction is claimed correct. Lead-in setup and all musical events exactly
match full Q transition2, except experiment-only strictcue verification and
explicit optional count jump. All three dry-runs and fake-control executions
pass with real sockets forbidden; verify one2-grid jump immediately after
incoming beatsync only for+/-1, strict options forwarded, both decks stopped.
Control/load/discovery/clock mocks do not prove audible alignment. Mini and
wrapper hashes/checks are in adjacent .checks.json; reconstruction under
`tools-2026-10-24/`. No analysis/render, model calls, playback, live install,
source-code/Pi edits or commits. Await Ernest's ear before saving a correction.

From repo root, after stopping the full mix in Ernest's terminal:
`D="$HOME/.openclaw/workspace/Data/claw-dj-candidates/rnb-cooldown-mix-vol-02"`
`h() { .venv/bin/python "$D/audition_hey_lover_shanice.py" --shift-counts "$1"; }`
`h 0`, then only if stilloff `h 1` and `h -1`. No LLM review requested.

## 2026-10-23 — alignment safeguards implemented; current Q left running

Ernest explicitly authorized backup, no audition, implementation of the Python
changes, and testing when he returns. He then started the CURRENT full mix.
Do not stop it or replace its artifact/inputs. Live active Q remains SHA
`16c4700f6f9ccd920fe17a82792ebb5d2d5b3420ef6c82571d323fdd04d4626e`.

Implemented: planner withholds ambiguous ordinary/double-time count corrections
and weak-read whole-beat shifts; inferred snare_align cannot bypass uncertainty.
Explicit existing human overrides remain. New opt-in per-load
`cue_tolerance_ms` provides stopped-deck millisecond verification, quantize
restoration/recheck, preflight validation and stop/neutralize on strict failure.
Omitted field preserves legacy controls; audition setup forwards the option.
No reliable automatic count-1 detector or Maxwell nudge is claimed.

Verified backup of nine plan/state/journal files and already-dirty source:
`Data/claw-dj-backups/rnb-cooldown-mix-vol-02/build-R-2026-10-23_081400/`.
Private full candidate (NOT INSTALLED):
`Data/claw-dj-candidates/rnb-cooldown-mix-vol-02/mix_plan.10-23-R-maxwell-file-head.json`,
SHA `48c65efe0acb0dc22b23473362068f085727f63cad5c5d9c44fa3619bc9593c4`.
Only execution edits: Urban Theme preload9.7274s->requested0.000s with strict20ms,
its body183->199 preserving outgoing source139.254464s/grid232 into Marvin Gaye.
All269 transition events and all31 active saved pair recipes unchanged. Pending
plan-only notes/order intent is in its manifest, NOT a human listening approval.

Automated evidence: 105-test pre-change baseline; 211 selected tests now pass,
including15 new regressions which failed before the fix. All8 recent Q seam
control sequences still match exact heard miniatures; Q/R full812-event
fake-control simulations and dry runs pass with no real sockets. Sound/count
alignment and R's strict zero entry remain UNHEARD. No playback/render/model
calls/install/commits. Existing unrelated git diff-check warning in
`tests/test_onset_analysis.py` (blank EOF) was left alone. Requirements/story:
`docs/requirements/backbeat-start-safety.md` and
`user_stories/story__do_not_turn_uncertain_backbeats_into_guessed_count_shifts.md`.
Next: user returns; test new Maxwell entry/alignment, then promote by checked
backup/revisions/notes after the current run stops, never use generic Build.

## 2026-10-22 — LIVE Q ready for run_mix.sh: approved Say I file-head entry

Ernest heard `audition.10-22-say-i-from-zero.json` and said **save this this
works**, then explicitly requested all approved changes ready in
`./scripts/run_mix.sh`. Saved his verdict, updated only the Ashanti → Say I
pair lock and Ashanti/Say I plan-note overlays, retaining earlier notes as
history. This supersedes the19.568617s entry for this mix.

**Active full Q is installed** at
`brain/data/plans/rnb-cooldown-mix-vol-02/mix_plan.json`:270tracks,812events,
269transitions; SHA `16c4700f6f9ccd920fe17a82792ebb5d2d5b3420ef6c82571d323fdd04d4626e`.
It includes all four reinserted songs and every approved Janet/Sorry/Say I/Sisqo
placement plus prior Claude edits. `run_mix.sh` resolves it and its dry-run
passes. All8 approved seam control sequences match their heard auditions;
full812-event fake-control simulation passes with real sockets forbidden.
Source revisions current. All269 transition events are unchanged from P.
Only Say I preload entry and its body count change: requestedcue0.000s,
body239→271 (+32counts) preserves the approved outgoing fade at grid304 /
source182.768617s into Fabolous, whose cue remains0.1803s. Other three recent
transitions, Ashanti fadegrid320/source200.380728s, older approved settings and
all source exclusions/skip handoffs remain unchanged.

**Record requested versus observed accurately:** Ernest's heard log says
`cue0.00s verified at0.37s` for Say I. The approved control request is0.000s;
Mixxx's reported position was approximately analyzed beat0 (0.368617s), not
proven literal sample zero. Preserve the exact heard request and existing
runner behavior; do not force a new cueing/quantize workaround. The immutable
heard mini SHA is `b870a391866abba04be1ffb7e1456f09a9f9762b02246586d82e0f98ec4fab91`.
Human approval and installation details are in its adjacent verdict file.

Verified backup before install:
`Data/claw-dj-backups/rnb-cooldown-mix-vol-02/install-Q-2026-10-22_073423/`.
Earlier P and exact heard minis remain saved. Private full Q and reconstruction
scripts `save_say_i_zero.py`, `verify_approved_Q.py`, `install_approved_Q.py`
live under the candidate directory. No active mix/audition runner at install;
backup verified, atomic write and human-authorized journal entry completed.
No playback, generic Build, model calls, render, OBS/Pi/source-code changes or
commits. Inherited base Claude review is not a new review of human hand edits.
No pending entry experiment remains. Run normally with `./scripts/run_mix.sh`.

## 2026-10-22 — LIVE P: all four reinserts kept; Say I zero-entry test pending

Ernest heard all four new seams and said **keep all4**, the song selections and
backbeat matching when needed were good. Saved four human pair locks and six
track-note overlays, retaining prior notes. This is positive human listening
approval, not independent measurement of perfect beat/count accuracy.

**Active vol-02 is now full P**, 270 tracks / 812 events / 269 transitions,
SHA `fc1b414e6a8ab6bc100e482b0bf07dbc465dcd6297f71698c46d4cad71124d8a`.
`./scripts/run_mix.sh` uses it. Saved private exact full baseline:
`Data/claw-dj-candidates/rnb-cooldown-mix-vol-02/mix_plan.10-22-P-all-four-approved.json`.
- #65/#66 Body Talk → So Sexual → Ginuwine So Anxious. Body Talk fade grid276 /
  180.102517s; Sisqo cue0.424036s, fadegrid336 /208.437794s; Ginuwine cue20.0982s.
- #106/#107 Ashanti Take Me Tonight → Say I (Clean) → Fabolous Trade It All Part2.
  Ashanti fadegrid320 /200.380728s; **approved Say I cue19.568617s/grid32**,
  fadegrid304 /182.768617s; Fabolous cue0.1803s.
All four exact heard32-count standard blends retained; native pitch, sync,
light EQ/gradual bass swap, no nudge or extra center hold. The earlier Janet
and Sorry seams are now #174/#175 and #222/#223; their musical settings remain
unchanged. All265 unrelated O transitions, all27 existing live pair records,
other cues/body/fade anchors and Suite Theme skip handoff preserved; deck
ownership changes only as needed after insertions. Ashanti and Body Talk bodies
are adjusted to reproduce their newly approved earlier fade anchors. Full812-event
fake-control simulation and runner dry-run pass. All8 newly approved seams
(including Janet/Sorry) match exact heard control sequences after deck remapping;
fixed-order stop/neutralize cleanup is compared independently. Source revisions
current, all270 effective notes read/hashed, historical locks retained and
active/orphaned labels reconciled. Install journaled with human authorization.

Verified backup before P: `Data/claw-dj-backups/rnb-cooldown-mix-vol-02/install-P-2026-10-22_072939/`
contains full O and note/lock/playlist/selection snapshots. Private scripts
`approve_remaining.py`, `assemble_approved_P.py`, `verify_approved_P.py`,
`install_approved_P.py` preserve reconstruction. No generic Build, model calls,
render, playback, OBS/Pi edits or commits. Inherited Claude review belongs to
base order; no fresh model review for human-approved hand edits.

**Say I did NOT start at0:00 in the approved audition: it entered19.568617s.**
Ernest asked to save/keep everything and try just that incoming entry at0:00;
other three transitions must stay exactly as heard. Prepared separate two-song
`audition.10-22-say-i-from-zero.json` (SHA `b870a391866abba04be1ffb7e1456f09a9f9762b02246586d82e0f98ec4fab91`).
Only Say I load cue changes to exactly0.000s; outgoing Ashanti seek/fade anchor,
32-count blend, moves and native pitch/tempo behavior are identical. No other
transition in this miniature. Its count relationship and softer opening are
UNHEARD; do not replace the approved baseline without Ernest's verdict. Both
approved three-song minis are immutable, with human verdict/installation
sidecars. Whole-mini and transition1 dry-runs and fake-control execution pass;
load receives exactly0.0s and both decks stop; active plan/input bytes unchanged.
No LLM review requested. User runs from repo, full mix stopped:
`.venv/bin/python -m hands.audition_transition --plan "$HOME/.openclaw/workspace/Data/claw-dj-candidates/rnb-cooldown-mix-vol-02/audition.10-22-say-i-from-zero.json" --transition 1 --lead-bars 4 --tail-bars 4`.
Await this single entry verdict. Do not alter the other three kept transitions.

## 2026-10-22 — LIVE O installed; remaining auditions ready

Ernest heard and kept **Pacifico → Sorry → The-Dream Ghetto**. His approval is
for complementary energy, vibe and percussion themes, pleasant rather than
dissonant, not certification of perfect beat/backbeat/count alignment. Exact
heard miniature SHA `2b5c581add28` is immutable. Both pair locks and all three
note overlays saved with human attribution; previous notes retained as history,
with newer placements explicitly superseding SWV → Sorry and Sorry → Say I.

At Ernest's request to make `./scripts/run_mix.sh` ready, installed full O into
active `brain/data/plans/rnb-cooldown-mix-vol-02/mix_plan.json`: **268 tracks,
806 events, 267 transitions**, SHA
`2c7408fa2172446c9b4142878fe962276084779e707a87960291d2fd043db121`.
O = Claude's live M plus the four exact heard Janet/Sorry seams: **#172/#173
Robin Sex Therapy → Janet Would You Mind → Jesse You**, **#220/#221 Pacifico →
Sorry → Ghetto**. Other 263 transitions and all 23 existing live pair records
are preserved; original cues/bodies/fade anchors retained, adjusting deck
ownership only where insertions require it. Existing Suite Theme same-song
skip handoff, historical Claude edits and SWV → 112 at 36 counts are retained.
Backbeat assessment metadata on new seams is unverified, reflecting what Ernest
actually approved. All effective notes read and hashed. Source revisions current;
active/orphaned pair labels reconciled without deleting historical records.

Backup: `Data/claw-dj-backups/rnb-cooldown-mix-vol-02/install-O-2026-10-22_071622/`
includes prior M, notes, locks, playlist and selection; hashes verified. Journal
records installation/human authorization. Private authoring/installer/checks in
candidate `tools-2026-10-21/`. Full runner dry-run and 806-event fake-control
simulation passed (real sockets forbidden); four full-context audition control
sequences exactly match the heard minis. `scripts/run_mix.sh --dry-run` resolves
the correct active plan and passes. No playback, generic Build, render, model
call, OBS/Pi file edits or commits. Original accepted Claude review belongs to
base M, not a fresh review of these hand edits. Janet-only N installer is now
obsolete and will refuse changed live/input revisions; do not run it.

Ernest next requested auditions for **Say I** and **So Sexual**. Both remain OUT
of live O pending verdict. Private UNHEARD files under
`Data/claw-dj-candidates/rnb-cooldown-mix-vol-02/`:
- `audition.10-22-say-i-ashanti-fabolous.json`: a1 Ashanti Take Me Tonight →
  Say I (Clean), a2 Say I → Fabolous Trade It All Part 2. Say I cue grid32 /
  19.568617s per effective note; fades Ashanti 200.381s and Say I 182.769s.
- `audition.10-22-so-sexual-body-talk-ginuwine.json`: a1 Body Talk → So Sexual,
  a2 So Sexual → Ginuwine So Anxious. Sisqo cue0.424036s, Ginuwine pinned20.0982s;
  fades Body Talk180.103s and Sisqo208.438s.
Both use gentle32-count standard blends, sync/light EQ/gradual bass swap,
native pitch, no filter exit/inferred snare jump. Private timing brought earlier
in whole bars to finish before own quiet outros; existing LIVE cues/anchors are
unchanged. Cached lyric sections are incomplete (especially Sisqo); no claim of
instrumental entries or certified clean vocal overlap/count alignment. So Sexual
intro is softer (-26..-18dBFS versus Body Talk -16..-11); listen for level handoff.
Only short clipped windows checked with single-thread analysis, no audio export.
Each full-mini and both audition dry-runs and fake-control executions/cleanup
pass. No LLM review requested. Use four-bar lead/tail; collect each verdict and
save human note/lock before splicing. Do not use Generic Build. New private
source/checked manifests/commands in `AUDITIONS_REMAINING_2026-10-22.txt`.

## vol-02 Janet audition: both blends kept; full candidate N ready (2026-10-21)

Ernest heard `audition.10-21-janet-robin-jesse.json`, transition 1, and said
"I like this" / "let's just keep it it's the best effort so far". Preserve
Robin Thicke **Sex Therapy → Janet Jackson Would You Mind**: 32 counts,
Robin fade at grid 401 (215.016 s), Janet cue 0.066916 s / grid 0; sync,
light EQ, gradual crossfade/bass swap, then native tempo. Human-verified
best-effort lock and both plan DJ-note overlays saved, preserving existing notes.
The lock is pending/orphaned because Janet is not yet in live candidate M.
Ernest then heard **a 2, Janet → Jesse Powell You**, and liked it too. This is
approval of **energy and vibe**, "more of a feel", not a claim that beats,
backbeats or snares were measured/verified. Both exact 32-count blends are now
locked and noted on all three songs. Janet fades at grid 336 / 199.279 s;
Jesse enters at 17.3787 s / grid 32. No nudge or extra center hold.

Full candidate `Data/claw-dj-candidates/rnb-cooldown-mix-vol-02/mix_plan.10-21-N-janet.json`
(SHA 7b138171102a) inserts only Janet into live M: 267 tracks, 803 events,
new seams #172/#173. All 264 other transitions and 23 already locked pairs retain
their musical settings; subsequent deck identities swap to accommodate one
extra track. Existing cues, bodies/fade anchors and all other songs are retained.
Full runner dry run and both full-context audition dry runs pass. Simulated
control writes for both seams match the heard miniature; installer checks were
tested in a temporary workspace, including busy refusal and backup verification.
The miniature remains unchanged (SHA 600ced8aebc8). **Live M is unchanged**;
user runs `tools-2026-10-21/install_janet_N.py --install-after-stream` from the
repo root when finished streaming. Default invocation only checks; it backs up
and atomically installs only with the flag, rejects changed inputs/active runners,
then journals the install. No agent playback, live install or commit performed.


## Public demo short (2026-10-19; replaces the 2026-10-18 investor draft)

- Ernest's direction, 2026-10-19:
  - safe to post publicly;
  - mostly the GUI and use from an AI harness (Claude Code, Codex, …);
  - no "raising" and no money ask.
- Doc: `docs/marketing/DEMO_SHORT.md`. It covers the shots, the VO script, Ernest's 3 steps (iPhone Voice Memos → `import-vo`, OBS take of the demo-music audition, `assemble`), a claims check and the public-safety rules.
- `scripts/demo/demo_music.py` (new):
  - two original, royalty-free instrumentals: Night Drive (90 BPM, Am) and Velvet Hour (92 BPM, C);
  - a 2-track `mix_plan.json` in `~/.openclaw/workspace/Data/Public/Music/claw-dj-demo/`;
  - the plan passes the runner and audition dry runs. Mixxx performing it for real (the OBS take) is still untested.
- `scripts/demo/demo_kit.py`:
  - the bed and blend come from `storyboard.blend.plan` (the demo plan);
  - new visual kind `agent` (a Claude Code session replaying real `plan_cli` commands and output);
  - `chips` text style; `text_no_obs` (the tag reads BLEND PREVIEW unless `--obs`);
  - `import-vo` (one take split at the longest pauses, or one file per line);
  - `stills --gui URL`; `assemble --frames` (contact PNGs, no encode); `focus_end` pans.
- GUI stills come from a sandbox: a scratch copy of the repo and `brain/data`, with its editor on port 8788 and a fresh "Sunday Slow Jams" plan built by `plan_cli` in 4.3 s. The live plans and `active.json` were untouched.
- Media goes to `~/.openclaw/workspace/Data/Public/Videos/claw-dj-demo-short/` (not Git). The old `claw-dj-investor-demo/` drafts use Sade audio: private only, don't post.
- `brain/web/arrange.js`: the Arrange header showed "Artifact: v3 · [object Object]" because `profile` is an object. It now shows the profile name.
- Pending:
  - Ernest's voice;
  - the OBS take;
  - re-take `arrange.png` after the fix;
  - render the drafts. Rendering is deferred while Ernest streams: CPU.
- Runner field `outgoing_level` (`hands/run_mix_plan.py`) still needs adding to its PDD prompt (prompts/hands).

## vol-02 fixes from the 2026-10-17 transition log + "no abrupt cut-offs" (2026-10-17)

Ernest's notes are in `~/Desktop/transition-log-2026-10-17.md`. The plan is `~/.claude/plans/clever-humming-sun.md`. The live `mix_plan.json` (rev 22556f2e) is unchanged and backed up as `~/.openclaw/workspace/Data/claw-dj-backups/rnb-cooldown-mix-vol-02/mix_plan.2026-10-17_131745.before-10-17-fixes.json`.

**Don't press Build** on vol-02. It would drop the hand edits: the Betcha insert, the #85 nudge and bridge tempo, the 10-15 rides, today's re-pairs and nudges.

**New rule, enforced: no abrupt cut-offs.**
- Ernest: "202 is terrible. I hate the sharp cut off of Sade's song. DO NOT DO THAT."
- Records:
  - new story `user_stories/story__never_end_a_song_with_an_abrupt_cut_off.md`;
  - amended exemptions in `story__blend_with_gentle_faders_never_fast.md`;
  - intent `docs/intents/intent__no-abrupt-cut-offs-...-22291d42.md` and a PRODUCT_INTENT entry, both from `pdd intent apply`.
- PDD's prompt step failed (local Qwen3.8 9B: "Cannot add existing module" ×3). The prompts were edited by hand: `plan_mix_build` 20d, `showcase_moves` R7, `audition_transition` 7/8, `live_kit` 8b.
- Code:
  - Build never picks `half_time_or_cut` (it uses `tempo_gap_blend`) and never applies a model's exit (`showcase_moves.EXITS` is empty).
  - `exit_style=echo_out|filter_drop` and `entry_style=beat_drop` work only with a DJ note `abrupt_reason="..."`. The transition then records `abrupt_exit`.
  - `run_mix_plan.check_no_abrupt_exits` refuses unmarked abrupt exits before play, and the audition refuses them too.
  - The playbook's echo-out section is marked superseded.
- Consequence: the live vol-02 plan and candidates A/B now refuse at #35 (Majid Jordan "A Place Like This" → Joe "More & More", the 10-15 echo-out). Candidate C fixes that. The #35 transitions.json override note says REJECTED.

**Nudge fix.**
- `nudge_incoming` used to turn quantize back on in the same instant as the seek, so Mixxx could snap the seek back. Ernest heard #199 still off with +140 ms; the #85 nudge has the same code.
- It now keeps quantize off until the seek lands, measures the deck lead from `beat_distance`, re-seeks once if it missed by more than 12 ms, and prints `measured lead ... after sync -> ... ms`.
- `audition_transition --nudge-ms MS` tries a nudge without editing the plan.

**Ernest's audition results:**
- #212 Maxwell → Rapture **APPROVED**. Recorded in DJ notes, plan directives and an override; the bunch is Maxwell → Rapture → About Time.
- #199 off by "an eighth note + a little more" (pre-fix nudge).
- **#199 Cherry Pie → Paradise APPROVED** in candidate C after the nudge fix: "it sounds very good". The runner printed `measured lead -0 ms after sync -> +140 ms`, so the nudge held. Recorded in both songs' DJ notes and a transitions.json override (+140 ms is only in the hand-edited plan; Build can't store it). Lesson: `docs/LIVE_MIX_LESSONS.md` Timing #5.
- **#202 Turn My Back → Bee Gees "How Deep Is Your Love" APPROVED** (candidate C, 2026-10-18): "This is good". Recorded in both songs' DJ notes and a transitions.json override. No nudge.
- 2026-10-18, candidate C:
  - **Kept:** #5 SWV → Sorry and #6 Sorry → Say I, both "for now" as best effort. Sorry is dembow/moombahton with no 2-and-4 snare; its DJ note says so.
  - **Kept:** #207 112 → Babyface, a long unsynced ballad blend.
  - **Approved:** #217 Small Talk → Baby and #218 Baby → Pacifico.
  - All recorded in DJ notes and overrides.
- **Candidate D** = C plus two changes (`fixes1017/splice3.py`). The full dry run passes with 797 events. Not heard yet.
  - **#208 Babyface → Cruisin'** becomes a 64-beat blend so the snares overlap. Ernest asked for "at least a bar". Snares measured 0 ms apart throughout. Cruisin's ride 448 → 416 keeps its anchor 481.
  - **#220 R. Kelly → Jealous** nudge goes from −250 to −205 ms. Ernest: "almost there … fractionally". The measured snare offset drifts from −255 to −185 ms across the blend, because R. Kelly speeds up against his grid.
- **LIVE 2026-10-18 08:32: candidate E is now `brain/data/plans/rnb-cooldown-mix-vol-02/mix_plan.json`.** Ernest asked for it to be ready for `./scripts/run_mix.sh` before streaming. `run_mix.sh --dry-run` passes with 797 events.
  - Previous live plan backed up to `~/.openclaw/workspace/Data/claw-dj-backups/rnb-cooldown-mix-vol-02/mix_plan.2026-10-18_083243.before-10-18-E.json`.
  - E = D plus three changes:
    - #208 approved, with Babyface "slightly softer". New runner field `outgoing_level` 0.85: the outgoing channel fader eases down over the first quarter of the blend and is restored after that deck stops. Covered by a test.
    - #220 uses the −185 ms nudge, Ernest's pick by ear.
    - #36 A Place Like This → More & More kept as a best effort. More & More's only snare is on the "and" of 4.
  - DJ notes, overrides and the journal entry `ear_fixes_2026-10-17` are recorded. Sorry's DJ note was reworded to describe the dancehall/tropical-house (dembow) pattern.
- **Heard live 2026-10-18 (stream):**
  - **Done after the stream:** Diana Krall "They Can't Take That Away From Me" removed from the whole mix. She was only track 1; Ernest moved her to a jazz plan in #curate.
    - Hand-spliced from candidate `mix_plan.10-18-F.json`; Simply Red now opens from its cue.
    - Live plan: 264 tracks, 794 events; the dry run passes; journal action `remove_track`.
    - Backup: `~/.openclaw/workspace/Data/claw-dj-backups/rnb-cooldown-mix-vol-02/mix_plan.2026-10-18_201716.before-krall-removal.json`.
    - **Transition numbers are now one lower.**
  - **#38 (was #39) Boyz II Men "End Of The Road" → Majid Jordan "Violet":** backbeat off by one full count. Both grids are double-time (149.89 and 150.0), so that's 2 grid beats.
    - The measurement was ambiguous: Violet hits evenly on every count, and End Of The Road's outro accent lands once per bar.
    - Candidates for Ernest's ear, both keeping Violet's fade anchor 1056:
      - `mix_plan.10-18-G1.json`: Violet cue grid beat 2 (0.813 s);
      - `mix_plan.10-18-G2.json`: Violet cue grid beat 6 (2.413 s).
  - **#38 verdicts (2026-10-18):** G1 is "off by a count" and G2 is "off and bad"; the original was also off.
    - Cause: End Of The Road is 12/8. Its pulse repeats every 3/6/12 grid beats, with a cappella claps every 6 (2.4 s). Violet is 4/4: every 2/4/8 grid beats, backbeat every 1.6 s. No offset locks a 3:2 pattern. Both DJ notes record this.
    - **Re-pair candidate `mix_plan.10-18-H.json`** (scratchpad `fixes1017/splice7.py`, a generalized splice2): Keith Sweat "I'll Give All My Love To You" moves from #91 to between them.
      - #38 EOR → Keith Sweat: unsynced ballad blend over his drumless intro, like #207.
      - #39 Keith Sweat → Violet: both A♭, synced, measured in phase.
      - #91 50 Candles → I Need Love: 50 Candles rides +1 grid beat, now 0 ms.
      - 260 of 263 blends are unchanged, and the dry run passes. Not heard yet.
  - Known gap: `hands/mix_duration.estimate_mix_seconds` ignores `preload_after_transition`, so deck tempos stay at the first loads' BPM. That made the estimate swing from 20.5 h to 15 h when the opener changed. It's an estimate bug, not a plan change.
- #219 R. Kelly → Baby terrible: needs a re-pair.
- **LIVE 2026-10-21 19:28: candidate M** (rev 42a74d4c63e8, 266 tracks). Ernest ran the `!` install. `run_mix.sh --dry-run` passes with 800 events.
  - Backup: `~/.openclaw/workspace/Data/claw-dj-backups/rnb-cooldown-mix-vol-02/mix_plan.2026-10-21_192857.before-10-21-M.json`. Journal action: `install_candidate`.
  - Live is J plus #4 (accepted, locked) and #5 → 112 "Be With You" (36 beats, not yet heard at that length). Sorry, Say I, Would You Mind and So Sexual are out of vol-02, pending Ernest's call.
  - Transition numbers from #6 on are −4 vs J, so candidate H's re-pair is now #35/#36/#90.
  - **The four songs stay in the library and playlist, not deleted.** Ernest wants another AI harness to find their pairings with him. Its prompt is `~/.openclaw/workspace/Data/claw-dj-candidates/rnb-cooldown-mix-vol-02/PAIRING_PROMPT_2026-10-21.md`, and its tools are copied to `tools-2026-10-21/` next to it.
- **2026-10-21: 10-20 car notes (via Grok) and the root cause of the "off by one count" errors.** Plan: `~/.claude/plans/clever-humming-sun.md`.
  - **Root cause (code, not yet committed):**
    - `onset_analysis.count_shift_beats` assumes grid beat 0 is count 1. When the snare parities disagree it always moves +1 beat, so it's a coin flip whether count 1 lands on count 1 or count 3.
    - 99 of 269 vol-02 blends took that branch. They include SWV remix → "I'm So Into You" (moved to 421; 419 is right) and 4 of the 6 off-by-one notes from 10-15.
    - **New:** `bar_count_guessed()`. Build now marks those blends `backbeat.status: "bar_guessed"`, and they're counted in the build summary.
    - Tests: `tests/test_onset_analysis.py` and `tests/test_blend_window.py`. The full suite is otherwise unchanged; the same 4 earlier failures remain (collection schema, performance/ffmpeg, editor refresh).
  - **Count-1 detector pilot** (scratchpad `fixes1021/bar_phase.py`, `validate.py`): kick, snare and chord changes folded per beat-in-bar over the middle of each song.
    - It flags all 4 ear-bad blends and confirms SWV at 419.
    - But it agrees with only 9 of 14 approved blends, so it's **not wired into Build**. It's a hint only.
  - **SWV → SWV #4:** no change. The live fade at 419 meets count 1 on count 1, and both songs' snares sit about 15 ms behind their grids, about 1 ms apart. No nudge is needed.
  - **Candidates K / K-b** (`fixes1021/mini2.py` + `splice10.py`; backup `mix_plan.2026-10-21_080503.before-10-21-K.json`):
    - The block "Sorry → Say I → Would You Mind" moves to between Cassie "Miss Your Touch" and Majid Jordan "OG Heartthrob".
    - New seams:
      - #5 SWV "I'm So Into You" → Sisqo "So Sexual";
      - #12 Cassie → Sorry, with Sorry from 0:00 over Cassie's own fade;
      - #15 Would You Mind → OG Heartthrob, with OG cued at beat 32 after its −28 dB intro.
    - K-b differs in the two counts that are guesses: #5 fades at 318 instead of 320, and #15 at 335 instead of 337.
    - 266 of 269 blends and all 23 approved/kept pairs are unchanged. Dry runs pass with 812 events. Nothing has been heard. Ernest auditions `a 4; a 5; a 12; a 13; a 15` on each.
  - **Ernest's audition of K, 2026-10-21 (verdicts, nothing approved yet):**
    - #4 SWV remix → "I'm So Into You" at 419: "DEFINITELY off by 1 count". So the detector's 419 was wrong too; both 421 and 419 have now been heard off. Test copies `mix_plan.10-21-K4-420.json` (bar-for-bar on the grids) and `K4-418.json` change only that fade; not heard yet.
    - #12 Cassie → Sorry: rejected. "I'd rather mix Cassie into another song with the same boom bap percussion (hip hop or rnb)."
    - #5 "I'm So Into You" → "So Sexual": rejected. SWV should go into something with matching boom-bap drums.
    - #15 Would You Mind → OG Heartthrob: rejected in both K and K-b, and #5 in K-b too. "OG Heartthrob goes into boom bap but Jackson's Would You Mind is more of a slow ballad … the pairings don't match." Would You Mind measures 0.15 percussive; OG Heartthrob 0.31 with a 0.82 kick share.
    - The numbers agree (`fixes1021/groove.py`, a percussive-energy share plus the kick share of the drums, over 60 s from the middle of each song): So Sexual 0.43/0.43 and Sorry 0.35/0.48, against 112 "Be With You" 0.55/0.79 and Mya "Best Of Me" remix 0.64/0.72.
  - **Candidate L** (`mix_plan.10-21-L.json`, sha 9a72d7347e90; `fixes1021/mini3.py` + `splice11.py`, pairs in `pairs_L.json`). It re-pairs by drum feel and is built from live J:
    - opening, 90s boom bap: #4 SWV remix fade at 420; #5 "I'm So Into You" → 112 "Be With You" (new); #11 Cassie → OG Heartthrob and #12 OG → P.M. Dawn are the live pairs;
    - ballads: #202 Bee Gees "How Deep Is Your Love" → Would You Mind → #203 Simply Red "Sunrise";
    - 2000s R&B: #231 Ne-Yo "Stay" → Sorry from 0:00 → #232 Say I (live blend) → #233 So Sexual → #234 New Edition "If It Isn't Love".
    - Checks: 263 of 269 blends unchanged, all 23 approved pairs identical, 812-event dry run. `levelsL.py` levels are fine; Bee Gees, Stay and Say I fade out on their own endings under the incoming song.
    - #203, #233 and #234 are `bar_guessed` counts. Not heard yet.
  - **#4 count approved (K4-420): "this is better".** It's recorded as a DJ note overlay on the SWV remix.
    - The runner trimmed the ride 32 → 28 beats to fit before the remix ends (291 s), so the blend he heard actually ran from 416 to 448. That's the same count.
    - Next ask: "allow for blend to last longer and since the snares line up ... both songs for a short while can be at similar 'relatively high' levels".
  - **New runner feature: `center_hold_beats` on a transition** (`hands/run_mix_plan.py`: `center_hold_fraction`, `held_fader_position`; tests in `tests/test_center_hold.py`).
    - In Mixxx's additive crossfader mode (Ernest's `xFaderMode 0`), both decks play at full gain at center. The fader ramps to center, holds there, then ramps out.
    - The hold is clamped so the two ramps still total at least 16 beats (gentle faders).
  - **Candidate L-b** (`mix_plan.10-21-L-b.json`, sha 273fc2838ec9, `fixes1021/swv4b.py`) is L with #4 as a 64-beat blend from 384 to 448 with a 32-beat hold.
    - The remix stays at −13 dB right up to 286 s.
    - The two songs summed at full peak at about +4.5 dBFS offline (ignoring Mixxx gain), so watch the master clip light.
  - **L-b #4 overshot.** Ernest: "dial it back a little more so we respect the artist verses respectively".
    - Vocal map (`fixes1021/vocals.py`, REPET-SIM foreground energy per bar): the remix's lead and rap run to about beat 391, then only chant hooks every 16 beats. "I'm So Into You" is instrumental from its cue (16) to 47, has an ad-lib at 48–55, and its verse starts at 64.
    - **Candidate L-c** (`mix_plan.10-21-L-c.json`, sha 5684211422c2, `fixes1021/swv4c.py`): 48 beats from 400 to 448 with a 16-beat hold, so the remix is gone when Into You's verse starts. The dry run passes. Not heard yet.
  - L-c #4: "just slightly too long". **Candidate L-d** (`mix_plan.10-21-L-d.json`, sha 5d0d323be424, `fixes1021/swv4d.py`) keeps the same start (400) and the same 16-beat ramps, with the hold cut 16 → 12. That's 44 beats, 400 to 444. The dry run passes. Not heard yet.
  - **Ernest's audition of L-d, 2026-10-21:**
    - **#4 accepted** ("a 4 is good, accept"). It's locked in transitions.json (44 beats, fade at 400, cue 16, `center_hold_beats` 12) and recorded as a DJ note overlay on the remix.
    - **#5** "I'm So Into You" → "Be With You": the pairing is liked. "Blend just slight longer."
    - **#202, #203, #231, #233, #234 all rejected:** "pairing doesn't work … the energy or tempo in a subjective meaning (not BPM) isn't matching". The drum-feel numbers (`groove.py`) don't capture his sense of energy, so don't place songs by them alone.
  - **Candidate M** (`mix_plan.10-21-M.json`, sha 42a74d4c63e8, `fixes1021/buildM.py`) is live J with only the approved opening:
    - #4 from L-d, and #5 at 36 beats (one bar added at the end; same start, 320, and same alignment).
    - Sorry, Say I, Would You Mind and So Sexual are left out of vol-02. They stay in the library and in `playlist.json`.
    - 266 tracks, 800 events, dry run passes. 260 of 265 transitions are J's byte for byte. Of the 23 approved pairs, 22 are unchanged plus the newly locked #4.
    - Pairs no longer adjacent: SWV → Sorry (overruled by Ernest), Sorry → Say I (Sorry is out), and Babyface → D'Angelo (displaced by Smokey since J).
    - Waiting on Ernest's call on the four songs.
  - **Known gap:** the six J inserts' first seams (#82, #104, #152, #157, #211, #223) kept the neighbour's live fade (`trust_ride_beats`) with no count check.
- **LIVE 2026-10-20 08:08: candidate J** (rev e65f6e1d4b12) = I plus six songs Ernest added in #curate, hand-spliced with no Build. Ernest ran the install. 270 tracks; `run_mix.sh --dry-run` passes with 812 events.
  - Backup: `~/.openclaw/workspace/Data/claw-dj-backups/rnb-cooldown-mix-vol-02/mix_plan.2026-10-20_080805.before-10-20-J.json`.
  - Method (scratchpad `fixes1020/`):
    - `mini.py` composes [A, new, B] with A's live cue and fade anchor pinned (`trust_ride_beats`) and B's cue pinned;
    - `splice9.py` splices in the new cue, body and both blends, and re-fits B to keep its anchor.
  - Placements: #82–83 Ditch That...; #104–105 Micheal; #152–153 Walkin' on the Moon; #157–158 Falsetto; #211–212 Smokey "Cruisin'" before D'Angelo's (Ernest's request); #223–224 Ghetto.
  - Level fixes, measured with `fixes1020/levels.py`, all in whole bars:
    - fades start earlier: Smokey −48 grid beats (its album fade starts about 336 s), 112 Intro −32, Nasty Girl −16, Ditch That −16, Micheal −16;
    - cues start later: Paper Doll 64, Walkin' 32, Majid Jordan "You" 32 (its first 12 s are at −35 dB).
  - This replaces the approved Babyface → D'Angelo 64-beat pair; its override stays in transitions.json. Watch #104/#105 (Micheal's grid is unverified) and #211/#212 (Smokey's grid is double-time 168). Nothing has been heard yet.
  - Numbers from #82 on shift. Candidate H's EOTR → Keith Sweat → Violet re-pair would now be #39/#40/#94.
- **LIVE 2026-10-20 07:31: candidate I is now `brain/data/plans/rnb-cooldown-mix-vol-02/mix_plan.json`** (rev 3f41321b55c6). Ernest asked for it before auditioning, and ran the install himself, because Claude Code's auto mode blocked overwriting the live plan. `run_mix.sh --dry-run` passes with 794 events.
  - Backup: `~/.openclaw/workspace/Data/claw-dj-backups/rnb-cooldown-mix-vol-02/mix_plan.2026-10-20_073155.before-10-19-I.json`.
  - Fixes from the 2026-10-19 stream notes (scratchpad `fixes1017/splice8.py`):
    - **#1 Simply Red → Hey Lover:** Boyz II Men "Hey Lover" moved from #192 to be the bridge. The blend is unsynced, over Hey Lover's soft 32-beat intro.
    - **#2 Hey Lover → Shanice:** synced; both are in C minor, measured in phase.
    - **#3 Shanice → SWV "You're The One":** Shanice ride −1 grid beat (anchor 599). Her grid is double-time (187.88), and the snares were an 8th note apart.
    - **#4 SWV → SWV "I'm So Into You":** ride −2 (anchor 419); best lag 0 ms.
    - **#6 Sorry → Say I:** Sorry ride −16 (anchor 281). The blend now runs 168.6–187.8 s, before Sorry's own outro drops 8 dB. Say I is cued at beat 32 (19.569 s), after its quiet intro. There was never a cut.
    - **#192 112 "Stay with Me" → Joe "If I Was Your Man":** unsynced, over Joe's drumless intro.
  - **Transition numbers #2–#191 are one higher than before.** Candidate H's #38/#39/#91 re-pair was built on the old plan. If it's approved, it has to be re-spliced onto this one as #39/#40/#92.
  - DJ-note overlays record the reasons (Sorry's outro, Say I's intro, Shanice's double-time grid, Hey Lover's intro). The journal action is `ear_fixes_2026-10-19`. There are no approvals or locks yet: Ernest auditions `a 1; a 2; a 3; a 4; a 6; a 192`.
- #202 echo-out rejected.

**Candidate C:** `~/.openclaw/workspace/Data/claw-dj-candidates/rnb-cooldown-mix-vol-02/mix_plan.10-17-C.json`, built by scratchpad `fixes1017/splice2.py` from A.
- Re-pairs:
  - "Sorry" now sits between SWV "I'm So Into You" (#5, +126 ms measured) and Christina Milian "Say I" (#6, unclear read, no nudge).
  - Turn My Back → Bee Gees "How Deep Is Your Love" (#202, +6 ms).
  - Baby now sits between Majid Jordan "Small Talk" (#217, Small Talk −1 beat) and "Pacifico" (#218, Baby +1 beat). Both are now 0 ms in every band.
  - R. Kelly → Jealous (#220, −250 ms nudge).
  - 112 "Someone to Hold" → Babyface "Two Occasions [Live]" (#207, unsynced ballad blend over Babyface's drumless intro).
  - Babyface → Cruisin' (#208, 0 ms).
  - "Dip It Low" → Blaque (#133, double-time grid, unverified).
- #35 is back to its pre-10-15 32-beat blend as a placeholder ("likely poor fit"; still needs a re-pair).
- 254 of 264 transitions are unchanged and the locked pairs are intact.
- Approved numbers in C: #83, #135–138, #144, #149, #212, #213, #215.
- Tests: full suite 659 with only the 4 known failures.
- None of C has been heard yet.

## Resume a long mix: `run_mix.sh --start-at N` (2026-10-17, commit 3e4d2ea)

- `./scripts/run_mix.sh --start-at N` (also `hands.run_mix_plan --start-at N`) resumes at transition N, using the audition tool's numbering. N's outgoing song plays from its cue on its usual deck, the other deck gets what the full mix would have loaded there, and the rest of the plan runs unchanged.
- That song's ride gets the beats of its skipped incoming blend added back, so it exits on its planned beat. A planned skip handoff is adjusted the same way, and a bridge tempo (`incoming_bpm_target`) is applied at start.
- Dry-run checked on vol-02 at #86 (Prince held at 106.51), #152 and #255 (the song loaded during a skip handoff). It refuses explicit performances.
- The same commit includes `incoming_nudge_ms` (see the 2026-10-15 ear-fix section).

## Two "Betcha By Golly, Wow" versions inserted into vol-02 without a rebuild (2026-10-16)

- Ernest added 2 songs to `rnb-cooldown-mix-vol-02` (the other 7 he listed were already in the plan). He chose to insert them into the existing plan, not to press Build, because Build overwrites `mix_plan.json` without archiving and would drop the 2026-10-15 ear fixes and the approved transitions.
- New order: Gino Vannelli "I Just Wanna Stop" → The Stylistics "Betcha By Golly, Wow" → Prince "Betcha By Golly Wow" (Emancipation) → "Her (Majid Jordan Edit)". These are #98–#100. Every later transition number is +2: the approved #133–136, #142 and #147 are now #135–138, #144 and #149; the liked Flawless → Oh Sheila is #151.
- The new events came from `compose_mix_plan` on just those four songs, with the `mix-to-listen` profile, 85 s, and Gino's and Her's cues pinned. Gino's fade start (beat 469) is the same as before. Her plays 259 → 267 beats because her entry is now 24 beats, so her fade start (beat 292) is unchanged.
- Stylistics → Prince and Prince → Her are `key_adjusted_blend` (±1 semitone only during the overlap).
- Verified: 260 of 263 old transitions are byte-identical, including every approved, fixed and liked one. The live plan validates, and `scripts/run_mix.sh --dry-run` gives 266 tracks, 800 events, exit 0. Journal action `insert_tracks`.
- Backup: `~/.openclaw/workspace/Data/claw-dj-backups/rnb-cooldown-mix-vol-02/mix_plan.2026-10-16_080843.before-betcha-insert.json`. Not auditioned yet.
- The plan reports "stale" in the editor (it already did before this edit). Do NOT press Build on vol-02 unless Ernest accepts losing the hand edits.
- Not a bug (checked 2026-10-17): "The Suite Theme" → "…Til The Cops Come Knockin'" says from_deck 1 because Suite Theme does a planned skip_handoff (deck 2 → a second copy on deck 1 at 360 s → 725 s; Til The Cops then loads on deck 2).
- The #151 (old #149) 48-beat Flawless → Oh Sheila candidate was rebuilt on top of the new plan; it is still only a candidate, not live: `~/.openclaw/workspace/Data/claw-dj-candidates/rnb-cooldown-mix-vol-02/mix_plan.149-longer-blend.json`.

## Named pitch-play experiment prepared (2026-10-16)

Ernest created/switched `experiment-play-cues-like-notes-01`, selected Alicia
Keys (Diary studio album) and Beyoncé Upgrade U (B Day deluxe), and explicitly
authorized edits to this experimental plan. Selection preserved; scoped source/
destination/transition prose saved through revision-checked plan CLI, not globals.
`brain/data/plans/experiment-play-cues-like-notes-01/authoring/play_cues_like_notes.py`
resolves those selected recordings and delegates to the existing first-scope
pitch wrapper. `--mode repeats|steps`, dry by default, explicit `--live`; README
beside it has exact commands. Source cue 0–2s remains an unverified technical
candidate; note clock 85, native recording rate unchanged. No Beyoncé playback
or finished transition. Five synthetic wrapper cases and both real-source dry
runs pass, no connection/audio. GUI stale is `missing_mix_plan`; generic Build
still does not compile pitch notes. Do not mislabel a generic build as the
experiment. No live run initiated. Next: Ernest runs repeats then steps, tunes
cue, reports sound; integrate only after the musical phrase is reviewed.

## Pitch-play first scope approved + executable (2026-10-15)

Ernest: “approve first scope I approve”. `python -m hands.pitch_play` now offers
connection-free dry-run and explicit `--live`, original indexed source/time cue,
current hard-note/hash checks, empty reserved deck/all decks stopped/AutoDJ off,
native source guard, absolute semitone notes and eject/restore lifecycle.
Rust `pitch_play.rs` schedules with absolute monotonic deadlines and aborts late
attacks. No saved hotcue edits, renders, tags, Mixxx rebuild or generic-plan changes.
Release CLI built. **No real playback/audio capture/listening test run.**
Usage, exact Alicia studio source path, limitations and evidence:
`docs/PITCH_PLAY_EXPERIMENT.md`. 18 new Python + 8 Rust unit + 3 Rust CLI tests
pass. Existing selected Python suites: 46 pass; Rust workspace: 46 pass; format,
Clippy -D warnings, prompt structural checks and diff checks pass. Broader existing
performance suites: 29/31 pass, errors in stale plan fixture (`selection`) and
FFmpeg missing soxr (not changed). Real-source dry-run succeeds.
PDD apply captured durable intent then timed out in architecture processing;
scoped prompt/architecture/story/code/tests maintained directly. No generated
contract or semantic certification claimed. Next: human-run live cue audition,
then known-tone capture before claiming audible/reference success.

## Pitch-play reference intake (2026-10-15)

Numark / @dj_ktime TikTok 7671346273600998686 archived outside Git in
`Data/Public/Videos/TikTok/` with descriptive MP4 name, caption, lossless audio
stream extraction, decoded WAV, exact timestamped frames, contact sheets and
local `index.html` viewer. Hash/packet checks and full media decodes pass.
See `docs/PITCH_PLAY_RESEARCH.md` and proposed epic `docs/requirements/pitch-play.md`.
Mixxx source already includes Roland DJ-505 pitch play (pitch_adjust + hotcue);
no DSP rewrite/rebuild indicated for the MVP. Exact note score, bar count and
original-source cue remain unverified. No live controls or product code changed.
DJ tags/shoutouts are excluded from imitation/parsing intent; originals preserved.
PDD intent planned locally (`pitch-play-original-user-request-2026-10-15-49f842d4`);
apply/story/contract/regression implementation waits for meaning-level approval
of the bounded monophonic original-source experiment. Existing loop story unchanged.

## Ear fixes to rnb-cooldown-mix-vol-02 + millisecond nudge (2026-10-15)

From Ernest's live notes (`docs/transition-log-2026-10-15.md`). Hand edits to `mix_plan.json` (a rebuild would discard them); backup in `~/.openclaw/workspace/Data/claw-dj-backups/rnb-cooldown-mix-vol-02/`; journal action `ear_fixes`. Approved transitions #82, #133-136, #142, #147 unchanged.
- #24 Feenin' -> Highway: fade 2 grid beats later (592 -> 594). #25 Highway -> Keith Sweat: Keith cue 16 -> 18 (his first kick), his ride -2. #49 4 Seasons -> Whatever U Want: 441 -> 442. #62 How Soon -> Player: 333 -> 332.
- #85 Night Fever -> Prince: Prince's intro plays ~117.15 BPM on a 114.5 grid; `incoming_bpm_target` 106.51 + `incoming_nudge_ms` 100.
- #35 A Place Like This -> More & More: echo-out exit on Majid's breakdown, More & More cue 0 -> 2 (its count 1), its ride +26.
- Shared cause of the "off by 1 count" notes: half-time grooves on double-tempo grids (one snare per 4 grid beats) on BOTH songs. The odd/even snare test cannot tell kick from snare there, and the 2x double-time check does not fire. Build fix (snare position in the bar, not parity) is NOT done yet.
- Runner: new transition field `incoming_nudge_ms` (`nudge_incoming`, ±250 ms, quantize off for the seek), applied after sync / snare_align. 2 tests in `tests/test_mix_runner.py`.
- DJ notes written (library prose, no directives): Love U 4 Life -> 112 Intro approved; fixes 24/25/49/62 recorded as "not yet heard by ear".
- None of these fixes has been auditioned yet.

## Double-time grids: blends land on the real beats (2026-10-15)

Ernest, live: Shanice "I Love Your Smile" -> SWV "You're The One" came in "off by 1 count".
- Cause: Mixxx grids Shanice at 187.88 BPM, twice her tempo, and her grid beat 0 is an off-beat "and". Build's odd/even snare test then compares on-beats with off-beats, called the blend "matched", and started SWV on grid beat 600, an off-beat.
- Scale: 23 of 262 blends in rnb-cooldown-mix-vol-02 pair a double-time grid with a normal one. A read-only re-measure: 13 of the 14 clearly readable ones were off (9 an eighth note off, 4 snare on kick), 9 unreadable.
- Fix (`brain/onset_analysis.py`, `brain/build_mix_plan.py`):
  - `measure_real_beats` reads the double-time song at half tempo from grid beat 0 and from grid beat 1; the real beats are where kick and snare alternate strongly (Shanice: 0.95 vs 0.13). Cached in the new `real_beat_windows` table.
  - `double_time_shifts` starts the blend on a real beat with the snares together: outgoing double-time shifts the ride (Shanice -> SWV: anchor 600 -> 601); incoming double-time moves its cue one grid beat (never a `trust_cue_seconds` cue).
  - Unclear or missing reads say `unverified`, not `matched`. No `snare_align` on these pairs. Each records `backbeat.double_time`.
- Prompt 12c, story criterion 7, `tests/test_double_time_grid.py` (9).
- Next: rebuild vol-02 to apply it (the current plan file predates the fix), then listen to the 23 mixed-grid blends. A longer-term fix is correcting those 25 grids in Mixxx (halve, and move beat 0 onto a real beat).

## Live transition audition in Mixxx; render preview deprecated (2026-10-14)

Ernest: "I'd rather have Live in Mixxx and see about 'sunsetting' the render
method ... skip forward or backward transitions so we could edit and audit."

- `hands/audition_transition.py` plays ONE transition of the built
  `mix_plan.json` live in Mixxx: the outgoing song from a lead-in (default 8
  bars) before its planned fade start, the real transition, a short tail of
  the incoming song (default 16 bars), then both decks stop. The lead-in is
  placed from the plan's `phase_anchor` (`planned_anchor_beat_index` on the
  outgoing grid already counts the previous fade, skips and backbeat nudges);
  the incoming song is cued from the plan's own load/preload event; the
  outgoing deck gets the tempo/pitch the runner would be holding (play_bpm
  hold, keep_blend_tempo, settle target, start bpm_target). Then
  `hands.run_mix_plan._run_events` runs start -> play_body -> transition ->
  finale -> stop_all, so sync/beatsync_phase, `snare_align`, EQ/fader curves
  and the runtime bar guard are the full mix's own code, not a copy.
- CLI: `uv run python -m hands.audition_transition --plan <slug> --list`,
  `--transition N [--lead-bars 8] [--tail-bars 16] [--dry-run] [--take-over]`.
  Dry runs never connect to Mixxx. Ctrl-C stops both decks and resets EQ/filter.
- GUI: Arrange (`http://127.0.0.1:8787/#arrange`) — each transition has
  "Audition in Mixxx"; the audition bar shows which transition is playing
  (number of total, lead-in / transition / tail) with Previous, Replay, Next
  and Stop. Nothing plays until a button is pressed. Every press reads the
  built plan fresh, so edit -> rebuild (2 · Create the mix) -> Replay hears
  the change; the bar says so after a transition edit and while the plan has
  unbuilt edits. Runs in a child process (`AuditionSession`) so Stop always
  works; stepping stops the previous audition first.
- Refusals: a full mix run (GUI thread or a `hands.run_mix_plan` process) or
  another audition is active; any Mixxx deck already playing (the GUI offers
  "Take over the decks"); performance plans (`execution_mode`).
- Approximate, flagged in the output: transitions right after a
  vocal-over-bed layer (no ride of their own), after a same-song handoff, and
  artifacts without `phase_anchor`. The real Mixxx state before the lead-in
  (sync-leader, exact live rate after a settle glide, beatgrid drift) is
  re-created from the plan, not captured from a real run.
- `brain/preview_transitions.py` is DEPRECATED (docstring + runtime notice):
  it ignores previous-fade beats, skips, the +1 anchor, `snare_align` and grid
  alignment. Not deleted: remove it after Ernest confirms the live audition.
- PDD: story
  `user_stories/story__when_i_audit_a_mix_i_audition_one_transition_live_in_mixxx_and_step_between_them.md`,
  prompt `prompts/hands/audition_transition_Python.prompt` (new architecture
  entry), `arrange_JavaScript.prompt` and `plan_client_JavaScript.prompt`
  updated by hand (local `pdd` generation was failing).
- Verification: `tests/test_audition_transition.py` (fake Mixxx only) covers
  lead-in seek math, incoming cue, snare_align + phase_anchor through the real
  `_run_events`, play_bpm hold carry-over, skip/entry clamps, vocal-layer
  chain, prev/next bounds, refusals, dry-run/CLI, the child-process session
  and the Arrange controls (node). No live Mixxx playback was run.
  Not yet heard by Ernest; nothing committed.

## Model answer limit raised to 15 minutes (2026-10-14)

- `brain.llm_providers.ask` now waits up to 900 s (was 600 s) for every
  provider. The 257-song review took ~8.5 min, too close to the old limit for
  bigger sets. A timeout still falls back to the optimizer order with
  "review skipped" in the order notes.

## Backbeat measured at each blend window (2026-10-13)

Ernest: backbeat matching is "near perfect", with at most one or two misses
out of hundreds of transitions — could Build find those?

- The song-wide snare read comes from a song's first minutes; Mix to listen
  blends out late, where an extra half-bar or live-drum drift can put the
  snare on the other beats. Build now measures the drum-only snare parity of
  each actual blend window (outgoing: 16 beats before the fade start;
  incoming: from its cue; 64 beats each) and aligns on it when confidence
  ≥ 0.25 (`BLEND_WINDOW_GATE`); otherwise the song-wide read stands.
  `trust_ride_beats` blends are left alone.
- `compose_mix_plan` builds once silently to learn the windows, measures the
  uncached ones in parallel at low priority (`BlendWindowReader`), then builds
  with them. Reads are cached in the library index table
  `beat_phase_windows` and reused while the song's grid is unchanged.
  Each blend records `backbeat.blend_window`; the reason gains
  "(blend-window read)" when a window read flipped or upgraded a side.
- Test build of `rnb-cooldown-mix-vol-02` (optimizer only, same order):
  216 snare-matched (was 208), 39 bar count only (was 47); first build
  +~2.7 min for 508 windows, near zero after. Flipped and corrected: #4 New
  Edition "If It Isn't Love" → Cassie (the clearest case), #87 Jagged Edge
  "Heartbreak" → Aaliyah, plus #91, #116, #160. Listen-check #4 and #87.

## Build review sees the locked pairs (2026-10-13)

- The review's mix sheet now carries a `locked` list, by song id: required
  opener/closer, keep-together pairs (and their order), placements ("first
  half"), and mashup payoffs (a remix that teases a hit followed directly by
  the original). `locked_rules` in `brain/mix_llm_refine.py` computes it
  before the model call; `brain/llm_prompts/build_review.md` tells the model
  to check every line and move a locked pair together.
- Why: on the 257-song `rnb-cooldown-mix-vol-02`, Claude's review was rejected
  for breaking the Best Of Me remix → original payoff it could not see. With
  the list shown: "claude-cli review accepted (blend 0.80 → 0.80)", the lock
  held, and Claude broke up long same-artist runs (six Joe songs, three
  Jodeci, Sade blocks). It took ~8.5 min (prompt ~220k characters).

## Pop-ups over the stream and videos (Opus 5.5, 2026-10-12, branch `feat/popups-facts-and-commentary`)

- VH1 Pop-Up Video style cards: agent music facts plus Ernest's commentary, marked EY.
  - Story: `user_stories/story__while_the_mix_plays_pop_ups_show_music_facts_and_my_commentary.md`.
  - Intent recorded. PDD apply's architecture step needed an `ANTHROPIC_API_KEY` that isn't set, so the prompts, tests and code were hand-authored.
- Code:
  - `brain/popups.py`: cards, relevance, cadence, progressions, cue-sheet timelines, drawtext.
  - `hands/popup_overlay.py`: an OBS browser source at `/overlay`. It finds the song from Mixxx read-only: audible deck, exact file duration, `file_bpm` tiebreak.
- Native OBS mode (`hands/popup_obs.py`, recommended): drives text sources you create once (`claw-dj pop-up`, optional `claw-dj pop-up EY` and `claw-dj pop-up bubble`) via the OBS control.
  - Auto mode, plus manual next/back/show/hide/pause/resume from the CLI or a control page on :8766.
  - `dry-run` previews in the terminal.
- Tests: `tests/test_popups.py`, `tests/test_popup_overlay.py`, `tests/test_popup_obs.py` (40). Run: `uv run python -m hands.popup_overlay`; how-to in `docs/POPUPS.md`.
- Content:
  - `brain/popup_facts.json`: 63 starter facts, all `verified: false`.
  - `commentary/ernest-yeung/`: author.json and a template. No EY cards show until Ernest writes there.
- Next:
  - Ernest reviews the facts and writes commentary.
  - Run on the Mac mini and check identification against the live Mixxx: durations there are probed from the mounted drive.
  - Optional: add the browser source via `hands/obs_cli.py`.

## Sleep stall during a long set (2026-10-11)

macOS slept mid-set and froze Mixxx's main thread during a deck load, so the runner timed out (`[Channel2],track_loaded not ready within 30.0s`).
- Run long sets under `caffeinate -dimsu`.
- Resume plan: `brain/data/plans/chill-afternoon-rnb-vol-01/mix_plan_resume_lately.json`.

## Harness-neutral OBS integration (2026-10-11)

- Python library `hands/obs_control.py` and JSON CLI `hands/obs_cli.py`, installed
  as `.venv/bin/claw-obs`; optional `obs` extra uses websocket-client. No MCP.
  Localhost OBS WebSocket v5 authentication, strict action/schema validation,
  deadlines, request IDs, sanitized failures and no mutation retries.
- Read scene/input inventories, scene items, audio mute/volume and output/stats;
  screenshot-to-new-file; explicit scene/source/audio/text/color/studio controls.
  Stream/record start and stop need both write and output permission declarations.
  No raw RPC, service settings, Twitch tokens or stream-key access.
- User approved Python + JSON CLI, explicitly gated outputs. Hidden local
  password setup creates a private new file outside source; no saved OBS
  credentials were read and no real scene/output/Mixxx state was mutated.
- Verification: 31 OBS tests pass, including synthetic real-WebSocket protocol
  fixtures; existing 6 Mixxx-control-port and 22 live-toolkit tests also pass.
  The isolated DJ-workflow runner passes 286 tests against temporary data and
  fake runtime fixtures, without playing the personal collection.
  Both new prompt contracts pass strict checks; syntax and git diff checks pass.
  Pre-commit review fixes isolate synthetic CLI credentials and enforce the
  shared deadline inside TCP/HTTP-upgrade and fragmented-frame socket I/O.
  Slow-trickle handshake/frame regressions and reused-client checks pass.
  Installed capabilities/help execute. The user enabled authenticated WebSocket
  control on 4455 and saved the password through the hidden local prompt.
  Real version/status/scenes/inputs now all succeed: OBS 32.2.2, obs-websocket
  5.7.4, RPC 1; stream and recording inactive, one scene named Scene, no inputs.
  No Twitch broadcast or real mutation was tested. OBS's native saved credentials
  and Twitch tokens remain untouched; only the user-provisioned private helper
  password is used in-process.
- Exact intent persisted by PDD. Its architecture step stalled and inferred
  Rust instead of approved Python; stopped before generated changes. Bounded
  prompts/manifest maintained directly; no automatic generation or semantic
  certification claimed. Guide: `docs/OBS_AGENT_CONTROL.md`; accepted meaning:
  `docs/intents/OBS_CONTROL_APPROVAL.md`. No commit/push.

## Startup mix-duration estimate (2026-10-08)

`./scripts/run_mix.sh` now prints estimated total mix play time before live or
dry-run execution, rounded to minutes (hours for longer sets). The estimate
counts planned rides and blends at their planned tempos, or the last clip end
for native simultaneous performance timelines. It always describes the full
plan, including with `--max-events`. Pure JSON calculation; no playback or plan
mutation. Source: `hands/mix_duration.py`; tests: `tests/test_mix_duration.py`.
Intent: `docs/requirements/requests/2026-10-08-mix-duration-estimate.md`.
Verification: 61 existing runner tests and eight new estimate/shell tests pass;
shell syntax and diff checks pass. The Smooth R&B plan's real shell dry-run
prints about 1 hr 7 min and completes 47 events without a Mixxx connection.
Branch: `feat/mix-duration-estimate`.

## One-shot first pass and agent refinement (2026-10-06)

- Added independent casual/experienced-DJ stories and docs/MIX_WORKFLOW.md.
  Direction remains optional: all eight providers review two-or-more-song sets
  with blank direction, using the effective feel and untruncated DJ notes.
  A retained order is valid; errors/unsafe proposals retain optimized ordering.
- Model choreography is limited to DJ showcase, matching the UI and existing
  contract; Club set and Mix to listen retain ordinary profile planning.
- CLI Build accepts --provider, --brief and optional --base-rev. A stale base
  revision stops before model calls or artifact writes. Legacy callers retain
  optimizer-only defaults. Existing authored-performance protections remain.
- Mix panel explains blank direction and includes optional agent-refinement
  guidance. Existing measured advanced recipes are still consumed automatically;
  automatic creation/approval of arbitrary recording evidence is future work.
- Verification: 281 focused tests pass with local socket access (no skips),
  synthetic desktop/mobile browser flows pass including blank-direction payload,
  and four affected prompt contracts pass strict checks. No real mix was built
  or played. PDD saved exact authorization but its local architecture inference
  failed; prompts/manifest updated directly, no semantic certification claim.
  Implemented on feat/shared-dj-brain-providers. Idle editor restarted
  as PID 34519 on 8787/control 9995; same active plan remains ready/non-stale.

## Advanced generic builder, completed measured-set stages (2026-10-06)

- Stage one 6738000 / advanced-builder-stage1-v1: same-song handoffs/re-entry and
  approved short-intro extension. Stage two addbb34 / advanced-builder-stage2-v1:
  measured sample/source unison and turntable-style rate/pitch restoration.
- Stage three adds one continuous instrumental bed beneath one/consecutive full
  mixes. Independent source/hash/current effective notes, exact measured loop,
  whole-body phase/pitch coverage and calibrated complementary EQ are required.
  Uses the existing native source runner's deck allocation, source preflight,
  drift/stop monitor and cleanup. Explicit styles/formats/overrides remain on
  the conventional route. No provider/model can invent approval or evidence.
- This is opt-in measured-set mode via ignored plan-local advanced_mix.json:
  every foreground needs compatible evidence for a common clock. Missing or
  conflicting recipes retain the ordinary plan with a reason. Generic-generated
  performances can rebuild; authored performances remain protected. UI shows
  measured techniques or decline reasons. No private recipe/plan was created.
- Verification: 36 advanced checks, 23 existing Python performance checks and
  12 Rust performance checks pass. Final focused suite: 264 tests; synthetic
  desktop/mobile browser flows pass, including technique/decline display and
  HTML escaping. Manually edited generated timelines remain protected from
  generic rebuild, even after recompilation. The FFmpeg missing-soxr decoder test is
  excluded from the performance subset, not removed or weakened. No new mix
  has been heard or real playback started. Prompt contracts pass strict checks;
  PDD architecture inference failed on local sandbox access, so prompt/manifest
  updates are maintained manually and no semantic certification is claimed.
- H model catalog checked 2026-10-06: .env.example recommends funded flagship
  holo4-27b; faster Holo4 is holo4-35b-a3b. Runtime key-only default stays free-tier
  holo3-1-35b-a3b. .env remains ignored and unchanged.
- Restarted only the idle editor with all stages loaded at 127.0.0.1:8787,
  control port 9995. Existing plan remains ready/non-stale; no build, Apply or
  playback was performed on personal data. Reload the browser to see the update.

## Advanced generic builder, stage two (2026-10-06)

Stage one committed as 6738000 and tagged advanced-builder-stage1-v1 after
243 focused tests and browser checks. Stage two adds approved measured adjacent
sample/source unison: exact bar entry, whole-overlap phase/pitch evidence,
original-source bar repetition, and bounded turntable-style rate restoration.
No lineage/model-only authorization or guessed tuning. Source limits apply to
every repeat. Twenty advanced compiler checks pass; no live audio audition yet.

## Advanced generic builder, stage one (2026-10-06)

Shared-provider commit 87aea34 and tag shared-dj-brain-providers-v1 are pushed
to origin. Master remains e589b06, published with annotated checkpoint tag
master-before-advanced-builder-2026-10-06; no merge. H's current flagship
holo4-27b is documented in .env.example; key-only defaults remain free-tier.

Generic Build now optionally reads a local approved advanced_mix.json after
normal notes/order/overrides. Every foreground must have hashed measured data
for one common clock. Stage one compiles same-song skips/re-entries and short
intro extensions through the established native source runner; invalid evidence
retains the ordinary events with a reason. Authored plans remain protected;
generic-generated ones can rebuild. Recipe edits participate in staleness.
See docs/ADVANCED_GENERIC_BUILDER.md and tests/test_advanced_mix.py. No private
plan or live playback was changed. PDD intake recorded the request, but its local
architecture inference failed; targeted source contracts are maintained manually.

## Shared DJ brain providers and mix-panel redesign (2026-10-06)

- Branch `feat/shared-dj-brain-providers`, based on master `e589b06` so the
  latest gentle-fader/source-boundary/performance safeguards remain present.
  No commit, push or merge. Seven pre-existing untracked notes are preserved.
- Curate and DJ-note previews now use `brain.llm_providers`. Removed the
  NemoClaw/generic/H managed-agent helpers and obsolete sandbox tests; the
  legacy order-engine aliases still fall back to the optimizer as before.
- Added `hcompany-api`: ignored `.env` HAI_API_KEY; optional
  CLAWDJ_HCOMPANY_MODEL; default `holo3-1-35b-a3b` for documented free-tier
  access. Research: `docs/H_COMPANY_MODELS_API.md`. Key is not configured here;
  no live H completion was tested. Local llama-server synthetic curation passed.
- Create the mix: feel cards, one model selector, multiline brief, primary
  Build action, readiness and musical safeguards. Note previews use that same
  selection; experimental formats and note actions live under Advanced.
  Provider refresh notices added/removed keys and a newly started local server;
  preferences and selected feel survive idle polling. Missing BPM now stops
  Build with an Analyze & enrich instruction instead of dropping tracks.
- Check: `.venv/bin/python tests/run_dj_workflow_checks.py` — 228 tests pass
  against temporary library data (localhost fixtures require socket access).
  `NODE_PATH=<temporary-playwright-install>/node_modules node
  tests/browser/dj_brain_workflow.cjs` — synthetic desktop/mobile Chrome checks
  pass; no real plan writes or live playback. Three prompt contracts pass strict
  checks. Extended performance tests: 23 pass, one unrelated decoder test fails
  because installed FFmpeg lacks `soxr`; no renderer changes made.
- PDD recorded exact intent event `shared-dj-brain-providers-and-streamlined-mix-bu-59a37e5d`;
  its architecture inference failed on sandboxed localhost access, with no
  provider fallback. Prompts, workflow story and manifests were updated by
  hand and deterministically checked; no automatic regeneration/semantic
  certification is claimed. Planner inferred `cpp` from "llama.cpp"; the
  current Product Intent correctly specifies Python/JavaScript.
- Advanced-technique recommendation only: promote proven same-song skip/re-entry
  handoffs and short-intro extension first, then measured source/sample unison;
  sustained third-deck support needs allocation/monitoring work. Not implemented
  by this UI/provider change. Authored performance plans retain their existing
  generic-Build protection. No new mix has been built or audibly validated.
- Restarted only the idle editor on 127.0.0.1:8787, preserving Mixxx control
  port 9995 and the ready existing plan. Live read-only Chrome checks see eight
  Curate providers, nine mix options including optimizer-only, no duplicate
  note selector and no page errors. H remains unavailable until configured.

## Gentle faders enforced in code (Opus 5.5, 2026-10-03, branch `feat/gentle-fader-enforcement`)

Ernest: agents move the channel faders "TOO FAST ... STOP doing that". The rule
was only in AGENTS.md; now the code refuses it
(`user_stories/story__blend_with_gentle_faders_never_fast.md`):
- `shared/gentle_faders.py`: `GENTLE_BLEND_BEATS = 16`, the exempt cut/exit
  techniques and moves, `is_gentle_blend`, `gentle_beats`.
- `hands/live_kit.py`: `Live.automate` raises when a channel fader sweeps faster
  than full travel per 16 counts (S-curve measured at its steepest); `fast=True`
  for juggles, cuts and same-song handoffs only. `eq_split_crossover` keeps the
  outgoing fader falling over 16+ even on a short riff cross; `fade_out` refuses
  short fades.
- `hands/run_mix_plan.py`: refuses a plan with a blend under 16 counts before
  anything plays; `perform_transition` refuses one too; the crossfader and the
  vocal-over-bed fades are linear.
- `brain/build_mix_plan.py`: a "quick" brief (scale 0.75/0.5) and per-pair
  overrides no longer push a blend below 16.
- Old plans with short blends are refused: rebuild them.
- The Mo Money authoring script (`mix_reprise_first_full.py`) runs clean against a
  fake Mixxx. Its approved unison entry is marked `fast=True` with the reason;
  Older working copies (`mix_v2.py`, `creative_mo_money_ross.py`, `audition_ross_hook.py`,
  `experiment_ross_reprise_to_intro.py`) were deleted 2026-10-04 at Ernest's request: the
  one total mix is `mix_reprise_first_full.py`.

## Live toolkit and runner fixes (Opus 5.5, 2026-10-03, branch `feat/live-toolkit-and-fixes`)

- **`hands/live_kit.py`** (prompt `prompts/hands/live_kit_Python.prompt`, tests
  `tests/test_live_kit.py`): the approved live moves as one toolkit:
  - library lookup by artist/title with a copy hint;
  - grid math; a session that refuses playing decks, sets a clean slate and
    restores everything;
  - eased automation and fader-style cuts;
  - `same_song_handoff` (Diddy skip, reprise -> intro);
  - `eq_split_crossover` (riff on two decks);
  - `exact_loop` (native or fractional loop points);
  - `play_bar_pattern`; a recording context.
  `docs/live_experiments/reprise_to_intro.py` now uses it.
- **Runner:**
  - EQ unity is **1.0** (`EQ_UNITY`, verified with Mixxx's `_set_default`).
    The old 0.5 "reset" was about -6 dB on every band, so normal mixes now play
    about 6 dB louder at Mixxx's own unity.
  - Ctrl-C now reopens filters and resets EQ (`neutralize_deck_effects`).
- **Tests:** `tests/test_enrich_set.py` no longer overwrites the real
  `phrase_analysis.json` / `chroma_similarity.json`.
- **Next:** teach the plan builder/runner `same_song_handoff`, loop-then-drop,
  and the third-deck instrumental bridge (stories:
  `story__skip_a_section_by_handing_off_to_the_same_song_on_another_deck.md`,
  `story__loop_one_bar_live_then_blend_or_drop_into_the_next_song.md`). Port
  the Mo Money authoring script onto the toolkit.

## Mo Money segment, Diana Ross notes, live mini-experiments (Opus 5.5, 2026-10-02)

- **Live mini-experiments** are the way to try one piece of a mix: a flagged
  script that drives Mixxx live, run by Ernest in his own terminal. How-to and
  checklist: `docs/LIVE_MINI_EXPERIMENTS.md`; patterns in `docs/live_experiments/`.
  Story: `user_stories/story__live_mini_experiments_on_a_section_of_a_mix.md`.
- **Kept:** *I'm Coming Out* reprise first. Start at 2:55 (grid beat 318),
  hand off at beat 368 to the 0:00 intro on deck 2 with a 4-beat blend, then
  play the song with the trumpet solo (148.737 → 175.098 s) skipped:
  `uv run python docs/live_experiments/reprise_to_intro.py`.
  The plan builder cannot schedule a same-song second-deck re-entry yet.
- **Library DJ notes (every mix), required timings:**
  - *I'm Coming Out* (The No. 1's): intro 0:00–0:43 instrumental, first
    chorus 0:43–1:01, trumpet solo 2:29–2:54 (optional skip), reprise 2:55,
    fade from ~3:45, end 3:56.
  - *Mo Money Mo Problems*, album (Life After Death CD1): mandatory skip of
    Diddy's verse, 58.681 → 116.165 s.
  - *Mo Money Mo Problems*, Radio Mix: mandatory skip of Diddy's verse,
    69.416 → 124.612 s.
  - Both Mo Money versions land before Biggie's "uh, uh". Verified to sound
    fine at 109.25 BPM.
- **`pitch_adjust_semitones=<signed n>`** DJ note holds a fractional pitch for a
  whole track (keylock on); Ariana is +0.6 in the Mo Money segment plan.
- **Gaps:** running the unittest suite overwrites `brain/data/phrase_analysis.json`
  (`tests/test_enrich_set.py`); regenerate it from the `phrases` table. An
  interrupted mix can leave a deck's filter closed. `reset_instrument` sets EQ
  to 0.5, while Mixxx unity is 1.0 (unverified level impact).

## Same-beat measurement tools and EQ controls (Opus 5.5, 2026-09-27)

Any harness can now measure, author and verify a one-beat continuous mix from
the repo: `brain/performance_measure.py` (fit, pitch, lags, vocals, hooks,
align, verify; evidence refused inside the checkout), `brain/performance_author.py`
(`Grid`: pattern points, aligned starts, clips, loop, bed), guide
`docs/SAME_BEAT_CONTINUOUS_MIX.md`. The reference tempo is found independently
(sharpest pattern fold), and pattern zeros are sub-bin interpolated. On the nine
Who Shot Ya sources the repo tools reproduce the Opus 5.5 findings (all within
±2 cents after rate, lag 0 beats beats ±1 for all eight vocal records, album and
Club Mix the same vocal take at 0 ms, Ja Rule's hook not). Re-verifying the
recorded Opus pass 2 render: every clip locks at 0 beats, all within a 4.4 ms spread.

Format additions, all optional and backward compatible (Python validator,
Rust executor and offline export share one EQ curve, `shared.performance.clip_eq`):
per-clip `eq_automation` ({at, scale:[low, mid, high]}, eased), bed `support.mid_gain`,
and pulses as `{at, gain, width_seconds}`. Offline export now applies a 3-band
EQ (246 Hz / 2484 Hz) from that curve instead of the old 145 Hz low subtraction,
and a support bed switches to its loop at takeover like the live runner.
Release executor rebuilt. Tests: 24 performance, 7 new measure/author, 34 Rust;
full Python suite 366 with one pre-existing failure (`test_collection`
`test_index_predating_data_dir_migrates_and_re_registers`, fails on clean HEAD too).
Not changed: live deck-to-deck timing (start-only correction, 80 ms stop); a
drift-correcting runner needs a live Mixxx test.

## Grok 4.7 Who Shot Ya pass 2 (2026-09-21)

Ernest liked pass 1: the backbeats lined up. Pass 2 keeps every clip through
Ja Rule and the Jim Jones entry where it was. Two additions, both after that:

- Jim Jones → K-Dot, mix 13:34.043–13:44.514: the instrumental is a third
  deck for those 16 beats, bass up, its mid and treble down. Jim and K-Dot
  stay full-range.
- Club Mix still begins at mix 18:14.352, now from source **0:35.485** instead
  of 0:00, so the 8-beat blend finishes about 2.5 seconds before Biggie's
  first verse at 0:43. The instrumental fades in 8 beats earlier and stays
  under Jadakiss and then Club Mix through the end (21:23.508), carrying the
  bass. Club Mix's own bass is at 50%. The skit seek stays, with that bed
  covering it. Global note: `observed_first_verse_start_seconds=43`.

Duration is now 1283.508s, 63 events. Not listened to yet. Same run command.

## Live deck log names the song and the EQ (2026-09-21)

`live_source_tracks` playback now prints, at each deck start, the song, the
channel-fader move, the Mixxx low/mid/high EQ, and the other decks already
up. A bass-bed line prints when a support instrumental finishes moving to
its low-kept / mid-and-treble-cut EQ. Release binary must be rebuilt after
this change (`cargo build --release -p clawdj-cli`). The older `[n/N]
transition` commentary remains only on plans without `execution_mode:
live_source_tracks`.

## Grok 4.7 Who Shot Ya pass 1 is ready to hear (2026-09-21)

Named plan `notorious-big-who-shot-ya-variations-grok-4-7` is a live original-source
performance, 22:00.157 / 1320.157s, 59 events. It is not a copy of the Astra timeline.
Tempo is 91.68 BPM, locked to the album's measured 8-beat pattern. A one-beat
backbeat flip scored worse on bass and backbeat for every record, so none was applied.
Order is the crate order. The VLS instrumental is the bass bed under DMX, 50 Cent,
and all of Ja Rule, including a full-range bar in place of Ja's 3:29–3:47 skit, and
it leaves as Jim Jones takes the drums. Jim, K-Dot, Jadakiss, and Club Mix then play
their own recordings. Club Mix low EQ is 1.25. Quick Effects stay off; this runner
has no filter-sweep path and the notes say no flourish.

Hard boundaries kept: album 203.5→224.5, 50 Cent ends 91.95, Ja 10s entry and
209→227, Jadakiss entry 32, Club Mix 197→223.7. DMX fade starts at source 134.2
(the pattern boundary just after 2:12). K-Dot fade starts at source 155.2, after
the verse at 151. Jadakiss fades source 153.2–158.2, after the verse at 149 and
before the rewind at 159. Mixxx preflight passed on all nine sources, no playback.
Listening is still pending. Run:

`./scripts/run_mix.sh --plan brain/data/plans/notorious-big-who-shot-ya-variations-grok-4-7/mix_plan.json`

## Current Astra outros follow verse observations (2026-09-21)

Ernest says the live mix sounded pretty good through K-Dot before the earlier
Jadakiss load failure and asks for small outro adjustments based on new DJ notes.
The same named plan now lasts **22:10.582 / 1330.581852s**, with 52 live events.
Preserve the earlier arrangement: clips 0–5 are unchanged, and K-Dot's entry,
rate, gain and incoming fade stay unchanged.

- K-Dot source fade: **2:35.231–2:39.764**, after the confirmed last verse ends
  at 2:31. Jadakiss still enters at source32s, now at mix **16:14.501**.
- Jadakiss final verse ends at source **2:29**. A rewind/replay around **2:39**
  sounds like an edit/splice to Ernest. Global/current DJ notes now preserve
  observed_final_verse_end_seconds=149, observed_rewind_seconds=159 and
  recommended_blend_out_seconds=150. Prefer beginning around 2:29–2:30 and
  handing off before the rewind when practical; advisory, no mandatory end.
- Current Astra chooses the next matching eight-beat pattern after the verse,
  retaining Club Mix's existing source0 entry: Jadakiss fades **2:33.174–2:38.469**.
  Club Mix starts at mix **18:19.589**. Its body, mandatory skit skip and ending
  are unchanged. These plan-specific exits are not new global exclusions.

Both revised handoffs passed short muted original-source Mixxx tests (maximum
observed source-position errors 65.2ms and 73.8ms); all decks stopped and master
volume restored. Full plan dry-run, phase/exclusion checks and original hashes
pass. Named plan is fresh. No audio export or full-set listening approval is
claimed; the previous loading fix and all-source preflight remain installed.
Current plan-local full_track/trusted-ride hints for these two outros were
removed so they cannot contradict the new explicit performance timing.


## Jadakiss EOF fix and K-Dot verse observation (2026-09-21)

The Astra run stopped while loading Jadakiss after K-Dot. Reproduced the exact
mismatch: planned endpoint 183.827951563s versus Mixxx 183.826666666s; 1.285 ms
exceeded the old 1 ms check. Rust accepts at most 5 ms of endpoint rounding while
clamping the actual source guard to decoded EOF. It never extends a declared
cutoff, accepts a larger overrun, or shortens a rhythmic instrumental loop.
Errors identify clip/path and both lengths. Guards are installed after cue
recall settles, fixing a reload timing issue caught in the integration check.

The supervisor runs Rust `perform --preflight-only` on every original before
playback or a new recording. Every segment/support loop is checked, including
repeated uses of one source. Performance still revalidates each actual load.
All nine Astra originals / twelve live clips passed Mixxx preflight. A muted
16.68-second Jadakiss-tail → Club Mix performance passed at the formerly rejected
EOF, max observed position error 50.7 ms; all decks stopped and master volume
restored. Release executor rebuilt; same run_mix.sh command and --record work.
Full-set replay after this fix remains untested.

K-Dot — Who Shot Ya (Freestyle), Training Day: human-confirmed final verse ends
at source 2:31 (151s). Saved observed_final_verse_end_seconds=151 in its global DJ
note and current override, plus AGENTS and verse-respect story. This is a firm
observation offering an optional blend-out point, not a mandatory cutoff. Later
audio remains allowed. Musical timing is unchanged; the named plan was recompiled
and is fresh after the note update. Read global notes even with older overrides.

Regression tests cover the exact discrepancy, larger-overrun rejection, bounded
guards/seeks, unchanged rhythmic-loop length, preflight failure before recording
or performance, and observation-versus-cutoff semantics. 136 Python tests passed;
Rust formatting, Clippy and workspace tests passed.


## Native source performance replaces master playback (2026-09-21)

Ernest rejected rendered-master playback and prepared-track live substitutes:
DJ effects must occur while original music plays. `mix_plan.json.performance`
now holds the shared musical decisions; 52 compiled events execute nine original
sources plus instrumental covers through Rust + Mixxx rate/EQ/loops/faders.
Same run_mix.sh command. Offline export is optional and cannot rewrite live
execution. See docs/SHARED_PERFORMANCE.md (SHARED_PERFORMANCE.md from docs/).
This supersedes the rendered-master/current-audio instructions below.

Astra duration 22:41.995 at 91.68 BPM. Ja Rule enters at mix 7:14.177 from source
0:10; gradual incoming fade reaches full level around source 0:50. DMX's approved
soft-outro fade remains source 134.212–139.185s. The 50 Cent source ends 91.95s,
Jadakiss begins 32s, and album/Ja Rule/Club Mix exclusions remain enforced.
Global Ja Rule/Jadakiss notes now also encode mandatory_start_seconds=10/32.
The supporting instrumental covers DMX and 50 Cent and fades into Ja Rule.

Verified: synthetic three-deck native playback including loop and source skip;
39-second muted real-source four-deck run (instrumental, DMX, 50 Cent, Ja Rule),
maximum observed source-position error 66.3 ms; all decks stopped and master
volume restored. Numerical source alignment is NOT a human listening verdict.
A complete 22:42 live listening pass remains pending. No new Mixxx audio-engine
feature or live vocal extraction was necessary.

Reusable modules: shared/performance.py; brain/performance_cli.py and
brain/audio_patterns.py; hands/performance_validation.py, performance_runner.py,
offline_mix.py; core-rust/clawdj/src/performance.rs. Rust is the timed executor;
Python validates/setup/restores; Mixxx owns live DSP. Generic Build refuses to
overwrite authored performances. Source hashes and allowed-region loops guard
original playback; no required prepared audio. Optional export verified on
synthetic sources without changing its live plan; temporary files removed.

PDD: accepted intent/story and matching builder prompt updated. Read-only intent
planning was run; no remote/paid architecture generation or sync is claimed.
Ernest authorized committing the relevant implementation, tests, prompts and
documentation locally on the feature branch. No push requested.

Cleanup: removed 424,588,521 bytes of obsolete WAV/MP3, recipe/package scripts
and generated reports. The external current directory retains README.md and
compact analysis-evidence.json only; no current listening render is required.
Ctrl-C was exercised during muted playback: Rust exited, all four decks stopped,
and master volume restored. Rust formatting, warning-free Clippy and 27 tests
passed; Python runner/plan/constraint/export checks passed. No full-set listening
acceptance is claimed.



> For Claude Code, Codex, Grok build, or any other AI agent continuing this
> work. Deep context lives in `docs/HANDOFF.md` (read it first); control
> reference in `docs/MIXXX_CONTROL_SURFACE.md`. Keep BOTH this checklist and
> HANDOFF.md updated as you work. Git rules (`CLAUDE.md`/`AGENTS.md`): never
> commit to `master`; feature branches only; Ernest merges.

## Active cross-machine priorities (updated 2026-09-30)

- [x] **Build mix plan refactor (2026-09-30, branch
      `feat/build-mix-plan-refactor`).** Request:
      `docs/intents/request__build_mix_plan_refactor_and_gui_preservation.md`.
      - Order: `brain/mix_optimizer.py` optimizes the whole set (multi-start
        greedy + 2-opt + segment moves) over `mix_graph.pair_score` plus
        snare verifiability; same set → same order regardless of pick order.
      - Models: `brain/llm_providers.py` — `claude-cli` / `codex-cli` /
        `grok-cli` (vendor sign-in), `anthropic-api` / `openai-api` /
        `xai-api` (keys in gitignored `.env`, see `.env.example`),
        `llama-server`. Model review (`brain/mix_llm_refine.py`) is kept only
        if it passes the hard rules. NemoClaw / H Company order engines and
        Shuffle opener are retired from Build mix plan.
      - Backbeat: every `play_body` carries `backbeat` (matched / unverified /
        listener_locked); Candidate playback order shows it per blend.
        Analyze & enrich re-measures weak snare reads on drum-only windows
        (`beat_phase.method`), accepting only agreeing windows.
      - Measured: R&B set 56 songs — mean blend 0.738 → 0.762; 4 of 15 weak
        snare reads recovered by the re-measure (not yet written to the DB:
        run Analyze & enrich). Needs a live listen.
      - CLI: `uv run python -m brain.build_mix_plan --order-engine claude-cli …`
      - Next: Curate's "Ask the DJ brain" still uses NemoClaw/H Company/
        generic engines; move it to `llm_providers` when wanted.
- [x] **Mix to listen plays most of each song (2026-09-30).** Intro entry,
      ride to end minus the blend, blend out on chorus / after verse /
      instrumental (`brain.verse.song_exit_seconds`); final song plays out.
      R&B set: ~83% of each song, ~3.8 h. DJ notes win in every Mix feel
      (skip-aware ride, `opener_style` pinned first, `full_track` last).
- [x] **DJ showcase choreographed by the selected model (2026-09-30).**
      `brain/showcase_moves.py`: flourish + exit per blend from the runner's
      catalog, validated (notes, smooth opening, ≤25% dramatic exits, none
      back to back or on lineage pairs). First live Claude run: 54/55 moves,
      7 dramatic exits. Needs a live listen.
- [ ] **3+ deck stack** (vocal A + vocal B over an instrumental bed): needs
      runner + Mixxx deck 3/4 support. Request:
      `docs/intents/request__dj_showcase_model_choreography.md`.

## Resume summary (2026-09-21)

- **NEW JA RULE ENTRY NOTE / DISCUSSION PENDING:** skip source 0:00–0:10,
  including blend-in/pre-roll; verse starts around 0:50, so 0:10–0:50 is an
  available long incoming-blend window. Saved to the exact recording's global
  DJ note and Astra override (`cue_seconds=10; trust_cue_seconds`), preserving
  the mandatory 209–227s middle skip. The existing 23:13 WAV still starts this
  source at 0:00 and has NOT been rerendered. Plan is now **stale due to notes**;
  do not treat the prior master as satisfying this new instruction.
  Ernest asks to discuss why this artifact only plays a rendered WAV instead
  of performing live Mixxx transitions. Explain the offline workflow/tradeoffs
  before selecting the next execution approach. No new audio or playback in
  this discussion turn. Historical freshness claims below predate this note.
- **LATEST ASTRA CHANGE — DMX outro:** Ernest observes that DMX — Who Shot Ya
  (Freestyle), The Early Years (Bootleg), has essentially finished its
  interesting section by source **2:12**. This is a **soft blend-out suggestion**,
  not a mandatory cutoff; later audio is allowed. Saved in the exact recording's
  global DJ note, current plan override, and DJ style guide. The note parser
  confirms no mandatory end was created.
- Current render uses an eight-beat DMX → 50 Cent fade starting at source
  **2:14.212**, finishing **2:19.185**; listen at mix **6:05.326–6:10.562**.
  Entries from 50 Cent onward move earlier by exactly **32 beats / 20.942s**,
  preserving the shared pattern and instrumental-loop phase. All other source
  spans, full-body instrumental support, and mandatory exclusions remain.
  New duration **23:13.409**. Later entries: Ja Rule **7:35.589**, Jim Jones
  **11:24.667**, K-Dot **14:10.693**, Jadakiss **16:51.150**, Club Mix **19:22.416**.
  Both files fully decoded, -16.12 LUFS, WAV/MP3 true peaks -1.98/-1.95 dBTP.
  Source hashes unchanged; layer PCM reconstruction exact; recipe/master checks
  pass and plan is fresh. Replaced the same current exports and deleted all
  temporary render audio. The older timings below are historical.

- **ONE CURRENT LISTENING COPY:** per Ernest's explicit cleanup request, the
  sole Astra package is now
  `~/Music/claw-dj/exports/notorious-big-who-shot-ya-variations-gpt-6-astra/current/`.
  Listen to `index.html` or `Who-Shot-Ya-Astra.mp3`; the WAV is the same mix for
  master playback. Deleted both obsolete editions and current temporary audio/
  analysis caches: **3,208,591,058 bytes (~2.99 GiB)** removed; ~411 MiB remains.
  Audio hashes are unchanged, playback/recipe checks pass, and the named plan
  is fresh. Future edits overwrite this plan and export in place: no retained
  version packages or media backups. Older output paths below are historical
  and no longer exist. Original songs and current reconstruction inputs remain.
- **CURRENT ASTRA COMPARISON ENTRY:** renewed nine-version mix brief completed;
  user explicitly adds “follow each track's relevant DJ notes.” Latest output:
  `~/Music/claw-dj/exports/notorious-big-who-shot-ya-variations-gpt-6-astra/current/`.
  This supersedes the earlier `astra-pass-1` listening copy. Nine sources in
  supplied order; **23:34.351 at 91.68 BPM**, offline render/master playback.
- **DJ-note corrections applied:** DMX starts one shared eight-beat pattern
  earlier, at3:44.027, so there is no exposed instrumental ride. Jadakiss keeps
  source32s through the full decoded ending at183.82795s. The Club Mix still
  starts19:43.359; all source exclusions and matched backbeat phase remain.
  Full-body instrumental support under DMX and 50 Cent retained; 50 Cent source
  ends91.95s. Key listening points:3:44,6:26,7:57,19:43.
- **Final validation:** both exports fully decoded, -16.12 LUFS; true peaks
  -1.98dBTP WAV/-1.97dBTP MP3. All nine effective notes reviewed, mandatory
  regions excluded, full-layer reconstruction exact, sources unchanged, and
  early/late pattern checks beat the one-beat-wrong control in every window.
  `dj-notes-compliance.json` records how old live ride counters translate to
  this source-span render. Active Astra artifact is fresh and hashes validate.
  No new engine change or playback was needed. Human listening feedback pending;
  request mix timestamp plus backbeat/handoff/balance issue for the next pass.


- **Full-mix body support researched and specified:** Ernest wants the VLS
  instrumental underneath the entire 50 Cent/Tony Yayo body, even though the
  foreground is a full mix. New independent story:
  `user_stories/story__when_i_highlight_vocals_in_a_full_mix_i_keep_an_instrumental_underneath.md`.
  Research/design: `docs/FULL_MIX_INSTRUMENTAL_LAYERING.md` (DJ EQ-blend sources,
  official Mixxx controls, phase/level checks, and two-/three-deck workflows).
  Intent recorded in the build prompt, style guide, AGENTS, global 50 Cent note,
  and Astra note; existing acapella behavior remains separate.
- **Existing audio confirmed, not rerendered:** the VLS bed covers all of
  50 Cent's source 0–91.95s / mix 391.504–483.863s. Independent reconstruction of
  mix 405–475s exactly matches the premaster. Audit script/report saved beside
  the external exports. The current Astra artifact now records that existing
  render layer and is fresh; master/recipe hashes are unchanged. This proves
  coverage, not listening preference. Generic live support remains pending.
- **Live design gaps:** persistent support plus overlapping foregrounds needs
  three decks; current allocation/reset/stop paths mostly use decks 1/2. The
  acapella branch lacks independent full-mix EQ, continuous drift monitoring,
  and the ordinary branch's snare_align handling. Local fork/API inspection
  also found raw built-in EQ unity is 1.0 while runner reset/restore uses 0.5
  (normalized knob center). Correct/test calibration before the new live
  implementation. Read-only checks found all four decks stopped; no controls
  or audio changed. Read-only PDD intent planning completed; no model-backed
  synchronization or new general runtime feature is claimed.


- **New mandatory global recording cutoff:** 50 Cent — WHO SHOT YA, 24 Shots
  (2003), track 06: `mandatory_end_seconds=92`. Exclude all source audio from
  1:32 onward, including underneath another instrumental; complete the fade
  before that point. Abrupt change heard by 1:33, possible bad splice. Applies
  to ALL future mixes/harnesses, this exact recording only. Saved in global
  library notes, both matching named-plan notes, AGENTS.md, the PDD note/build
  prompts, and `docs/SOURCE_AUDIO_BOUNDARIES.md` for cross-setup continuity.
- **Astra corrected after listener feedback:** now **23:34.351**, 91.68 BPM.
  50 Cent input ends at source **91.95s**, trimmed before resampling. Ja Rule
  enters at mix 8:01.767; 50 Cent fade ends 8:03.863. All later entries shift
  by exactly 24 beats, preserving shared-pattern/backbeat alignment. Updated
  MP3/WAV/player/chapters/recipe in the same external export directory below.
  Superseded files are labeled audit backups, not listening copies.
- **Cutoff enforcement:** note overlays cannot extend a global hard end;
  planner budgets complete fades, preserving bar position. Runner rechecks
  current global notes before connecting, uses physically bounded lossless
  copies for direct sources, and rejects noncompliant rendered recipes or
  mismatched recipe/master hashes. Source files remain unchanged. The idle
  local editor on 8787 was refreshed so future GUI runs load these checks.
- **Validation:** 137 focused tests pass, including six new cutoff regressions;
  WAV/MP3 fully decoded, both -16.13 LUFS, true peaks -1.99/-1.94 dBTP. Astra
  artifact is current and dry-run passes. Broad suite: 335 tests, three skips,
  one unrelated collection schema-cache migration failure reproduced on
  unmodified HEAD 86c0f48. No new live Mixxx playback was started. The original
  comparison plan is correctly stale after its mandatory note update and must
  be rebuilt; independent renderers must apply the source rule themselves.


- **Astra listening pass (corrected):** 23:34 at 91.68 BPM, current nine-track
  order preserved (Jadakiss before the closing Club Mix). Full MP3, 24-bit WAV,
  handoff-jump player, editable performance plan, measurements, and production
  scripts live outside the checkout, under
  `~/Music/claw-dj/exports/notorious-big-who-shot-ya-variations-gpt-6-astra/astra-pass-1/`.
- **Explicitly an offline rendered mix.** Astra `mix_plan.json` now uses
  `execution_mode=rendered_master_playback`: five supported runner events play
  the finished WAV in Mixxx. It is current/not stale and dry-run verified;
  it is not a claim of nine live deck transitions. Generic Build does not
  reproduce this edition. Read `README.md` in that local export directory before changes.
- Audio-derived drum-pattern matching, fixed vinyl-rate corrections, restrained
  handoffs, and a clean instrumental loop under DMX/50 Cent. All requested
  exclusions are applied to the actual source samples, including Jadakiss's
  no-pre-roll-before-32s rule. The album's 203.5→224.5s skip is also retained.
- Both outputs fully decoded; approximately -16.14 LUFS, WAV -1.99 dBTP / MP3
  -1.94 dBTP. Source/exclusion/order/phase checks passed; all nine matched drum
  patterns outperform a deliberately wrong one-beat alignment. 53 existing
  runner tests passed. **Human listening acceptance is still pending.**
- “Backbeat matching” is now the primary term in the story, matching prompt,
  and AGENTS.md; `snare_align` / `snare_parity` remain compatible identifiers.
  No application engine code changed or model-backed PDD regeneration ran.
- Same feature branch; changes uncommitted. Other models' plans and global
  library metadata were not changed. Next: Ernest's first listen, then a
  targeted second pass based on timestamps if needed.
- **Output separation correction:** moved the 1.5 GB production package and
  mix-specific write-up out of the repo. Updated playback/recipe references;
  WAV/MP3 hashes unchanged and plan still current. `git ls-files -- brain/data`
  is empty; `.gitignore` excludes it. Shared code remains portable; changing
  the app's currently repo-relative plan-state root is separate future work.

## Earlier resume summary (2026-09-20, before Astra production pass)

- Branch: `fix/skip-ride-end-of-track`. Session fixes committed as `a93e4ad`
  (playback), `629d08b` (Arrange), `2c2d721` (mandatory skips), and `f282775`
  (handoff/song timings). No push was performed in this session.
- Last verified active plan: `notorious-big-who-shot-ya-variations-gpt-6-astra`,
  9 tracks. The original `notorious-big-who-shot-ya-variations` also exists.
  Both have the corrected song notes; do not confuse the two plans.
- Current song requirements: Jadakiss starts/blends at 32s or later, without
  earlier pre-roll; Promo VLS Club Mix skips 197→223.7s; Ja Rule skips
  209→227s. Shots are allowed. Club Mix may end at/after 216s, without
  weakening its skip. These supersede older timing notes below.
- Editor on `127.0.0.1:8787` was restarted with mandatory-skip enforcement.
  The active built artifact was still stale at handoff. No rebuild or live
  audition was performed for these note changes. Before playback, inspect
  current revisions, preserve approved order/transitions/snare locks, rebuild
  the intended plan, and verify the generated cues/skips plus audible results.
- Validation: 155 tests passed across plan foundation/integration, mix plan,
  mix runner, plan/collection frontend, and track preview. Arrange was also
  checked in a live browser. PDD prompts were updated, but no model-backed
  PDD regeneration/certification was run.
- Same checkout retains library SQLite and plan JSON under ignored
  `brain/data/`. A new worktree/clone or another machine does not receive
  those files through Git. Human notes cannot be recovered by rescanning music.
- `AGENTS.md` and `CLAUDE.md` point here and to `docs/HANDOFF.md`. At this
  handoff, `grok inspect --json` reported `projectTrusted: false` and no
  `projectInstructions`; do not assume Grok automatically loaded these files.
  Explicit startup prompt: "Read AGENTS.md, PROGRESS.md, and docs/HANDOFF.md
  in this checkout before working; summarize the current plan and pending work."

## Active cross-machine priorities (updated 2026-09-20)

- [x] **Club Mix mandatory skit skip corrected.** Exact
      `Who_Shot_Ya (Club Mix)` / `The_Notorious_BIG` library note and both
      variation-plan overlays now skip 197.0→223.7 seconds. `mandatory_skip`
      in a library note overrides conflicting plan skip tokens when resolving
      effective notes; ordinary skips retain prior override semantics. Ending
      at/after 216s is permitted, shots are allowed, and the skip landing stays
      unchanged. 142 focused tests pass; idle editor restarted and live note
      enforcement verified. Existing mix artifacts remain stale until rebuilt.

- [x] **Arrange saved-bunch crash and hidden transitions.** Pass the page's
      selection count into the Add to bunch renderer; render internal bunch
      transitions as editable controls. Existing saved plan needs only a page
      reload. Regression reproduced both failures before fixes; 24 focused
      frontend/integration/preview tests pass. Live headless Chrome confirms
      all 9 active-plan tracks and 8 transitions render.

- [x] **Skip ride must not die at end-of-track (2026-09-20).** Who Shot Ya
      Club Mix shortened 448→416 for the next 24-beat blend, then skipped
      the gun-in-mouth skit (32 beats, 202.0→223.7s). The skip consumes
      extra audio the live wait does not count, so Channel2 hit EOT at
      119/121 remaining beats and aborted the set. Runtime now reserves
      `skip_beats` in `_safe_body_beats`, re-clamps after the jump, and
      `wait_for_beats` warns+continues on EOT instead of raising.

## Active cross-machine priorities (updated 2026-08-31)

- [x] **Who Shot Ya album: skip the gun-in-mouth skit, every mix
      (2026-08-31).** Ready to Die remaster last-verse scene
      (~3:24–3:44, “Can't talk with a gun in your mouth” + victim
      squeal) is a skit, not a verse. Global `dj_notes` on that
      `track_id`: `skip_from_seconds=203.5; skip_to_seconds=224.5`
      onto “As we proceed”. This plan rides 344 then blends on that
      chorus. Club Mix sits after the interpolators, not after the
      album. Instrumental is not a solo song: `ride_beats=0` then a
      32-beat gentle blend into DMX (vocal + beat together).
      **Club Mix (2026-09-05):** same skit — library + plan
      `skip_from_seconds=202.0; skip_to_seconds=223.7` onto “As we
      proceed”. Ear pass: album→instrumental off by one (`snare_align`
      on the instrumental only); Ja Rule→Jim Jones and Jim Jones→K-Dot
      are the gold-standard same-beat blends.

- [x] **Who Shot Ya variations: original first, verses, instrumental
      as a blend not a song (2026-08-31).** Active plan
      `notorious-big-who-shot-ya-variations`. Hard lock: Notorious
      B.I.G. *Who Shot Ya* (Ready to Die remaster) opens from 0:00 and
      rides through the verses (skit skipped, see above). Other vocals
      cue 0 with `trust_ride_beats`. Planner still cannot emit the same
      `track_id` twice; the instrumental is one playlist slot used as
      a simultaneous blend into DMX. Stories:
      `user_stories/story__when_i_mix_the_same_beat_or_sample_lineage_i_use_the_instrumental_as_a_short_bridge.md`,
      `user_stories/story__when_lyrics_are_missing_i_find_verse_boundaries_from_the_vocal_in_the_audio.md`.
      DMX/Jim/Ja/K-Dot have no synced LRC; duration-from-0 is the
      fallback until audio verse detection exists.

## Active cross-machine priorities (updated 2026-08-28)

- [x] **I Get Money 1-2-3: skip Diddy talk AND verse (2026-08-28).**
      Old 64-beat jump from 91.34 still played Diddy: `skip_after`
      counted from cue, so the 32-beat Ludacris landing delayed the
      jump ~21s into the verse, and Diddy already talks on the hook
      at 1:22. `skip_after` is now live beats after the incoming
      blend. Skip 80.97→132.93 (80 beats) from the bar before the
      interlude to the chorus after the verse. 50 v1 + first hook,
      then Jay-Z.

- [x] **Gangsta'd Up through Banks; Ghetto Qu'ran in the opening
      (2026-08-28).** 96 live beats from 0 died ~0:59 — Banks's verse
      (1:10.57–1:31.08) never started. Ride **152** so fade ~1:33 on
      the hook after Banks; 16-beat Compton landing still in that hook.
      Ghetto Qu'ran (POT, librosa 89.1 Bm) sits after I'm a Hustler
      before the PW instrumental helper. 141 tracks.

- [x] **Patiently Waiting inst is a short mix-in, not the next song
      (2026-08-28).** Vocal → own instrumental is a boring same-beat
      strip. No matching Bm ~79 acapella in the crate. Inst 16-beat
      helper **before** the vocal (cue 0), 24-beat blend into the full
      mix from 0. Vocal ride **314** through 50's second verse after
      Eminem (2:57.61–3:58.47); fade ~3:58.5 on the last hook. Old 219
      died on the post-Em hook.

- [x] **G.O.D. / Have a Party are soundtrack-era, after Beg for Mercy
      (2026-08-28).** First G-Unit album is **Beg for Mercy** (Nov
      2003). GRODT film OST is Nov 2005, after The Massacre (Mar 2005)
      and BFM. Moved Have a Party → G.O.D. Pt. III to after G'd Up
      (BFM) before T.O.S. G.O.D. still skips the window skit
      (`verse_landing` 87.05, ride 274) into T.O.S. same Em. Many Men
      now → If I Can't (same Em, 24). Have a Party cue 0 (not
      phrase_body 49s inside 50's verse), ride 224.

- [x] **Many Men ≠ Patiently Waiting groove (2026-08-28).** Legal on
      paper (80.7 Em→79 Bm, snare parity) but dirge vs boom-bap; 32-beat
      blend held 79 against 80.66. Split: I'm a Hustler → Patiently
      Waiting Inst helper (24); Many Men → If I Can't same Em (24).

- [x] **GRODT-era opening includes Power of the Dollar (2026-08-28).**
      I'm a Hustler (C#m 90.6) sits after Heat. Same key as What Up
      Gangsta; Heat F#m→C#m neighbor. Cue 0, ride 280. How to Rob stays
      after So Amazing (that Ab→Ebm blend). Guess Who's Back / Future /
      No Mercy tracks already in the set still count as this era.

- [x] **What Up Gangsta → Heat (2026-08-28).** I Don't Need 'Em is
      languid Massacre; Heat is the same GRODT album, C#m→F#m neighbor,
      82.5→86. Skip Heat's 0:28 stakeout skit; cue the hook “If there's
      beef”. Ride 224 through both verses. Don't Need 'Em stays third.

- [x] **cue_deck no longer kills the live mix (2026-08-28).** After
      Back Down rode to end-of-track, loading the next file timed out
      on a single 3s `playposition` wait. Runner now re-asserts the
      seek (CueRecall / EOT) and warns instead of raising.

- [x] **Ja Rule bunch off; Back Down earlier; Bump Heads in full (2026-08-28).**
      Deactivated `Bump Heads → Back Down`. Back Down sits after If I
      Can't (GRODT track 10). Bump Heads stays after Outta Control and
      now rides **412** through 50 / Eminem / Yayo / Banks; 24-beat
      blend on Yayo talking “'Cause we move units” (4:29) into This Is
      50. Magic Stick still follows This Is 50.

- [x] **If I Can't earlier + all three verses (2026-08-28).** After
      Many Men in the GRODT-album stretch (Have a Party / G.O.D. moved
      to soundtrack era). Old 76-beat If I Can't died in verse 1 and
      the blend ate verse 2. Cue 0 (Yeah / opening hook); ride **240**
      trust through v1–v3; fade on the last hook (~2:33). 24-beat out
      to Back Down.

- [x] **G.O.D. Pt. III skips the window skit (2026-08-28).** Cue 0
      played the whole scene; verse_guard treated the skit as a verse
      and the 32-beat blend cut Prodigy. 32-beat `verse_landing` onto
      87.05 (hook pre-roll, Prodigy “Awright…” 1:28); ride **274**
      through Havoc; fade on the last hook. Skits are almost never
      played. Story:
      `user_stories/story__when_a_track_opens_with_a_skit_i_skip_it.md`.

- [x] **Get Up over Outta Control is the canonical vocal layer (2026-08-28).**
      Ernest accepted the first two-deck attempt: instrumental intro,
      `vocal_over_bed` 96, bed stays live, next song loads on the vocal
      deck. Enforce the story: no dry acapella `play_body`; bed must be
      instrumental-only (or `bed_loop`); `keep_outgoing_live`; already-
      noted vocals still get the bed moved in front of them.

- [x] **Best Friend chorus is not a verse (2026-08-28).** Opening hook
      “If I was your best friend” (0:27) is chorus; 50’s verse is
      “First we get the talkin” (0:49). Old 26.899 landing + 96-beat
      ride cut mid-v1 into Outta Control Instrumental. Now 24-beat
      `verse_landing` onto 49.48, ride **236** trust so fade starts on
      the last hook after verse 2. Use the playlist `track_id`
      (`Get Rich Or Die Tryin'`, capital Or) — the lowercase-or copy
      is a silent no-op.

- [x] **Instrumentals have no verse boundaries (2026-08-28).** Verse
      guard skips instrumental-only / no-vocal tracks. Inherited vocal
      LRC on an Instrumental stem is not a verse. Story:
      `user_stories/story__when_a_track_has_no_vocals_verse_boundaries_do_not_apply.md`.

- [x] **Biggie My Downfall → 50 Pray 4 My Downfall (2026-08-28).**
      Interpolation, original first. 50's Radio 10 cut was a 44-beat
      end-of-track clip. Biggie after the phone skit (cue 66.65, 96);
      50 from 0 on the shared hook (128) into Gunz same Db.

- [x] **Never Enough through 50's verse (2026-08-28).** 128 beats died on
      Nate's first hook; blend ate 50 (1:39–2:19). Ride 224, fade on the
      last hook, 24-beat out to Niggas. Stays after How to Rob.

- [x] **GRODT earlier (2026-08-28).** Patiently Waiting was late (134).
      Now 21 Questions → Many Men (203, was a 59-beat first-hook clip) →
      Patiently Waiting (219 from 0) → Inst, then So Amazing / How to Rob.
      Magic Stick stays after Back Down (2003 guest, Dm).

- [x] **mix-to-listen verse window (2026-08-28).** The blend, not just the
      cue, must sit outside a verse. 21 Questions cue 52s + 32-beat blend
      finished mid verse 2; I Don't Need 'Em 96-beat body let the blend eat
      verse 2. Function (`brain.verse` / `clawdj verse cue` + `audit_mix_plan`),
      not a subagent. Lyrics JSON fills sqlite gaps. Locked: Need 'Em 180
      from 0; 21 Questions 243 from 0.

- [x] **Disco Inferno plays the hit (2026-08-28).** Cue 0 (iconic
      count-in). 32-beat blend from On Fire Instrumental finishes before
      verse 1 ("Go, go, go, 50 in the house" 0:22). Ride 260 through all
      three verses; 32-beat blend out on the last chorus, not mid-verse.
      Pair-beat overrides now apply on a live-bed handoff too.

- [x] **Do not blend mid-verse (2026-08-28).** Automatic `phrase_body`
      cues ~40s in are usually *inside* a rap/sung verse. Story:
      `user_stories/story__when_i_mix_i_respect_the_start_and_stop_of_a_verse.md`.
      Rust/Python: `clawdj verse cue` / `brain.verse.respect_verse_entry`
      rewrite those to 0:00 when an intro exists, otherwise pre-roll onto
      verse bar 1. Exit extends the ride to the verse end unless
      `trust_ride_beats`. 50centgunitera: On Fire (Feat. 50) cues 0:00
      (iconic NYC / We on fire); On Fire / Warrior / Baby By Me acapellas
      layer over On Fire Instrumental — the Banks dry showcase is revoked.

- [x] **Skip a middle verse while the deck keeps playing (2026-08-28).**
      `skip_from_seconds` / `skip_to_seconds` emit an in-play Mixxx
      `beatjump`. 50centgunitera: I Get Money (1, 2, 3 Remix) jumps 16
      bars over P. Diddy's verse, then 50's bridge + Jay-Z.

- [x] **`keep_blend_tempo` + Compton verse-land (2026-08-28).** Southside
      syncs to Compton ~103 and stays; no native 92 settle. Compton
      pre-rolls so Ice Cube's first line is the landing. JCC Vocal Remix
      acapella layers over its instrumental; dry acapella is very rare.
      Story: `user_stories/story__when_i_say_a_track_can_sit_slightly_fast_the_mix_keeps_that_tempo.md`.

- [x] **Dry acapella `play_body` is a build error, even at 32 beats (2026-08-28).**
      Get Up (Acapella) was still a solo 32-beat body. Tightened the stem
      story: two decks at once (`vocal_over_bed`), not a mix transition.
      Rust: `clawdj stems classify|pair`. Planner: `brain.stems.apply_vocal_layers`.
      50centgunitera: Get Up layers 96 beats over Outta Control Instrumental.
      Banks On Fire/Warrior / Baby By Me acapellas are **not** a dry showcase.

- [x] **`vocal_over_bed` keeps the instrumental playing (2026-08-19).**
      Mixxx already has two decks — no extra Rust. Incoming
      `entry_style=vocal_over_bed` starts the vocal on the other deck,
      xfader center, then fades the vocal out and **does not stop the bed**.
      50centgunitera: radio *Still Will (Acapella)* is the clean CDS stem
      and is excluded. Promo VLS *I'll Still Kill (Acappella)* layers
      over the instrumental (192 beats). Gatman cues 0.117 and rides 280
      through the last chorus. On Fire/Warrior/Baby By Me acapellas layer
      over On Fire Instrumental — dry Banks is revoked. Story:
      `user_stories/story__when_i_add_vocals_only_and_instrumental_only_tracks_i_layer_them_i_do_not_play_the_acapella_in_full.md`.

## Earlier 2026-08-19

- [x] **Guided format honors `trust_ride_beats` + verse landing on bar 1 (2026-08-19).**
      `hiphop-rnb-guided` was overwriting a locked `ride_beats` with next-chorus
      exit arithmetic (Compton rode 219 instead of 92). Format still chooses
      *where* a transition may land; `trust_ride_beats` is the how-long lock.
      Incoming `landing_seconds` now snaps back to the previous bar-1 for guided
      cues (`guided_human_landing_downbeat`). 50centgunitera: N.W.A. *Straight
      Outta Compton* immediately before G-Unit *Straight Outta Southside*.

## Active cross-machine priorities (updated 2026-08-18)

- [x] **In-browser track preview on Curate / Mix / Arrange (2026-08-18).**
      Native HTML5 `<audio>` + `GET /api/preview?track_id=` streams only
      indexed library files (Range-aware). Mixxx is not used for audition.
      Story: `user_stories/story__when_i_curate_or_build_a_mix_i_can_preview_a_track_in_the_browser.md`.

## Earlier priorities (updated 2026-08-12)

- [x] **Media scripts + Veltria read live in-repo (2026-08-12).** Campaign
      renderers from `~/Music/Mixxx/Recordings/` are copied (scripts only)
      under `agent/hermes-skill/scripts/{full-mix,ab-shorts}/`. Marketing
      home is `docs/marketing/`. VeltriaAI DJClaw/DJ Treta notes are in
      `docs/marketing/VELTRIA_DJCLAW.md`. Rendered WAV/MP4 stay out of Git.

## Earlier priorities (updated 2026-08-06)

- [x] **Per-volume music collections with live Curate switching (2026-08-06).**
      `brain/data/collections.json` is now the gitignored, atomic machine-local
      registry for known collections and the last-used active pointer. Explicit
      creation preserves the existing local `library.sqlite3` as a switchable
      legacy collection, creates/reuses `<volume>/clawdj/collection.json` plus
      `library.sqlite3`, and keeps roots, metadata, enrichment, DJ notes and
      bunches isolated in that database. Omitted library-index paths resolve
      the active database at call time; explicit paths still win; an unavailable
      active volume fails instead of falling back. Curate has a silent-start
      selector and estimate/confirm flow with register-without-scan support;
      `/api/collections` backs the same lifecycle used by
      `python -m brain.collection list|status|new|use`. Initial scans remain
      metadata-only and require explicit `scan=true` / `--scan`; nothing starts
      lyrics, chroma, Mixxx, playback or network work. Strict TDD evidence:
      13/13 focused tests failed before production modules existed, then 19/19
      focused frontend/API tests and all 247 Python tests passed.

- [x] **Runtime 2-and-4 parity survives variable deck-load timing (2026-08-04).**
      The recurring one-count fixes were not sticking because the newly live
      deck kept advancing during the post-transition eight-beat rate settle
      and synchronous preload, but the next body count still assumed it began
      at the original planned cue phase. `build_mix_plan` now stores each
      body's intended absolute odd/even grid anchor. On the first live counted
      edge, `wait_for_beats` resolves Mixxx duration/playposition against the
      track's analyzed source grid and changes the count by one only when the
      pending transition would otherwise land on the opposite backbeat parity.
      Current `imported-working-mix` ear overrides are All Night Long 279,
      Around The Way Girl 112, and Tell Me 191; Smooth Operator remains the
      approved 104/64 handoff. Exact command dry-runs at 56 events, the plan is
      current/not stale, and all 231 Python tests pass.

- [x] **Long-ride beat_active drop no longer abandons the set (2026-08-03).**
      `hands.transition.wait_for_beats` resubscribes through mid-ride control-API
      gaps (seen live on Paradise at ~100/143 beats), re-asserts deck play, and
      only then falls back to wall-clock timing while keeping transport alive.

- [x] **All Night Long sample-lineage chapter + longer snare-safe blends (2026-08-03).**
      Active plan `imported-working-mix` opens on Mary Jane Girls — All Night
      Long; Boss removed; ordered bunch now locks the sample-lineage eight:
      All Night Long → Smooth Operator → Around The Way Girl → Tell Me →
      Risin' instrumental → Paradise (~2:50) → Risin' vocal → Da Brat Give It
      2 You. Lineage cues prefer instrumental intros (not mid-verse body
      picks); Smooth Operator is a short 2-phrase feature; Around→Tell Me no
      longer uses an off-tempo `play_bpm=96.5` hold that phase-locked while
      tempos disagreed. Chapter transitions are 48–64 beat smooth blends;
      beat-phase correction runs for every format with snare-confidence gate.

- [x] **Persistent “one missing beatgrid” enrichment bug fixed (2026-08-02).**
      BPM imported from file tags no longer prevents a phrase-missing track
      from being sent through Mixxx analysis: `run_enrich` now separately
      checks for a persisted `BeatGrid-2.0`. `analyze_via_mixxx` also loads a
      different silent-deck track after the final target, the measured trigger
      Mixxx requires to commit that last pending grid. The previously blocked
      active-plan track now has phrases and beat-phase data, and a temporary
      18-track `hiphop-rnb-guided` build completes successfully.

- [x] **CLI runner follows the active named GUI plan (2026-08-02).**
      `uv run python -m hands.run_mix_plan` and `--record` now resolve
      `brain/data/plans/active.json` through `brain.plan_paths` instead of
      silently defaulting to the stale legacy singleton
      `brain/data/mix_plan.json`. An explicit `--plan` still wins; a workspace
      with named plans but no active selection fails clearly rather than
      guessing. Focused runner tests pass, and the live active artifact was
      resolved successfully in a zero-event dry run.

- [x] **Anthology and short-form program recorded (2026-08-02).**
      `docs/ANTHOLOGY_AND_SHORT_FORM_PROGRAM.md` makes named multi-plan
      workspaces the home of a living slate of hip-hop/R&B anthologies,
      including early Chronic/Doggystyle/Dogg Pound West Coast, *2001* sample
      lineage, conscious rap, Wu-Tang, Biggie/Shyne, East Coast jazz-informed,
      Shiny Suit, and Drake-season projects. It also makes promotion part of
      the release lifecycle: agents research current short-form behavior,
      select real musical payoffs rather than fixed intervals, direct reviewed
      tools, render and verify reproducibly, run attributable clip experiments,
      and learn from views plus deeper metrics when available. `AGENTS.md`
      routes every agent working on anthology or media tasks to the program.

- [x] **Multi-plan frontend modules 32–35 (2026-07-31).** Added the vanilla
      ES-module plan client, header-level colloquial plan picker, `3 · Arrange`
      tab, and sparse transition editor. Every plan mutation is revision
      guarded, conflicts stop with an explicit changed-on-disk Refresh action,
      Arrange refreshes from one snapshot without rebuilding, exact-order
      bunches move as accessible drag/keyboard/button units, and reusable
      bunch overlap details remain structured through the UI. Curate/Create
      remain intact and plan switches refresh their server-owned state without
      exposing or submitting a Mixxx control port. Focused loopback HTTP/static
      coverage is in `tests/test_plan_frontend.py`; 211/211 top-level tests pass.

- [x] **Multi-plan integration modules 16–31 (2026-07-31).** Added the
      literal-precedence stdlib router, static/plan/arrange/order/track/note/
      transition/bunch/journal APIs, the offline `brain.plan_cli` harness
      surface, safe singleton bootstrap, non-destructive active switching,
      composite-rev 409 guards, one-shot Arrange snapshots, plan-scoped
      build/start/enrich/refresh paths, and per-plan Mixxx control-port
      persistence. Browser modules 32–35 are completed in the entry above.

- [x] **Multi-plan foundation modules 1–15 (2026-07-31).** Added the
      directory-per-plan storage core, content revisions/atomic guarded writes,
      journal, stateless request context, reusable library bunches with
      plan-local disjoint activation, note and transition overlays, structural
      order constraints, v3 mix provenance/staleness, the plan-aware build
      entry point, and idempotent legacy promotion. API/GUI modules 16–35 were
      intentionally not part of that foundation slice; 16–31 are now complete
      in the integration entry above. Promote legacy singleton state with
      `uv run python -m brain.plan_migration --dry-run`, then rerun without
      `--dry-run`; build a workspace plan with
      `uv run python -m brain.build_mix_plan --plan <frozen-slug>`.

- [x] **Approved current-path mix-order and Mixxx-port amendments
      (2026-07-31).** `compose_mix_plan` now treats the finalized selection as
      a pool and always applies deterministic BPM/key/lineage/chroma/genre/
      tempo ordering, including Feel-only and empty briefs. NemoClaw/H Company
      only interpret constraints; invalid/failing output falls back locally,
      and H planning creates no desktop environment. The editor previews the
      complete candidate order. `scripts/start.sh` now prefers 9995 but can
      reuse another listener owned by the running Mixxx process after a real
      JSON ping, then preserves that port through editor/enrichment/build/start
      and CLI live execution. A running Mixxx with no reachable API is reported
      separately and never causes a second instance to start.
- [x] **Prompt-Driven Development agent workflow (2026-07-31).** Added a
      portable `prompt-driven-development` Hermes skill, project instruction
      routing, and setup verification against Ernest's editable PDD fork. The
      original read-only intent planner classified `claw-dj` as conventional
      brownfield. The reviewed multi-plan subsystem is now explicitly adopted:
      `architecture.json` and `.pddrc` route 37 module prompts, all 37 `.prompt`
      sources exist (including dedicated Mixxx discovery and startup prompts),
      and deterministic contract checking reports zero warnings/errors. The
      working implementation remains the characterized baseline—this is not
      permission for whole-project regeneration. Saying “do PDD” means the
      agent performs discovery, exact-request planning, meaning approval,
      scoped apply/story gates, and evidence reporting without making Ernest
      choose PDD commands or paths.
- [ ] **YouTube OAuth/API access for `@claw-dj`.** Ernest is creating the
      Google Cloud project and Desktop OAuth client. Continue from
      `agent/hermes-skill/references/youtube-channel-oauth.md`; verify
      `channels.list(mine=true)` returns `UClafA-9ft1J1iAKo1JMZmwQ` before
      any write. Start with read/upload scopes, default the first upload to
      private, and confirmation-gate all public actions.
- [x] **Lightweight Hermes reconstruction kit.** `AGENTS.md`,
      `agent/hermes-profile/SOUL.md`, `agent/hermes-skill/`, and
      `docs/HERMES_AGENT_SETUP.md` reproduce the project agent's reviewed
      identity and workflows without exporting profile databases, caches,
      histories, binaries, or credentials.
- [x] **Reusable social-teaser workflow.** The repository skill now includes
      verified 9:16 media instructions plus a Swift/AppKit card renderer and
      FFmpeg orchestration/verification script.

### Count-correct lineage anchors and end-of-track safety (2026-08-03)

- Fixed an executor/planner off-by-one: `play_body` counts N beat edges and the
  transition anchors on the next edge, so phase correction now evaluates N+1.
- Runtime rides reserve the next anchor, full outgoing transition, and four
  safety beats from live Mixxx duration/playposition. A shortening preserves
  the planned mod-4 count. A stopped outgoing deck now continues immediately
  on the cued incoming deck instead of terminating the set with `TimeoutError`.
- The current artifact uses a 16-beat Around The Way Girl -> Tell Me intro
  blend; Tell Me's first detected vocal is 3.67s after that blend lands.
- Tell Me -> Risin' instrumental executes outgoing beat 104 against incoming
  beat 16 (both bar position 1). Local transition-window onset correlation is
  strongest at zero-beat shift.
- Paradise enters at 139.728s (bar beat 228, just before the 140.89s chorus),
  rides 95 body beats, and retains a nine-beat margin after reserving its full
  48-beat exit.
- Verification: 69 focused tests and all 220 Python tests pass; active plan
  `imported-working-mix` is current, not stale.

### Human ride locks and runtime bar guard (2026-08-04)

- Live feedback proved the runtime parity guard was overriding explicit
  `trust_ride_beats` decisions (`192 -> 191` on Tell Me and the same class of
  risk on Keni). Trusted rides now carry a flag in the executable event.
  Planner auto-nudge of ride length is still blocked, but trusted bodies keep
  a `phase_anchor` so load jitter can preserve the planned 1-2-3-4 position.
- Automatic rides preserve the planned full modulo-four bar position at
  runtime, not only odd/even parity. Planner anchor math includes the incoming
  overlap already consumed before the body.

### Lineage one-count + midpoint bridge fix (2026-08-04)

- Root cause of ANL→SO / SO→ATWG one-count errors after long-blend overrides:
  `plan_mix_build` patched `transition_beats` onto events after `build_plan`,
  so `phase_anchor` still assumed the default ~24-beat previous fade while the
  runner executed 64-beat blends. Beat overrides now enter `build_plan` via
  `transition_beats_by_pair` before previous-fade/anchor arithmetic.
- Rebuilt anchors: ANL 280, Smooth Operator 168, Around The Way Girl 176,
  Tell Me 225 (with ride locks 279 / 103 / 111 / 192 unchanged).
- Around → Tell Me no longer holds midpoint `play_bpm=96.5` during the blend.
  Ernest's energy lift is now `settle_bpm=96.5`: true-sync to Around during the
  overlap, then hold 96.5 after landing. Log must not show
  `incoming_bpm_target` / `tempo held at play_bpm` on that pair.
- Verification: 81 focused mix-plan/runner tests and 233 full-suite tests pass;
  active artifact current.

## How to run everything (quick reference)

```bash
# One command: starts patched Mixxx with the control API if it isn't
# already running, waits for it, then opens the playlist editor.
scripts/start.sh

# Or manually:
# Mixxx (patched 2.7 fork, default app — NOT stock Mixxx, see docs/BUILD_MIXXX.md)
# with the control API:
open -a Mixxx --args --control-api-port 9995

# Playlist editor UI (scan / ask-the-DJ-brain / suggest / finalize):
uv run python -m brain.playlist_editor --open

# Per-volume collections (no scan unless --scan is explicit):
uv run python -m brain.collection list
uv run python -m brain.collection new /path/to/mounted-volume \
  --root /path/to/mounted-volume/Music --name "Main collection"
uv run python -m brain.collection use <collection-id>

# Post-finalize enrichment (bpm/key, lyrics, chroma, phrases, lyric timelines):
uv run python -m brain.enrich_set            # --status to just report

# Order + plan + perform:
uv run python -m brain.curate_playlist --mode selection --planner mix-graph
uv run python -m brain.build_mix_plan --tracks N --profile dj-showcase --mix-brief "..."
# Optional strict expert grammar (fails closed when phrase evidence is missing):
uv run python -m brain.build_mix_plan --tracks N --profile club-set --dj-format hiphop-rnb-8bar
# Practical format: beat-1 remains hard; unverified structure is visibly labeled:
uv run python -m brain.build_mix_plan --tracks N --profile club-set --dj-format hiphop-rnb-guided
uv run python -m hands.run_mix_plan          # --dry-run first
uv run python -m hands.run_mix_plan --record # also records WAV via Mixxx's own recorder

# Turn a free-text DJ instruction into dj_notes edits (+ optional reorder),
# grounded in each mentioned track's real synced lyrics. Dry-run by default;
# also reachable from the web UI's "Interpret as DJ notes…" button:
uv run python -m brain.mix_directives --brief "..." --engine nemoclaw
uv run python -m brain.mix_directives --brief "..." --engine nemoclaw --apply

# Verse tour (one song, two decks, chorus skipped):
uv run python -m brain.build_verse_tour --track "21 Questions"
uv run python -m hands.run_mix_plan --plan brain/data/verse_tour_plan.json

# Rust gestures (build: cd core-rust && cargo build --release -p clawdj-cli):
core-rust/target/release/clawdj ctl get '[Master]' crossfader
core-rust/target/release/clawdj gesture brake --deck 1
core-rust/target/release/clawdj gesture stutter --deck 1 --rolls 4 --size 0.5

# Tests: uv run python -m unittest discover -s tests   (+ cargo test/clippy/fmt in core-rust)

# Multi-plan harness surface (mutations require --base-rev or --force):
uv run python -m brain.plan_cli list --json
uv run python -m brain.plan_cli show --json
uv run python -m brain.plan_cli transition set --from TRACK_A --to TRACK_B --note "echo out" --author llm --force
uv run python -m brain.plan_cli mark ready --force   # lifecycle write
uv run python -m brain.plan_cli status --json       # staleness read
```

## Done (post-hackathon arc, 2026-07-13)

- [x] **Ear-test finding: both expert DJ formats sound worse than 'none'
      (2026-07-31) — SUPERSEDED SAME DAY, the comparison was confounded.**
      Ernest A/B'd `hiphop-rnb-8bar` and `hiphop-rnb-guided` against plain
      `none` + a free-text mix brief on real builds — both expert formats
      came out worse.
      **Correction (2026-07-31, later):** the two recorded runs did not
      differ only by format. Measuring the two Mixxx cue sheets
      (`2026-07-31_04h27m34s` guided vs `2026-07-31_05h14m20s` none) showed
      9:02 vs 18:54 total and 33.7s vs 70.7s mean per song — but the ride
      lengths decode to exactly `dj-showcase`'s ride pattern (32/48/64
      beats = 1 phrase, or 1 + the 0.60 confidence bonus) on the guided run
      and exactly `mix-to-listen`'s (80/96/112/144 beats) on the none run.
      Ernest confirmed he likely picked **dj-showcase** for the guided
      build. So the entire length/pacing difference is explained by the
      **mix profile**, not the DJ format, and the ear comparison cannot
      distinguish the two. An intermediate claim made here — that the
      guided planner truncates rides to 8-12 bars — was wrong and has been
      retracted; it was profile pacing, not format enforcement.
      **The formats remain unvalidated, not disproven.** The archived/
      experimental status below is kept because neither format has ever
      been fairly tested, not because either was shown to be bad. A valid
      A/B needs a guided-adaptive rebuild holding the profile at
      `mix-to-listen` and changing only the format.
      **Resolution (2026-07-31, same day): the retraction above was itself
      an over-correction — there IS a real format bug, found by rebuilding
      guided at `mix-to-listen` and comparing.** At the identical profile,
      guided produced ride lengths of 7/15/23/31 beats (mean 29) against
      none's 63-128 (mean 82). The 8n-1 shape was the tell: both DJ-format
      exit anchors searched from `current_beat`, so `strict_exit_anchor`'s
      fallback (`build_mix_plan.py`, `guided_next_32_beat_boundary`)
      returned the *immediately next* 32-beat phrase boundary and
      `ride_beats = exit_beat - current_beat - 1` collapsed to whatever
      remained of the current phrase — as little as 7 beats (~5s) when the
      cue landed late in one. The profile's `ride_phrases_pattern` was
      never applied on either format path, so selecting a DJ format
      silently overrode the mix profile's pacing entirely. (The `-1` is
      deliberate `play_body` beat-tick semantics, not part of the bug.)
      Fixed with `format_min_ride_beats()`: both paths now search for an
      exit only after `(ride_phrases - 1) * phrase_beats` have actually
      played, mirroring the default path's `next_boundary +=` line. The
      format still decides *where* a transition may land; the profile
      decides *how long* a song plays. Rebuild confirms it — rides
      39-191, mean 83, against none's mean 82. 168/168 tests pass.
      Method note: three claims were made here in one session (format
      truncates → no, it's the profile → yes, it's the format, here's the
      line). Only the same-profile rebuild discriminated. Ride-length
      arithmetic fits several profiles equally well and should not be
      used as causal evidence again.
      **Still open:** all 15 transitions came back `guided_fallback` — zero
      expert recipes matched, because no track in this set has a verified
      chorus-exit or 8-bar intro. So guided currently contributes its
      beat-1/phrase constraints and none of the practicing-DJ recipes, and
      strict would fail closed on all 15. Whether the format helps at all
      on this library is still an open ear question. `brain/dj_formats.py`'s `DjFormat`
      gained a `status` field (`active`/`experimental`/`archived`);
      `hiphop-rnb-8bar` is now `archived` (hidden from the GUI dropdown via
      new `visible_formats()`, still selectable through `--dj-format` on the
      CLI — code kept, not deleted), `hiphop-rnb-guided` is `experimental`
      (still shown, labeled "· experimental, not ready" in red in
      `brain/web/playlist.html`). Both spec docs under `docs/dj-formats/`
      got a status banner. Real bug found alongside this: rebuilding the mix
      plan (`build_mix`) overwrote `brain/data/mix_plan.json` in place with
      no history — the guided-adaptive plan Ernest had just recorded audio
      against was already gone (never archived; `brain/data/archives/` last
      touched 2026-07-24, before this run) by the time this was reported.
      Fixed structurally, not just for this one loss: `build_mix` now
      archives whatever plan is already on disk (best-effort, labeled
      `auto-before-rebuild-{previous dj_format}`) before every overwrite —
      same pattern `clear_selection` already used. The plan actually
      recorded this session (`none` format) was manually archived as
      `recorded-no-format-2026-07-31` before this fix landed. 168/168 tests
      pass.
- [x] **Versioned DJ formats, first practicing-DJ hip-hop/R&B grammar
      (2026-07-24).** Mix feel (`dj-showcase` / `club-set` /
      `mix-to-listen`) and transition grammar are independent axes.
      `brain/dj_formats.py` registers `hiphop-rnb-8bar`; the `#mix` UI and
      `build_mix_plan --dj-format` expose it. Its source spec is
      `docs/dj-formats/HIP_HOP_RNB_8_BAR.md`. The builder enforces beat-1
      bar parity, 32-beat phrases, verified chorus/hook exits, and verified
      incoming intros; it fails closed rather than disguising a generic
      blend as expert-format compliance. All three recorded recipes are
      declarative/executable, including the 8-bar outgoing-intro loop.
      Music-free hooks require human `hook_acapella_seconds` evidence.
- [x] **Strict + guided deployment and strict pilot (2026-07-24).**
      `hiphop-rnb-8bar` remains fail-closed. The separate optional
      `hiphop-rnb-guided` format keeps every incoming cue on beat 1, promotes
      transitions to `expert_recipe` only when the same strict evidence is
      present, and otherwise records `guided_fallback` plus its reason while
      preserving tempo-safe transition selection. The current 15-track set
      builds and dry-runs in guided mode (47 events, 14 visibly labeled
      fallbacks) after recovering Party And Bullshit's missing Mixxx grid.
      A four-song strict pilot, six exact 32-beat audition clips, and the
      unverified review checklist are documented in
      `docs/dj-formats/STRICT_PILOT_2026-07-24.md`; annotations remain blank
      until Ernest confirms them by ear. 147/147 Python tests pass.
- [x] Hackathon: **finalist** (no top-3/NVIDIA). Focus now: transitions & mix quality.
- [x] **Synced-lyric timelines** — `brain/lyric_timeline.py`: LRC parsing,
      chorus-by-repetition, verse onsets snapped to beatgrid bars; SQLite
      `lyric_timelines`; wired into `enrich_set`. 17/24 coverage on current set.
- [x] **Verse tour** — `brain/build_verse_tour.py`: same song on decks 1+2,
      on-beat hard cuts verse→verse, choruses skipped. Live-validated (21 Questions).
- [x] **Control-surface research** — `docs/MIXXX_CONTROL_SURFACE.md`: the
      control API reaches ANY Mixxx control; curated catalog + 10-move vocabulary.
- [x] **Rust control layer** — `core-rust/clawdj/src/control_api.rs` (TCP
      JSON-lines client + BeatWaiter) and `gesture.rs`: brake, spinback,
      kill_swap, kill_restore, censor, stutter, fade. CLI: `clawdj ctl …`,
      `clawdj gesture …`. All live-validated against running Mixxx except
      spinback/fade (validated by construction; audible test pending).

- [x] **Rust gestures wired into plans (2026-07-14)** — the flourish
      rotation now includes `stutter_fill`/`censor_fill`, extreme-tempo cuts
      became `brake_out` exits, and the runner shells out to
      `clawdj gesture …` with graceful degradation to plain blends/hard cuts
      when the binary is missing. Live-validated: stutter fill → brake exit
      → incoming track hits. Gotcha: clap parses the parent `--port` flag
      only BEFORE the gesture subcommand.
- [x] **"Create the mix" UI page** — built in the Grok session (playlist
      editor page 2: profile presets + free-text brief + analyze/enrich +
      start); was listed here as todo — corrected per Codex's 2026-07-14
      review.

- [x] **Spinback + Rust fade audibly-adjacent validated (2026-07-14)** —
      live-ran both against a real playing deck; end states confirmed
      correct (spinback: deck stopped, scratch2_enable cleaned up to 0;
      fade: crossfader -1.0→+1.0, deck1 stopped, deck2 landed playing).
      Human ear confirmation still pending — Ernest, give these a listen
      next time you're at the board (`clawdj gesture --port 9995 spinback
      --deck 1` / `fade --from 1 --to 2 --beats 8` with a track loaded and
      playing on deck 1). `kill_swap` gesture still not a plan move —
      Python EQ ramps handle bass swaps inside fades today.
- [x] **Echo-out exit built AND live AND audibly confirmed (2026-07-14)** —
      `hands/run_mix_plan.py: echo_out_exit`. Root cause of the original
      blocker: Mixxx has NO load-by-name effect control, only
      load-by-list-position, which isn't portable across machines/plugin
      sets. Resolved with a fixed convention instead of runtime lookup —
      full writeup in `docs/MIXXX_CONTROL_SURFACE.md` § "Loading effects
      deterministically". Echo loaded, gesture fired against a real
      playing deck, **Ernest confirmed by ear** — volume fade + rising
      echo tail sounded right. **Gotcha for future setup on other
      machines**: this skin's compact 4-DECKS effects strips don't label
      which unit is which, and the "EFFECTS" tab toggles that row's
      visibility rather than opening a separate labeled rack — so match
      `ECHO_UNIT`/`ECHO_SLOT` in `run_mix_plan.py` to wherever Echo
      actually lands, don't assume a specific unit number. Currently
      `EffectUnit2`/slot 3.
- [x] **Key-adjusted blends planned and executed (2026-07-14)** — close-BPM
      key clashes now become `key_adjusted_blend` when a deterministic
      ±1–2-semitone bridge reaches the same/relative/Camelot-neighbor key.
      Plans persist the shift and target key; the runner applies
      `pitch_adjust` for the overlap and curves it back to native through
      the second half of the fade. Unknown/unfixable keys retain the old
      filtered masking blend. Loads and instrument reset defensively zero
      stale pitch adjustment. Unit-covered; live audible validation pending.
- [x] **dj_notes: persistent human DJ knowledge → plan directives, and the
      showcase mix recorded (2026-07-14, Codex session).** `Track.dj_notes`
      (new SQLite column, additive migration) holds free-text per-track
      notes that automated enrichment never touches;
      `build_mix_plan.track_directives` parses small `key=value` hints out
      of it — `cue_seconds`/`ride_phrases`/`ride_beats`/`play_bpm` pin exact
      plan values, `entry_style` (`beat_drop`/`gentle_blend`/`verse_landing`)
      swaps in a purpose-built transition technique with a verified landing
      tolerance, `opener_style` adds a tease/echo/rewind/clean-drop opener
      (new `opener_effect`+`recue` events), `full_track` lets the finale
      ride the actual remaining runtime. `mix_profiles` gained
      `smooth_opening_transitions` (brief: "smooth opening transitions" →
      first N transitions forced into long, trick-free blends). Three
      runner robustness fixes came out of actually finishing a full live
      set: `load_deck` now waits for the plan's *expected* BPM as a load
      identity barrier (a freed deck's stale bpm/position could otherwise
      pass as the newly loaded track's), `wait_for_beats`/
      `wait_for_next_beat` fall back to sleeping out the remaining musical
      time at the deck's analyzed BPM instead of raising when Mixxx's
      `beat_active` push subscription drops mid-run, and
      `ensure_deck_playing` recovers a deck that silently lost its play
      state during a preload. `brain/archive_mix_plan.py` snapshots a
      known-good plan + playlist + exact runtime source with a git-commit
      manifest; the archive labeled
      `successful-full-playback-before-obs-capture` is the exact config in
      Ernest's recorded showcase video. Playlist editor also now shows
      album + acapella/instrumental badges (useful for dj_notes picking a
      specific version deliberately).
- [x] **Fixed: dj_notes cue_seconds was being silently overridden by Mixxx's
      own auto-seek-on-load (2026-07-14).** Root cause of the "Regulate
      still blends in during the monologue" bug Ernest caught by ear. The
      dj_notes cue (19.65s, verified exact against synced lyrics — Warren
      G's literal first rapped word) WAS being set correctly, but Mixxx's
      `[Controls] CueRecall=3` preference (`SeekOnLoadMode::IntroStart`,
      `src/engine/controls/cuecontrol.cpp`) auto-seeks every freshly loaded
      deck to its own detected intro-start marker (~0.24s for this track)
      — and that seek fires on a DELAY after `track_loaded`, racing our
      manual seek rather than preceding it. Confirmed by disproving the
      obvious alternative first: `cue_point`/`cue_set` looked like the
      "real" fix (that's the persisted main-cue control) but `cue_point`
      turned out to be a read-only mirror of the track's actual Cue object
      (refreshed via `loadCuesFromTrack()`), not a writable target — direct
      writes silently reverted too. The only mechanism that reliably wins
      the race: `cue_deck()` in `hands/run_mix_plan.py` now polls
      `playposition` for up to 1.5s after the initial seek, reasserting
      whenever it drifts, until it holds steady for a continuous 500ms
      window. Live-validated on the exact real seam from the recording
      (Lil' Kim → Regulate, full `perform_transition` call, not a
      simplified repro): crossfade rode continuously from 19.65s through
      the entire ~12.6s transition to 32.34s — verse to verse, monologue
      never touched. All 60 tests still pass.
- [x] **UI/workflow polish batch (2026-07-14, evening).**
  - `scripts/start.sh` — one command: starts patched Mixxx (if not already
    up) + opens the playlist editor. Answers "what do people run first."
  - **New scan roots discoverable in the UI**: "Add music folder" input on
    the Curate page (`/api/ingest/add-root`) — previously only `HipHop`/
    `RnB` were ever configured (from the very first CLI scan weeks ago);
    `Pop`/`Rock` existed on the drive but were invisible to the whole
    system since nothing ever added them as roots. Added both now
    (+1,372 tracks). "Check for new music" itself was never buggy — it
    correctly reports 0 new once a root's fully indexed; the confusion was
    two folders never being roots in the first place.
  - **Generic OpenAI-compatible engine** for Ask the DJ brain
    (`ask_generic` in `pick_candidates.py`) — env-configured
    (`CLAWDJ_LLM_BASE_URL`/`_API_KEY`/`_MODEL`), works for xAI/Grok, local
    Ollama/LM Studio, or OpenAI itself. No longer locked to NemoClaw/H
    Company.
  - **Whole-library candidate pool** for Ask the DJ brain (`--pool
    library` / UI dropdown) — root-caused why "90s West Coast G-funk"
    returned nothing: the brain only ever searched the latest scan's *new*
    tracks, and G-funk classics were indexed weeks ago. New pool does a
    keyword pre-filter over the whole 27k-track crate (top ~700 by
    relevance) before handing candidates to the LLM.
  - **Live per-track console output** for Analyze & enrich — the backend
    already buffered a log (`enrich_log`), but only bpm/lyrics/phrases'
    *phase-level* messages reached it; per-track lines existed only as
    terminal `print()`s the browser never saw. Threaded `progress`
    callbacks through `analyze_tracks`/`fill_lyrics`/`fill_phrases` so
    every track shows up in a new scrolling `<pre>` console in the UI,
    not just a single static "Enriching…" line.
  - **LRCLIB lyric fetch robustness**: one retry on transient
    network/timeout errors, and check the first 5 search results for
    lyrics (not just `results[0]`, which can be an instrumental/no-lyrics
    entry) before giving up on a title variant.
  - **Album added to library search** (was title/artist/path only).
  - **`avoid_silence` profile flag** + new **`mix-to-listen`** profile —
    club-set redefined as "beat never stops, no hard cuts, occasional
    planned drop only" (`avoid_silence=True` downgrades the rare
    extreme-tempo hard-cut fallback to a smoother always-blending
    technique); mix-to-listen is a 4th preset for a pure listening mix
    (long-ish but variable segments favoring each song's best part, no
    showcase flourishes). No single settled DJ-vernacular term found for
    "mix to listen" — closest common terms are "listening mix" / "chill
    mix"; used "mix-to-listen" as the profile name since it's unambiguous.
- [x] **Detailed DJ-craft edit pass on the West Coast G-funk set
      (2026-07-14, night).** Ernest gave extremely specific real-time
      feedback while listening to a live run; applied by hand (see below
      for the future pipeline this points at):
  - **Bass-kill timing bug, general fix**: `perform_transition` used to
    pre-kill the INCOMING deck's low EQ at progress=0, only restoring it
    at the crossfader midpoint -- for a long transition (44 beats ≈ 28s
    on Runnin' Wit No Breaks) that's ~14s of the incoming track playing
    bassless while actively growing more prominent. Now the incoming
    deck never loses bass; only the outgoing deck's bass is killed, right
    at the handoff.
  - **New `juggle_intro` opener style**: loads a second copy of the
    opener on the other deck, chops the crossfader between them over the
    first bars (classic DJ-intro flourish), lands cleanly, plays straight
    through -- nothing skipped. Live-validated (no crash, clean end
    state); audible confirmation still pending.
  - **dj_notes written from real lyric evidence, not guesses** — pulled
    raw synced LRC lines to find exact verse boundaries rather than
    trusting memory of the songs:
    - Nuthin' But A "G" Thang: now the pinned opener, `cue_seconds=0`
      (was cutting into the middle), `opener_style=juggle_intro`.
    - Stranded On Death Row: existing Kurupt-landing directive kept;
      `ride_beats=335` added so Snoop's verse (ends at 4:02.81, "Doggy
      Dogg's done") plays in full before the next transition.
    - Lil' Ghetto Boy: `entry_style=verse_landing` at 37.230s (Snoop's
      literal first rapped line, found in the raw LRC — everything
      before it is Dre's spoken community-message intro), `ride_beats=78`
      so the verse rides through to the chorus at 82.9s instead of
      cutting off after 7 beats.
    - Gz Up, Hoes Down: `cue_seconds=8` (was starting later, past more of
      the early material), `ride_phrases=3`.
    - Tha Shiznit: `play_bpm=98.5` — was blending from an 88.3bpm
      neighbor with no deliberate tempo target; nudges it toward its
      genuinely faster character per Ernest's explicit "don't be afraid
      to run it faster than default."
  - **Real bug found while doing this**: multiple FILE COPIES of the same
    song exist in the crate (different album/compilation folders), and
    dj_notes must be written to the EXACT track_id that's actually in
    `playlist.json` — writing to a same-titled-but-different copy is a
    silent no-op (confirmed: Stranded On Death Row's first dj_notes write
    landed on a compilation-disc copy, not the one actually selected;
    `ride_beats` visibly failed to apply until traced to the wrong
    file). Any future by-hand or agent-driven dj_notes edit should verify
    against `playlist.json`'s actual track_id, not just match by title.
  - **Reordered**: "213 — Groupie Luv" moved from position 2 (crowding
    the intended chronological-ish Dre/Snoop/Warren-G opening run) to
    late, adjacent to "Dollars & Sense" (closest BPM match, 97.0→98.9).
    "Eastside LB" moved next to "This DJ (Remix Version)" (91.9→91.4bpm,
    closest match of the suggested Warren G neighbors) instead of sitting
    between Deep Cover and Lil' Ghetto Boy.
  - **DONE 2026-07-15**: `brain/mix_directives.py` — the mix-brief-to-edits
    pipeline this by-hand pass motivated. Reuses `pick_candidates.py`'s
    engine functions (`ENGINES`, `ask_h_agent`); feeds the LLM the current
    ordered track list (short ids, not real paths — `t000` style, exactly
    like `pick_candidates.build_whole_library_view`'s `id_map` pattern) with
    existing dj_notes, plus each brief-referenced track's raw synced LRC
    pulled from `lyric_timelines` (token-overlap match against
    artist/title, `_mentioned_tracks()`), and asks for
    `{"notes": {short_id: new_dj_notes}, "reorder": [short_id, ...] | null}`.
    `parse_directives()` maps short ids back to real track_ids and enforces
    the two hard rules: every id must exist in the current set (the exact
    wrong-file-copy bug above, guarded structurally — a hallucinated path
    can't even be expressed, since only short ids the model was given are
    valid), and a reorder must be an exact permutation (checked as a set
    equality + length check) — never invent or drop a track. Dry-run by
    default (`print_diff`); `--apply` writes dj_notes to
    `library.sqlite3` AND patches `playlist.json`'s rows in place directly
    — **deliberately not** a `load_crate()`/`export_playlist()` round trip,
    because `crate.json` is a lazily-synced compatibility export (only
    refreshed on scan/analyze/sync) and would silently serve stale dj_notes
    back into playlist.json otherwise; a landmine this design sidesteps
    rather than hits. Wired into the web UI: `playlist_editor.py` gained
    `ask_directives`/`directives_status`/`apply_directives` (same
    background-thread-+-poll pattern as `ask_brain`) and
    `/api/directives/{ask,apply}` + `GET /api/directives`; `playlist.html`
    got an "Interpret as DJ notes…" button right before "Build mix plan"
    (reusing the same `#mix-brief` textbox) that shows the diff and
    requires an explicit "Apply these edits" click — never auto-applies.
    Tested against the live 28-track set through a real nemoclaw call: it
    correctly grounded a verse-landing-style ask in real lyrics and closed
    the loop end-to-end, but also caught a real LLM instruction-following
    miss ("don't touch this track's bpm" → it added a `play_bpm` anyway) —
    concrete evidence for why dry-run-first is load-bearing, not
    decorative. 13 unit tests in `tests/test_mix_directives.py` (id
    validation, permutation enforcement, JSON-in-prose extraction, sqlite +
    playlist.json write correctness).
  - **DONE 2026-07-15**: `--record` flag on `hands/run_mix_plan.py` —
    toggles Mixxx's `[Recording],toggle_recording`/`status` controls
    (`start_recording`/`stop_recording` in `hands/run_mix_plan.py`,
    confirmed against `RECORDING_PREF_KEY = "[Recording]"` in
    `recording/defs_recording.h` in the patched fork) around the plan run,
    inside a `try/finally` so a crash mid-set still stops the recording.
    Never touches a recording that was already running when the plan
    started (checks `status` first). Current build has no mp3 encoder (no
    `-DFFMPEG=ON` — see `docs/BUILD_MIXXX.md`), so this records WAV;
    convert with `ffmpeg` afterward, or rebuild with FFMPEG support for
    native mp3. 4 unit tests in `tests/test_mix_runner.py`
    (`RecordingControlTests`) using a fake control object.
  - **Real bug found by ear, fixed 2026-07-15**: `juggle_intro` openers
    (`hands.run_mix_plan.perform_juggle_intro`) load a second copy of the
    OPENER track onto the other deck to juggle between, and leave it
    loaded there when the juggle ends. `build_mix_plan.py` used to follow
    the `opener_effect` event with a `recue` for deck 2 — but `recue` only
    re-seeks whatever's *currently* loaded, it can't reload a different
    track. So the first transition crossfaded back into a second copy of
    the opener track instead of the real next track — audible live as
    Ernest reported: "in the middle towards the end of Snoop's first verse,
    you DO NOT need to fade in Dr. Dre's Nuthin' But a G Thing again."
    Fixed by changing that post-opener event from `recue` to an explicit
    `load` of the real second track (`brain/build_mix_plan.py`, right
    after the `opener_effect` append) — reloading deck 2 properly undoes
    the juggle's clobber before the first transition runs. Updated
    `tests/test_mix_plan.py::test_opener_effect_and_verse_landing_cue` to
    assert `load` (not `recue`) follows `opener_effect`.
  - Same request: reordered "Tha Eastsidaz — G'd Up" (2000) from position 1
    (right after the opener) to late in the set, just before "DJ Quik —
    Dollars & Sense" (97.1→98.9 bpm bridge) — chronologically it's later
    material than the early-90s Chronic/Doggystyle-era songs that should
    open the mix. "Warren G — Regulate" naturally became the new track
    right after the opener.
  - **DONE 2026-07-16, general rule (not a one-off patch)**: default cue
    points now snap forward to the nearest actual lyric-line start whenever
    synced lyrics exist, instead of trusting the beatgrid/energy
    phrase-picker blindly. Caught live on an R&B mix's opener: Cassie —
    Me&U's default "body" cue landed at 48.21s, mid-word in "...wanna see
    if it's true" (line runs 44.26–49.00s) — the phrase-picker has zero
    lyric awareness, it just finds a high-energy beatgrid phrase. Added
    `load_lyric_line_lookup()` (reads every track's raw synced LRC from
    `lyric_timelines`, once per build) and `snap_to_lyric_line()` in
    `brain/build_mix_plan.py`: nudges a raw cue point forward (never
    backward — that would replay content the energy target already meant
    to skip past) to the next line start, within a 6s cap (gives up and
    keeps the original point if the nearest line is further than that —
    likely an instrumental stretch, where forcing a snap would drift too
    far from the intended entry). Applies to both the phrase-based
    `body`/`intro` picks and the `fraction_fallback` path (converts the
    fraction to seconds via `duration_seconds` first). Explicit dj_notes
    overrides (`cue_seconds`, `entry_style=verse_landing`) are untouched —
    a human already chose those deliberately. `cue_source` gets a
    `+lyric_snap` suffix whenever it fires, so it's visible in the plan
    JSON which cues were adjusted. Verified live: Cassie's cue moved from
    48.2053s to exactly 49.0s ("They know you're the one I wanna give it
    to"). 6 new tests in `tests/test_mix_plan.py`.
  - **DONE 2026-07-16, new opener_style: `juggle_brake_intro`**. Even
    landing cleanly on a word boundary, starting the opener anywhere but
    the true beginning has no context to arrive into — Ernest's actual
    ask, for Cassie — Me&U as opener: start from true zero, juggle against
    a second copy over the instrumental intro (before the first sung line
    at 0:19.6 — just ad-lib samples over the beat), then an abrupt
    vinyl-brake stop, rewind, and replay the cue as a false-start tease
    before actually letting the song ride. New
    `hands.run_mix_plan.perform_juggle_brake_intro`: reuses
    `perform_juggle_intro`'s beat-anchored crossfader chop against a
    second copy, then calls the `brake` Rust gesture (falls back to a
    manual volume-fade + stop if the clawdj binary is missing — same
    degrade-gracefully pattern as everywhere else), rewinds `playposition`
    back to the original cue. Dispatched from `perform_opener_effect()`
    alongside the existing two styles; wired into `track_directives()`'s
    `opener_style` vocabulary (no build-side code change needed — the
    existing juggle-clobbers-deck-2 reload logic already applies to any
    `opener_style`, not just `juggle_intro` specifically).
    Two follow-up refinements from listening to it live:
    - Originally left the deck paused/"armed" (play=0) for the plan's
      *next* `start` event to resume, matching `echo_tease_drop`'s
      contract — but that event fires after a `load` (reloading deck 2
      with the real second track), which takes real wall-clock time and
      left a dead silent gap before the replay. Now resumes playback
      immediately inside the same function instead of waiting on a later
      event. The cue point is already beat-aligned (dj_notes `cue_seconds`
      or the lyric-snapped default), so resuming the instant the rewind
      lands is already "on the beat" — no separate beat-wait needed (and
      none is available anyway: `wait_for_next_beat` needs the deck
      already playing to detect beat edges, so it can't be used on a
      stopped one).
    - The brake itself defaulted to 1.4s (tuned for `perform_transition`'s
      brake_out, a mid-mix hand-off with room to breathe) — too long for a
      tease-and-replay. New `brake_seconds` event field, default lowered
      to 0.7s, for a snappier stop with less gap before Me&U resumes;
      `perform_transition`'s own brake_out is untouched (still 1.4s,
      already validated and liked on Murder Was The Case).
    2 tests in `tests/test_mix_runner.py` (updated in place as the
    behavior was refined, not duplicated).
  - **DONE 2026-07-16: Ctrl-C during a live `hands.run_mix_plan` run left
    Mixxx's decks actually still playing** (Ctrl-C only kills the Python
    orchestrator — Mixxx is a separate process, oblivious that anything
    happened) and printed a raw `KeyboardInterrupt` traceback. `run_plan()`
    now catches it around `_run_events()`, stops both decks explicitly,
    and exits cleanly instead of unwinding as a traceback. 1 new test in
    `tests/test_mix_runner.py` (mocks `MixxxControl` + a `_run_events`
    that raises, asserts both decks get `play=0`). Recording-stop-on-exit
    behavior is unaffected — it's still in the surrounding `finally`.
  - **DONE 2026-07-16: `play_bpm` had zero effect on the opener track —
    real bug, not a data problem.** It only ever applied via
    `pick_technique`'s `incoming_bpm_target`, which fires on a transition
    *into* a track. The opener (track 0) is loaded and started directly,
    no incoming transition — so a `play_bpm` directive on it silently did
    nothing. `build_plan()` now threads `play_bpm` onto the `start` event
    as `bpm_target` when set; the runner's `start` handler applies
    `set_bpm_target()` *before* `play=1` (no audible jump after the track
    is already playing). 4 new tests (2 in `test_mix_plan.py` for the
    event field, 2 in `test_mix_runner.py` for runner behavior + the
    unaffected non-opener path).
  - **DONE 2026-07-16, R&B mix tuning**: Cassie — Me&U's default ride
    (63 beats) ended at ~37.8s — right at the start of her first chorus
    (37.18s), meaning the transition into Wall to Wall began before any of
    the chorus actually played. Extended to 128 beats (exit ~77s, the
    chorus/hook block's actual end, grounded in the real synced lyrics)
    and bumped `play_bpm=103.0` (using the fix above) since it's the
    opener — room for a bit more energy. Separately: Aaliyah — Rock The
    Boat moved from 3rd to 5th (now follows Keni Burke — Risin' To The
    Top, 94.0↔93.0bpm, a near-perfect match), and Chris Brown — Wall to
    Wall's follow-up became George Michael — Fastlove (103.6bpm) instead
    of Jane Child — Don't Wanna Fall in Love (111.6bpm) — Jane Child's gap
    from Wall to Wall's 94bpm scored 0.15 ("bpm far") and produced a
    `half_time_or_cut` hard cut, the opposite of the "blend" that was
    asked for; checked `bpm_compatibility()` against every remaining track
    before picking Fastlove (0.65, "stretchy but possible", resolves to
    `standard_blend`). Jane Child relocated to sit between Janet Jackson —
    Escapade and — All for You instead (111.6bpm nestles almost exactly
    between 115.2 and 113.5 — both score 0.90+), so nothing lost a good
    neighbor by freeing up Wall to Wall's slot.
  - **DONE 2026-07-16, follow-up round on the same mix**:
    - **Reverted Cassie's `play_bpm=103.0`** — it bled into Chris Brown —
      Wall to Wall's actual playback tempo even though Wall to Wall has no
      `play_bpm` of its own. Root cause: the transition's technique
      (`key_adjusted_blend`) includes a `sync` move, and Mixxx's
      `beatsync` resyncs the *incoming* deck to whatever the *outgoing*
      deck is really playing at — which was Cassie's bumped 103bpm, not
      her native 100. A real, generalizable gotcha: any `play_bpm` bump on
      an outgoing track can bleed into the next track via `sync`, not just
      via an explicit `incoming_bpm_target`. Cassie's ride length
      (128 beats) and everything else about the opener stayed as-is —
      only the tempo bump was wrong.
    - Reordered again: Wall to Wall → Keni Burke directly (94.0↔94.0,
      exact match — "blend Keni Burke into Wall to Wall"), moved Fastlove
      out from between them to sit between Janet Jackson — Love Will
      Never Do (103.2, near-perfect 1.004 ratio) and — Escapade (115.2,
      workable 0.65) instead.
    - Aaliyah — Rock The Boat: `entry_style=verse_landing`,
      `landing_seconds=20.24` (her actual first verse line, "Boy, you know
      you make me float"), `landing_beats=28` — a long ~18s blend that
      skips only ~2s of the intro (it's iconic, wanted to preserve almost
      all of it) while still landing cleanly at the verse start rather
      than cutting into it.
    - **New profile keyword: `apply_brief()` now maps "no hard cut" /
      "avoid hard cut" / "hard cuts sparingly" / "keep it blending" /
      etc. to `avoid_silence=True`** (previously only settable by picking
      `club-set`/`mix-to-listen` outright, no way to ask for it on
      `dj-showcase` via brief). Rebuilt this mix with
      `--mix-brief "use hard cuts sparingly, avoid abrupt endings, keep
      it blending"` (no `--order-engine`, so it only changed profile
      knobs, not track order) — all 4 `half_time_or_cut` hard cuts in
      this 18-track set (all involving the Sade — Smooth Operator /
      George Michael — Amazing tempo outliers) downgraded to
      `tempo_gap_blend`. 2 new tests in `tests/test_mix_plan.py`.
  - **DONE 2026-07-16, third round on the same mix**:
    - **Janet Jackson — Love Will Never Do (Without You)** was getting
      pulled DOWN toward the slower outgoing deck's tempo (Al B. Sure! —
      Nite And Day Dawn Mix, 91.3bpm) — the same beatsync bleed-through
      as the Cassie/Wall to Wall case, just in the opposite direction.
      Fix reuses the *other* side of that same mechanism deliberately:
      set `play_bpm` to this track's own native/analyzed bpm
      (103.17676126325088, not a bump — just re-asserting its own native
      value) so `incoming_bpm_target` is set and `sync`/`beatsync` gets
      skipped entirely (per the fix two rounds back), holding it at its
      real tempo through the transition instead of being silently synced
      down. Also `cue_seconds=0.34; ride_beats=64` to protect the actual
      first verse (0:00.34–0:36.8, grounded in synced lyrics) instead of
      whatever the phrase-picker's default landed on.
    - Closer **Janet Jackson — That's the Way Love Goes**: `full_track`,
      same pattern as `Who Am I` on the G-funk mix — plays out completely.
  - **DONE 2026-07-16, fourth round**: **Chris Brown — Run It!** inserted
    into the finalized 19-track playlist between Wall to Wall and Keni
    Burke — Risin' to the Top, replacing Rise to the Top as the direct
    follow-up (Run It! stays in the set too). Live-analyzed via Mixxx
    control API (bpm=103.18, key=Ab), lyrics/timeline/chroma fetched,
    `entry_style=verse_landing` landing on the chorus per Ernest's ask
    ("just the chorus of it").
  - **DONE 2026-07-16, fifth round**: live-run crash fix —
    `hands/run_mix_plan.py`'s `load_deck()` bpm "identity barrier" wait
    (`bpm > 0` and close to the plan's expected bpm) threw a raw
    `TimeoutError` and crashed the whole live set when preloading Run
    It! onto deck 1, most likely because Run It!'s Mixxx-side analysis
    cache hadn't fully settled yet (matches the previously-observed "no
    Mixxx beatgrid yet" lag for this same newly-added track). Wrapped
    the wait in `try/except TimeoutError`: falls back to whatever bpm
    Mixxx currently reports (or the plan's expected bpm if Mixxx still
    reports 0), prints a loud warning, and keeps the set running instead
    of crashing on one track's slow/flaky analysis. New regression test
    `LoadDeckBpmTimeoutTests` in `tests/test_mix_runner.py`.
  - **DONE 2026-07-16, sixth round — reorder + beat-phase alignment**:
    - Diagnosed "Cassie into Wall to Wall doesn't match vibe" as a real
      **key clash, not a tempo problem**: G#m→Gm is a semitone apart
      (Camelot 1A→6A, ~5 steps — about as far as two keys get). Searched
      the whole 19-track pool for the best Camelot-adjacent match to
      Cassie's 1A: only **Al B. Sure! — Nite And Day (Single Edit)**
      (Ebm/2A) qualifies. Moved it from position 18 (near the end) to
      position 2, right after the opener, at its **own native tempo**
      (91.317bpm, explicitly not bumped, per Ernest — a different, third
      copy of the same song from the 1988 album also exists but wasn't
      used since it's essentially a duplicate performance, not a
      meaningfully different track).
    - First attempt inserted Sade — Sweetest Taboo as a bridge between the
      Single Edit and Wall to Wall (also real Camelot-adjacent, 3A). Ernest
      called this out as not fitting either side — reverted: Sweetest
      Taboo restored to its original, already-validated Sade-cluster slot
      (Amazing→Smooth Operator→Sweetest Taboo→Hang On To Your Love→
      Paradise, exactly as tuned in the third round), Single Edit now
      blends directly into Wall to Wall (2A→6A, a minor-third jump —
      workable, nowhere near as bad as the semitone clash that started
      this).
    - **Nite And Day (Single Edit)**: was cold-opening on the spoken intro
      ("Can you feel it, baby?"). Per Ernest: skip that, enter once the
      beat/second chorus pass kicks in (0:40.0, verified against the
      synced lyric timeline), ride most of that second chorus pass, exit
      right as the second verse begins (0:58.2). `cue_seconds=40.0;
      ride_beats=28`.
    - **Beat-phase ("snare match") fixes — Wall to Wall→Run It! and Keni
      Burke→Rock The Boat**: Mixxx's `beatsync` phase-locks to whatever
      beat the outgoing deck is *currently on*, which one of the 4
      beats-in-a-bar that is (kick vs. backbeat/snare position) is a
      deterministic function of `cue_beat_index + elapsed ride beats`.
      Made both transitions land beat-for-beat on a **bar boundary**
      (multiple of 4) from each track's own bar-aligned entry cue, so the
      sync anchor always lands on the same kind of beat the vocal/hook
      entered on, not an arbitrary offset:
      - Wall to Wall: `cue_seconds=61.97` (verse 2 start, `cue_beat_index`
        96 — a clean bar multiple), extended `ride_beats` 43→**128**
        (96+128=224, ÷4 exact) so it also finishes the third verse after
        the chorus per Ernest's ask, instead of cutting off mid-chorus.
      - Keni Burke — Risin' To The Top: shortened per Ernest ("don't have
        to play it so long") *and* re-anchored — lands right on the hook
        (`cue_seconds=102.36`) instead of mid-verse, rides just that one
        chorus, exits right as verse 2 begins. `ride_beats=36` (a multiple
        of 4 from its own bar-aligned entry).
      - This makes task #27 (Wall to Wall→Keni Burke transition quality)
        moot — Run It! now sits directly between them, so that pairing no
        longer exists.
    - **Rock The Boat → Amazing "too rushed, sounds forced"**: root cause
      was Amazing's existing `play_bpm=128.4` (native-tempo hold) forcing
      it to its full tempo *immediately* at the start of the crossfade,
      while Aaliyah (93bpm) was still playing alongside it — a 38% tempo
      jump audible for the whole ~15s overlap. Removed the `play_bpm`
      override: with none set, `perform_transition`'s plain `sync` locks
      Amazing to Rock The Boat's live ~93bpm *for the overlap itself*,
      then `hands.run_mix_plan.settle_rate` glides it back up to its own
      native 128.4bpm right after the handoff completes (a mechanism that
      already existed in the runner, previously unused here) — gentle
      match during the blend, full energy once it's the only thing
      playing.
    - 97/97 tests still passing; verified via a full dry-run rebuild that
      every cue/ride number above landed exactly as intended (not just in
      dj_notes text — the actual generated `mix_plan.json` events).
  - **DONE 2026-07-16, seventh round**: Ernest confirmed Single Edit → Wall
    to Wall as the right pairing and asked to "take our time" matching the
    beat — extended the transition from 20 to **48 beats** (~30.6s) via
    `entry_style=verse_landing`, landing right at Wall to Wall's verse-2
    start (0:61.97). Also removed the `play_bpm=94.0` hold that had been
    added alongside it: with an explicit `landing_seconds`/`entry_style`
    already pinning the cue, a play_bpm hold would have blocked the
    runner's real `sync`/beatsync from ever firing (same silent-skip
    mechanism documented all session) — the opposite of "match the beat."
    No override now: real beatsync locks phase+tempo to Single Edit's live
    ~91.3bpm for the whole 48-beat overlap, then `settle_rate` glides Wall
    to Wall back up to its own native 94bpm right after (a small, gentle
    ~3% nudge, not a jump — same mechanism as the Amazing fix above).
    Confirmed via the actual plan JSON: `incoming_bpm_target: null`,
    `transition_beats: 48`. 97/97 tests still pass.
    Also, per Ernest: Rock The Boat → Amazing still isn't the right pair
    (not a tempo/phase issue — a vibe/style mismatch, "especially
    transitioning into it with the start of the song"). Searched the wider
    library for a genuine replacement (not a duplicate copy of a song
    already in the set); no single best answer — presented Ernest 2-3 real
    candidates with tradeoffs (Usher — Yeah!, near-perfect bpm/key but a
    different production era; Marvin Gaye — "T" Plays It Cool, more
    stylistically at home but an older-school groove; Janet Jackson —
    Rhythm Nation, same key, bigger tempo jump) — awaiting his call.
  - **DONE 2026-07-16, eighth round**: two live-tested corrections plus a
    genuine new addition.
    - **Single Edit → Wall to Wall "sounds terrible" after the 48-beat
      pre-roll experiment** — reverted. Root cause (best guess, two
      compounding issues): (1) `beatsync` is a one-shot phase snap, not a
      continuous lock — over a ~30s overlap with a real ~3% tempo gap the
      decks drift audibly by the end; (2) the pre-roll started so early
      (mid-verse-1) that a whole extra chorus played out quietly
      underneath Nite And Day before "landing" — a vocal pile-up, not a
      clean reveal. Fixed by going back to a direct load at the verse-2
      landing point (no early pre-roll) + a full `play_bpm=94.0` native-
      tempo hold (no drift risk regardless of overlap length) +
      `entry_style=gentle_blend` for a modest 24-beat overlap (up from the
      original 20, nowhere near the 48 that caused the pile-up).
    - **Wall to Wall's ride "still too long"** — trimmed `ride_beats` 128→
      **112** (drops the last two lines of the third verse), still lands
      beat-for-beat on a bar boundary from the verse-2 cue (96+112=208, a
      multiple of 4) so the beat-phase fix from the sixth round still
      holds. Run It! now enters noticeably earlier.
    - **Rock The Boat → Amazing, take 2**: none of the three round-seven
      candidates fit — Ernest asked to stay in Aaliyah's own catalog
      instead. Picked **Aaliyah — Try Again** (from the same album folder
      as Rock The Boat, `.../Aaliya (Bonus Tracks)/15. Try Again.mp3`),
      live-analyzed via Mixxx control API: **93.019bpm, Dbm** — essentially
      identical native tempo to Rock The Boat's 92.983bpm (the closest bpm
      match anywhere in this set), even though the raw key is a Camelot
      outlier from Rock The Boat's Bb major. Fetched lyrics + built its
      lyric timeline fresh (was previously unanalyzed); lands on the real
      first verse ('Baby girl, oh...', 0:20.85) after skipping just the
      opening hook, rides verse+chorus, hands off to Amazing at 1:02.74.
      Amazing's existing gentle-blend/settle_rate fix (round 6) is
      artist-agnostic and needed no logic changes, just a text update.
      Set is now **20 tracks**. 97/97 tests pass; verified via a full
      dry-run rebuild.
  - **DONE 2026-07-16, ninth round**: fixed a real directive-parsing bug,
    trimmed two more rides, and built real onset/transient waveform
    analysis — a genuinely new capability, not a directive tweak.
    - **Directive-parsing bug**: `track_directives()`'s regex takes the
      *first* `key=value` match in the whole dj_notes text. Wall to
      Wall's note had mentioned its own history ("first ride_beats=128,
      then ride_beats=112...") in prose *before* the real final directive
      — the parser silently picked up the stale 128 instead of the
      intended new value. Fixed by rewriting the note to describe history
      without embedding old numeric directives in it. Audited every other
      track's dj_notes for the same pattern (none affected) and added a
      one-off audit script (not checked in) — worth remembering as a
      general rule when editing dj_notes: never repeat an old `key=value`
      pair as prose in the same note.
    - **Cassie's ride** shortened 128→**92 beats** — Ernest wants the
      blend into Nite And Day (Single Edit) to start earlier, right at the
      middle of the first chorus (0:56.23, a real lyric line) instead of
      at its end.
    - **Wall to Wall's ride** shortened again, 112→**96 beats** — still
      too much Wall to Wall on the third try; now ends right at chorus
      2's natural boundary, no third-verse tail at all.
    - **New capability: `brain/onset_analysis.py`** (+ new `librosa`/
      `scipy`/`soundfile` deps). Ernest pushed back hard on the "keep
      `cue_beat_index + ride_beats` a multiple of 4" bar-alignment fix
      from the sixth round — rightly: that was pure arithmetic, never
      verified against actual audio, and the repeated "2nd/4th beat isn't
      matching" complaints (Single Edit→Wall to Wall, Run It!→Keni Burke,
      Keni Burke→Rock The Boat) kept surviving it. Built real high-passed
      onset-strength detection (`snare_band_onset_envelope`,
      `beat_phase_energies`) that estimates which beat-in-bar carries a
      track's snare/backbeat from the actual waveform — validated against
      a synthetic click-track with a known kick/snare pattern in
      `tests/test_onset_analysis.py` (the detector correctly recovers the
      injected snare slot; not just a plausibility check).
    - **Real finding, not a guess**: ran it on the actual library files.
      Run It! (bpm 101, live Mixxx beatgrid), Keni Burke, and Rock The
      Boat all show consistent high snare-band energy on **odd** beat
      slots (1 & 3, 0-indexed) relative to their own Mixxx-analyzed
      first-beat — a normal, textbook backbeat pattern. **Wall to Wall is
      the outlier**: highest energy on **even** slots (0 & 2) — its own
      Mixxx-analyzed beatgrid is very likely phase-shifted by one full
      beat from the convention its neighbors use, meaning Mixxx's
      beatsync (which locks generic beat-tick to beat-tick, blind to
      kick/snare identity) would always land a Wall to Wall kick on a
      neighbor's snare and vice versa — a real, structural cause for "the
      beats don't match," independent of any cue_seconds/ride_beats
      choice, since the flaw lives in the beatgrid itself, not in
      directive-level timing.
    - **First attempt at a fix was based on a wrong premise, self-corrected
      before causing real harm**: tried firing `beats_translate_earlier`
      once on Wall to Wall's deck, thinking it would shift the whole grid
      by one beat. Checked the actual persisted result afterward:
      `first_beat_seconds` moved by only ~0.005s, nowhere near one beat
      period (~0.638s at 94bpm) — realized the mistake before drawing any
      false conclusion from it. The real insight: Mixxx's beatgrid is just
      an infinite series of evenly-spaced clicks anchored at
      `first_beat_seconds` — as a *set of timestamps* it's invariant under
      a shift of any whole multiple of its own period, so "translate by
      one beat" is a structural no-op on the grid itself, not a fix.
      `first_beat_seconds` is just whichever specific click Mixxx's
      detector happened to lock onto first — arbitrary per track, not a
      universal "beat 0 = kick" anchor. So there's nothing wrong with Wall
      to Wall's *grid* to repair at the Mixxx level; the fix has to live
      in **our own cue-point arithmetic**: compute each track's own
      measured `snare_beat_offset` (already what `detect_snare_phase`
      returns) and account for it when choosing `cue_seconds`/`ride_beats`
      for a transition, so the actual audio transients land together —
      not by editing Mixxx's analysis data. **Not yet wired into
      `build_mix_plan.py`** — `phase_shift_beats()` exists and is tested,
      but nothing in the plan builder calls it yet. Next concrete step if
      Ernest wants to continue this thread.
    - **Open question, not yet resolved**: Run It!, Keni Burke, and Rock
      The Boat all *already* agree with each other on odd-slot backbeat
      phase, per this same tool — meaning the Run It!→Keni Burke and Keni
      Burke→Rock The Boat mismatch complaints are **not** explained by a
      grid-shift bug the way Wall to Wall's was. Both those pairs'
      detector confidence was also low (0.168 and 0.019/0.034 — noisy
      signal, single 90-120s window analyzed). Needs more investigation:
      either the directive-level cue_beat_index math for those specific
      transitions doesn't actually preserve parity in practice the way
      the mod-4 arithmetic assumed, or the detector itself needs tuning
      (window size / highpass cutoff / longer analysis window) before its
      verdict on this specific pair can be trusted.
    - Also, per Ernest ("I really like that... great suggestion"): the
      same-artist-bridge approach (Try Again) is strongly preferred over
      cross-artist bpm/key-scored picks — saved as
      `feedback-clawdj-same-artist-bridge` in the auto-memory system.
      Live-analyzed a second same-catalog candidate for Try Again's own
      follow-up (replacing Amazing, whose forced-feeling tempo bridge
      Ernest flagged again despite the settle_rate fix): **Aaliyah — Are
      You That Somebody**, 94.0bpm/Gm — near-perfect bpm match to Try
      Again's 93.02bpm but a real Camelot-outlier key (same distance
      class as Wall to Wall/Cassie's clash, though a third apart in pitch
      rather than a semitone). Presented alongside the earlier **Alicia
      Keys — No One** candidate (90bpm/E major, a genuine Camelot-adjacent
      key match, cross-artist) — awaiting Ernest's call between
      same-artist/weaker-key vs. cross-artist/stronger-key.
    - 102/102 tests pass (97 previous + 5 new onset-analysis tests).
  - **DONE 2026-07-16, tenth round**: Ernest decided not to keep chasing a
    third same-artist option for Try Again's follow-up ("that's enough
    that we have those 2 songs from Aaliyah") and asked to try **Toni
    Braxton — He Wasn't Man Enough** instead, bumped faster. Swapped Toni
    Braxton and George Michael — Amazing's positions in the set (a clean
    two-track swap, no other reordering):
    - **Try Again → Toni Braxton**: bpm 93.02 vs Toni Braxton's native 88
      was already workable (0.9 score) without any bump, but per Ernest's
      ask bumped `play_bpm` 88.0→**93.0** anyway — more energy for its new,
      earlier position in the set (previously it sat right before the
      closer, a wind-down slot; now it's mid-set). Key clash (Dbm↔C)
      confirmed real and not cheaply pitch-bridgeable
      (`pitch_adjust_for_blend` found no candidate within ±2 semitones) —
      same tradeoff as the Try Again/Rock The Boat pairing, accepted the
      same way.
    - **Toni Braxton → Smooth Operator**: Smooth Operator's dj_notes had
      `play_bpm=128.4` baked in specifically to match its *old* predecessor
      (Amazing, a close native match) — holding that same native tempo
      against Toni Braxton's new ~93bpm would reproduce the exact "forced"
      jump Ernest already flagged twice. Removed the hold; reuses the same
      gentle-sync-then-`settle_rate` pattern as the Amazing fix.
    - **Amazing relocated** to All For You → Amazing → Closer (Toni
      Braxton's old slot). Its own gentle-blend/settle_rate entry note was
      already predecessor-agnostic — no logic change, just a text update
      naming its new neighbor. Amazing → Closer is a big native gap
      (128.4→97.7bpm) but the profile's `avoid_silence` brief already
      downgrades it to `tempo_gap_blend` rather than a hard cut, which
      looked reasonable in the rebuilt plan without further tuning.
    - Verified via a full plan rebuild + dry run (64 events, resolves
      end-to-end) and the actual transition JSON: Try Again→Toni Braxton
      `incoming_bpm_target: 93.0`; Toni Braxton→Smooth Operator and All For
      You→Amazing both `incoming_bpm_target: None` (real sync engaged, as
      intended). 102/102 tests still pass.
  - **DONE 2026-07-17, eleventh round**: pushed further on the onset-
    analysis thread per Ernest's "keep pushing." Real progress, one more
    real bug found, one root-cause theory investigated and refuted.
    - **Refactored `onset_analysis.py`'s core model**: the original 4-slot
      "which single beat wins" design gave very low, noisy confidence
      (0.02-0.17) for Keni Burke and Rock The Boat. Root cause: a standard
      backbeat puts the snare on *every other* beat (musically "2 and 4"),
      so two of the four slots legitimately tie for the top spot — ranking
      them as 4 competing options was the wrong model. Switched to
      **odd/even beat PARITY** (mod 2) as the primary signal — same raw
      energy data, much cleaner confidence (0.23-0.51) once aggregated the
      physically correct way. Added a synthetic test
      (`test_kick_on_backbeat_flips_parity_to_even`) that swaps which
      beats carry the noise burst and confirms the detector follows the
      actual audio rather than defaulting to a guess.
    - **Investigated and refuted a settle_rate-drift theory**: wondered
      whether `settle_rate`'s post-transition tempo glide (matching-tempo
      → native) might itself break phase alignment during the glide.
      Traced the actual code path: `settle_rate` only runs *after* the
      outgoing deck has already stopped (`perform_transition` stops it
      before returning), so there's nothing else playing to be out of
      phase with by the time the glide happens — not the explanation.
    - **Applied the parity math to the real, current transitions** using
      each track's actual cue/ride directives (not assumed defaults):
      - Run It! → Keni Burke: **already aligned** (`phase_shift_beats`
        returns 0) — confirms this pairing was never a phase-parity bug in
        the first place.
      - **Keni Burke → Rock The Boat: a real, confirmed 1-beat parity
        mismatch** (`phase_shift_beats` returned 1) — the first concrete,
        data-grounded fix beyond the earlier Wall to Wall finding. Fixed
        by changing Rock The Boat's `landing_beats` 28→27: since
        `cue_seconds = landing_seconds - landing_beats*60/bpm`, shifting
        `landing_beats` by exactly 1 shifts the pre-roll's start by
        exactly one beat (flips parity) without moving the actual verse-
        landing target (still lands at 0:20.24) at all. Verified with the
        real numbers: new cue beat_index 4 (was 3) against Keni Burke's
        exit anchor 196 → `phase_shift_beats` now returns 0.
      - Run It! → Keni Burke's already-good alignment plus this one real
        fix account for 2 of the 3 originally-flagged pairs. Single
        Edit → Wall to Wall wasn't re-checked with the parity model this
        round (Wall to Wall's own grid is the confirmed outlier there,
        from the tenth-round finding).
    - **Hit the exact same stale-prose-directive bug a second time** (Rock
      The Boat's note said "the previous landing_beats=28..." before the
      real `landing_beats=27` directive — the regex grabbed the stale 28
      again). This time fixed the **root cause in the parser itself**
      rather than relying on care when writing notes:
      `track_directives()`'s `number()`/`word()` helpers now take the
      **last** regex match in the text instead of the first, since the
      real directive is always the one placed at the end by convention.
      New regression test
      `test_dj_notes_last_directive_wins_over_stale_prose_mentions` in
      `tests/test_mix_plan.py` reproduces the exact failure pattern from
      both incidents.
    - 104/104 tests pass (102 previous + 1 onset-analysis parity test + 1
      parser regression test). Verified via full rebuild + dry run that
      Rock The Boat's corrected cue lands exactly as computed.
    - **Not done yet** (all three items below are now DONE — see the
      twelfth round): full sweep of the rest of the set, wiring
      `phase_shift_beats()` into the actual build loop.
  - **DONE 2026-07-17, twelfth round**: finished both open items from the
    eleventh round, plus fixed the Sade cluster ("the group isn't working").
    - **Full 18-track parity sweep**: analyzed every remaining track (real
      onset detection, not guesses) and checked every actual transition in
      the finalized set using real plan-generated cue points. Found and
      fixed 4 more real mismatches beyond the two already caught: Cassie→
      Single Edit, Dawn Mix→Love Will Never Do, All For You→Amazing, and
      (after the Sade restructure below) Paradise→Sweetest Taboo. Each
      fixed the same way — nudge whichever side's `ride_beats` isn't
      already a hard lyric-locked cue by exactly ±1 beat, verified with
      the real numbers each time (not just "should work"). **All 16
      transitions in the finalized set now confirm `shift=0`.**
    - **Hit the exact same stale-prose-directive bug a THIRD time** while
      writing Rock The Boat's note in the previous round (already fixed in
      the parser) — no new occurrence this round since the parser fix
      from round eleven caught it silently; worth noting the fix is
      holding up.
    - **Sade cluster rebuilt from data, not just genre-typical wind-down
      hoping**: Ernest said "the group of Sade songs isn't working."
      Computed pairwise bpm/key compatibility across all 4 Sade tracks plus
      both neighbors (Toni Braxton in, Al B. Sure! Dawn Mix out). Smooth
      Operator + Hang On To Your Love pair beautifully with EACH OTHER
      (0.825, same key) but both score terribly with the surrounding mix
      (0.15-0.35 in and out) — a "great couple, wrong party" problem.
      **Paradise + Sweetest Taboo** flow much better with their neighbors
      even though they're a slightly looser pair with each other, and
      Sweetest Taboo → Dawn Mix is the single best-scoring transition
      anywhere in this stretch (0.975 — near-identical bpm, relative
      major/minor key). Cut Smooth Operator and Hang On To Your Love from
      the set entirely (18 tracks now, was 20) rather than relocating them
      — no other slot in an already-tuned 90-115bpm-centered mix fits a
      120bpm/108bpm Dm-key outlier pair. Flagging honestly: this drops
      Sade's most iconic single ("Smooth Operator" itself) for the sake of
      flow — a real tradeoff, not a free win, and reversible if Ernest
      wants the iconic-value tradeoff back.
    - Paradise (Extended Mix) has **no synced lyrics at all** in LRCLIB
      (confirmed: 0 lines) — used the phrase-picker's own energy-based
      body cue instead of a lyric-grounded one, the first track in the
      whole set without a word-boundary-aware entry.
    - **Wired `phase_shift_beats()` into `build_mix_plan.py` for real**,
      not just a standalone tool run by hand:
      - New `beat_phase` SQLite table (track_id, snare_parity, confidence,
        bpm, first_beat_seconds) + `brain.enrich_set.fill_beat_phase()` to
        populate it (depends on `phrases` already being filled, same as
        the rest of the enrichment pipeline). Populated for all 18 tracks
        in the current set.
      - `build_mix_plan.py` gained `load_beat_phase_lookup()` (same
        graceful-degradation pattern as `phrase_lookup`/
        `lyric_line_lookup` — missing data just skips the check, never
        errors) and a `cue_beat_index_cache` that `cue_fields()` populates
        every time it resolves an absolute `cue_seconds`, so each track's
        own entry beat_index is available later when it becomes the
        OUTGOING side of the next transition.
      - `build_plan()`'s main loop now runs the phase-parity check
        automatically right after `ride_beats` is finalized for every
        transition, nudging by the computed shift and printing a visible
        `[beat-phase]` message when it fires. Confirmed working with two
        new tests (`test_beat_phase_mismatch_auto_corrects_ride_beats`,
        `test_beat_phase_match_leaves_ride_beats_untouched`) using
        synthetic tracks with a deliberately engineered mismatch/match —
        not just "no warnings appeared" (which could also mean the wiring
        silently isn't running).
      - Rebuilt the real 18-track plan after wiring this in: zero
        `[beat-phase]` messages fired, confirming the manual fixes above
        already left the set in a state the automated check agrees with.
    - 106/106 tests pass (104 previous + 2 new build_plan integration
      tests). Full dry-run rebuild resolves end-to-end (58 events).
  - **DONE 2026-07-17, thirteenth round**: Ernest, understandably
    frustrated, pointed out Wall to Wall's ride was still too long after
    THREE rounds of incremental trims (128→112→96/97) that each still left
    most or all of the chorus hook playing. This time a decisive cut, not
    another small one:
    - **Wall to Wall**: ride_beats 97→**49** (roughly HALVED, not trimmed)
      — rides verse 2 and just ONE pass of the chorus hook ("They packed
      up in here wall to wall and..."), landing right as the hook repeats
      a second time instead of letting it cycle 2-3 more times. Kept the
      new value odd (49, like the previous 97) specifically to preserve
      the confirmed beat-phase parity fix with Run It!'s entry from the
      eleventh round — verified the arithmetic still holds (96+49=145,
      still odd).
    - **Jane Child — Don't Wanna Fall in Love**: was getting cut brutally
      short (39 beats / ~21s from a true-intro entry at 0:00.36 — never
      even reached the chorus). No synced lyrics exist for this track
      (LRCLIB has plain text only, no timestamps) — grounded the fix in
      the plain lyrics text (found the actual chorus wording) plus the
      phrase-picker's own energy data (its highest-scored "body" moment,
      0.842 energy, at 1:26.41 — almost certainly the chorus) rather than
      exact word-boundary timing. ride_beats 39→**185**, extending well
      past that point instead of stopping during the first verse.
    - **Amazing → closer (That's the Way Love Goes)**: flagged as an
      abrupt break — a real 24% tempo drop (128.4→97.7bpm) that the
      default `tempo_gap_blend` was only softening with a mild 20-beat
      rate-nudge, not a real sync. Added `entry_style=gentle_blend` to the
      closer's own note (same established pattern as Amazing's own entry
      and Toni Braxton→Smooth Operator): forces a longer, fully SYNCED
      24-beat overlap — real sync locks the closer to Amazing's live
      ~128bpm during the blend, then `settle_rate` glides it back down to
      its own native 97.67bpm right after the handoff. Confirmed via the
      real plan JSON: `incoming_bpm_target: None`, `transition_beats: 24`
      (was 20).
    - All three verified against the actual rebuilt plan.json values (not
      just dj_notes text). 106/106 tests still pass; full dry-run
      resolves end-to-end (58 events).
  - **DONE 2026-07-17, fourteenth round**: Ernest asked why beat-matching
    was noticeably better on the West Coast G-funk mix and whether
    something used there wasn't being used here — a real, useful diagnostic
    question, answered with actual data rather than a guess.
    - **Root cause, found by comparing the two mixes' actual dj_notes**:
      the West Coast set (29 tracks) uses `play_bpm` on exactly **1**
      track (a deliberate energy bump, not a fix) and reserves
      `entry_style=beat_drop` (hard brake, drop clean, no bridging) for
      its one genuine unfixable outlier (Murder Was The Case). This R&B
      set has `play_bpm` on **9 of 18 tracks** — half the set. The catch:
      `hands/run_mix_plan.py`'s `perform_transition()` explicitly skips
      ordinary `sync`/beatsync whenever `incoming_bpm_target` (from
      `play_bpm`) is set, to protect the deliberate tempo hold from being
      silently overwritten (the Tha Shiznit bug from earlier). The
      side effect: tempo ends up numerically correct on those 9
      transitions, but the incoming deck's *phase* (kick-to-kick,
      downbeat-to-downbeat alignment) never actually gets locked at all —
      a real, previously-unnoticed cost of the play_bpm fix pattern used
      so heavily to solve the bleed-through bug this whole session.
    - **Fix: `beatsync_phase`** — a real Mixxx control that snaps phase
      *without* touching tempo (documented in
      `docs/MIXXX_CONTROL_SURFACE.md`, previously unused in this project).
      `perform_transition()` now fires it whenever a `play_bpm` hold
      blocks ordinary sync, so those 9 transitions get both a correct,
      deliberate tempo AND real phase-lock instead of tempo-accuracy
      traded away for phase-lock. Two new tests in
      `tests/test_mix_runner.py` confirm it fires exactly when expected
      (with a `play_bpm` hold) and not otherwise (plain sync case,
      `half_time_or_cut` case).
    - **Corrected a fix from the previous round**: Ernest clarified the
      closer's entry from Amazing should NOT be bridged/synced toward
      128bpm at all — he wants a hard break (brake the outgoing deck,
      drop the closer in clean at its own native 97.67bpm), the same
      `entry_style=beat_drop` pattern as Murder Was The Case. Reverted the
      `entry_style=gentle_blend` added last round; confirmed via the real
      plan JSON that no `incoming_bpm_target`/sync is attempted at all
      now (`technique: beat_drop_entry`, moves `[brake_out, hard_cut]`).
    - 108/108 tests pass (106 previous + 2 new beatsync_phase tests).
      Full rebuild + dry run resolves end-to-end (58 events).
    - **Not yet verified live** — the `beatsync_phase` fix is a genuine,
      tested code change but hasn't been confirmed by ear yet. Worth a
      live listen on one of the 9 affected transitions (e.g. Toni
      Braxton→Paradise, Try Again→Toni Braxton) next time Ernest runs the
      set.
  - **DONE 2026-07-19, fifteenth round**: big library ingest + live scan
    progress + cross-machine portability.
    - **Live scan progress (GUI + CLI)**: the curate page polls
      `scan_state` every 750ms and displays `processed/discovered`, but
      `processed` was only ever written once at the very end — a long
      ingest sat on "0/N files" in the GUI and printed nothing on the CLI
      during tag reads. `incremental_scan()` now: marks the scan running
      BEFORE discovery (rglob over a big USB tree takes real time by
      itself), prints/records discovery progress every 2000 files, jumps
      `processed` past all unchanged (skipped) files in one step with a
      line saying how many were skipped, and prints rate+ETA while
      updating the DB every 100 files during actual tag reads. One
      regression test pins the observable contract (stdout lines +
      final `discovered`/`processed` in scan_state).
    - **Ingested Ernest's big library drop**: 41,884 files discovered
      across 6 roots — including two NEW roots registered this round
      (`Country`, `Electronica`, previously not configured) — 28,114
      unchanged (skipped, the incremental check working as designed),
      **13,766 new tracks** tag-read and indexed in ~6.7 min (~35
      files/s over USB), 0 changed, 0 incomplete. crate.json + catalog
      refreshed.
    - **Cross-machine setup (MacBook Pro ↔ Mac Mini) — new
      `brain/portable_library.py` + `docs/SETUP_NEW_MACHINE.md`**:
      partially resolves the long-standing "Cross-machine identity" next-
      steps item (the macOS↔macOS half; Linux path mapping still open).
      The library index (bpm/key, dj_notes, lyrics/chroma/phrases/
      timelines/beat_phase caches — everything expensive or impossible to
      regenerate) now travels ON the USB stick itself:
      `portable_library export` snapshots the local sqlite to
      `/Volumes/USB322FD/clawdj/library.sqlite3` (sqlite backup API, safe
      while the GUI is running); `portable_library import` MERGES it into
      any local state — fill-missing only (tracks inserted if absent,
      NULL bpm/key/energy/duration filled if present, per-track caches
      copied only where absent, roots unioned), local non-empty dj_notes
      NEVER overwritten (conflicts printed instead), idempotent on
      second run, and it refreshes crate.json afterward so the GUI sees
      the imported rows (the known crate-staleness landmine). Works
      across Macs because track identity is the absolute path and macOS
      mounts the same USB volume at the same `/Volumes/USB322FD` path
      everywhere. 5 new tests cover empty-machine import, fill-missing,
      note-conflict preservation, idempotency, and the actionable
      missing-file error. The setup doc walks the whole Mac Mini flow
      (export → clone/uv sync → mount check → import → incremental scan
      → GUI → enrichment) and states what deliberately does NOT travel
      (playlist.json working state, mix_plan.json, Mixxx's own DB).
    - Exported the fresh post-ingest snapshot to the stick (21 MB) so
      it's ready to carry over as-is.
    - 114/114 tests pass (108 + 1 scan-progress + 5 portable-library).
  - **DONE 2026-07-19, sixteenth round**: beatgrid-truthfulness experiment
    (`brain/grid_quality.py`) — run honestly, hypothesis NOT confirmed,
    recorded as such rather than wired into planning.
    - **Hypothesis**: West Coast beat-matched better because drum-machine
      G-funk has mathematically rigid beatgrids, while the R&B set's live
      drummers/vinyl rips make a constant Mixxx grid wrong at any given
      moment even when right on average.
    - **Metric v1** (fraction of onsets near grid) was invalid on real
      music — legitimately off-beat onsets (hi-hats, syncopation, vocals)
      drown the signal; ear-certified-great tracks scored no better than
      the problem tracks. **Metric v2** inverts the question (for each
      GRID LINE, is there an onset near it; windowed, so drift shows as
      degrading windows) — synthetic ground-truth tests still pass
      (exact grid=1.0, 1%-off tempo fails, half-beat phase shift reads
      misaligned; `tests/test_grid_quality.py`, 3 tests).
    - **Real-data verdict: the clean genre hypothesis FAILED validation.**
      The West Coast control group (G Thang 0.64, Regulate 0.56 — the
      ear-certified best beat-matchers) scores BELOW several R&B tracks
      (Cassie 0.89, Rock The Boat 0.84, That's the Way Love Goes 0.86).
      The metric therefore must NOT drive planning decisions yet.
    - **What the data does show**: the specific tracks in Ernest's
      specific beat-match complaints score conspicuously badly —
      Nite And Day Single Edit **0.21 misaligned**, Wall to Wall 0.38
      (min-window 0.09), Keni Burke 0.49 (**min-window 0.04** — a 30s
      stretch where almost no grid line has an onset near it, 1982 live
      band), Sweetest Taboo 0.35, Love Will Never Do 0.27, All for You
      0.29. Every transition he flagged repeatedly involves at least one
      of these. Kept as a per-track ADVISORY signal (survey saved to
      `brain/data/grid_quality_survey.json`), pending validation by ear.
    - The likely true picture is compounding causes: (1) sync disabled on
      half the R&B transitions by play_bpm holds — already fixed via
      beatsync_phase, still unheard live; (2) bigger tempo gaps than the
      88-100bpm West Coast set; (3) genuinely untrustworthy grids on the
      specific tracks above.
    - Also this round: West Coast mix archives backed up to the USB stick
      (`/Volumes/USB322FD/clawdj/archives/`), and the big-library GUI
      rescan confirmed working end-to-end (41,887 discovered, 41,880
      skipped unchanged, 7 re-read — the incremental+progress work from
      the fifteenth round behaving exactly as designed in the GUI).
    - 117/117 tests pass. **Next**: the transition preview renderer
      (backlog item #2) is now clearly the highest-value build — Ernest's
      iteration loop is currently one full live run per round of feedback;
      rendering each planned transition as a ~30s audio snippet lets him
      audition all of them in minutes and gives every hypothesis
      (beatsync_phase, grid quality, cue choices) a fast ear-truth check.
  - **DONE 2026-07-19, seventeenth round**: the transition preview
    renderer is BUILT and validated on a real mix — backlog item #2
    closed. Plus the DJ-technique playbook from outside reference, and
    smarter enrichment gap messaging.
    - **`brain/preview_transitions.py`**: renders every transition in
      `mix_plan.json` as a listenable mp3 (~12s of the outgoing track
      before the anchor, the real crossfade at the planned length, ~12s
      of the incoming from its real cue) plus an `index.html` with play
      buttons — audition a whole set's transitions by ear in minutes
      instead of one full live Mixxx run per feedback round. Faithful to
      the plan's actual numbers: cue points, ride lengths, fade beats,
      play_bpm holds (atempo, pitch-preserving like keylock), sync'd
      entries rendered at the outgoing deck's live bpm, hard cuts as
      butt splices. Deliberately does NOT render EQ/filter/flourish
      seasoning — it previews beat/tempo/cue alignment, the thing that
      keeps needing ear checks. Sequencing logic is a pure function
      (`transition_specs`) with 5 unit tests (anchor math, sync-rate vs
      bpm-target precedence, play_bpm-hold window shifts, hard-cut
      handling, graceful missing-bpm errors). **Validated end-to-end on
      Ernest's brand-new 20-track mix: 19/19 transitions rendered, 0
      failures** → `brain/data/previews/index.html`.
    - **`docs/DJ_TRANSITIONS_PLAYBOOK.md`**: pulled the transcript of
      Blakey's "The Only 5 Transitions You Need as a Beginner DJ"
      (youtu.be/my9n3W3uJDE, via `uvx youtube-transcript-api` — works
      fine as a repeatable pipeline for future videos) and mapped all
      five techniques onto claw-dj's machinery with a gap scorecard.
      Three genuine gaps identified: (1) a true volume-only
      `plain_blend` (our blends always add EQ/filter seasoning), (2)
      `bass_swap` should be a gradual ramp, not an instant kill at the
      50% point, (3) **`echo_out` as a transition exit is missing
      entirely** — and it's the standard gentle answer to exactly our
      recurring large-tempo-gap pain (works with ~10bpm gaps because
      nothing rhythmic overlaps; less dramatic than the brake). The
      32-beat phrasing discipline and "clean and simple beats
      complicated" thesis both validate existing claw-dj defaults.
    - **Enrichment gap messaging** (`enrich_set.run_enrich`): incomplete
      lines now carry actionable hints — chroma on .m4a is flagged as a
      permanent Symphonia decode limitation ("swap to an mp3 copy if one
      exists") vs phrases flagged as the known lazy Mixxx DB flush
      ("re-run Analyze in a few minutes"), with a summary line saying
      how many gaps a re-run can actually fix. Notable: the big library
      ingest brought in mp3 duplicates for some m4a-only tracks (e.g.
      He Wasn't Man Enough now has a same-album mp3 at
      `Toni Braxton/Albums/(2000) The Heat/01 He Wasn't Man Enough.mp3`)
      — swapping playlist entries to mp3 copies is now a real fix path
      for chroma gaps.
    - 122/122 tests pass.
  - **DONE 2026-07-19, eighteenth round**: first full preview-driven
    feedback round on the new 20-track R&B/pop mix — Ernest auditioned
    the rendered transitions and gave per-transition feedback; everything
    below was applied and re-rendered WITHOUT a live Mixxx run.
    - **New `brain/convert_m4a.py`**: auto-converts .m4a playlist tracks
      to .mp3 siblings via ffmpeg (same folder, same basename, tags
      copied via -map_metadata; original kept for the user to delete),
      adopts ALL per-track knowledge onto the new file's DB rows
      (bpm/key/energy, dj_notes, lyrics/chroma/phrases/timelines/
      beat_phase — same audio, so analysis carries verbatim; reuses
      portable_library's column maps), and swaps the playlist entries.
      Fill-missing semantics, never overwrites, no-op on re-run. Ran it:
      3 tracks converted (He Wasn't Man Enough, Touchin Lovin, Loving
      You) — the chroma decode gap is now fixable at the source.
    - **Reorder, driven by key/tempo data**: Entourage moved from the
      wind-down slot to bridge Love Will Never Do → Escapade — all
      THREE are in Ab, and Entourage's 106.5bpm sits exactly between
      LWND's 103.2 and Escapade's 115.2 (the rough 11.6% jump Ernest
      flagged becomes 3.2% + 7.6% steps). One move answered both his
      "should we match LWND with another song?" and "Entourage is high
      tempo/high energy" placement complaints. Back half re-arced:
      ...TWLG → Best of Me → Movin' On (both kept, Ernest liked them) →
      Sisqo (beat_drop at its TRUE start per Ernest — iconic intro;
      claimed 137bpm is suspect but grid-consistent) → If (beat_drop out
      of the outlier, industrial intro as its own statement) → Touchin
      Lovin (100) → Loving You (99) → You're Makin' Me High (92) → How
      Many Ways (78) — a descending wind-down closer arc. This also
      dissolves the broken You're Makin' Me High → How Many Ways-mid-set
      and How Many Ways → Entourage pairings.
    - **Ride/tempo directives per Ernest's ear**: LWND holds native
      103.2 and finishes verse+chorus (exit 0:43.8); Escapade lands on
      verse 1 (0:50.12) at native 115.24 and sings the full verse + most
      of chorus (ride 142); Jane Child up-tempo'd to MATCH Escapade
      exactly (play_bpm 115.24, Ernest ok'd — tempo-identical blend so
      beats can genuinely lock); All For You gets a longer 32-beat
      landing right at its verse (0:48.54) and finishes verse+chorus
      (ride 98).
    - Plan rebuilt with the **mix-to-listen** profile (what the GUI's
      build actually used, per plan provenance — NOT dj-showcase).
      19/19 previews re-rendered, 0 failures. 122/122 tests pass.
    - Deferred from this round (noted, not built): `plain_blend`,
      gradual `bass_swap` ramp, `echo_out` exit (playbook gaps);
      Loving You's phrases gap (Mixxx flush lag — needs one more
      Analyze pass now that Mixxx restarted).
  - **DONE 2026-07-19, nineteenth round** (Ernest at lunch — autonomous
    pass through his reorder ask plus the deferred backlog):
    - **Reorder per Ernest**: Rock The Boat now follows Me&U directly
      (100.0→93.0, a 7.5% step inside sync range) — its entry treatment
      is certified good BY EAR ("the drop, the drop into Aaliyah's verse,
      the chorus and some of the 2nd verse") and was left byte-identical,
      with the certification recorded in its dj_notes so no future round
      touches those numbers. Wall to Wall relocated to the wind-down arc:
      Loving You (99) → Wall to Wall (94) → You're Makin' Me High (92.1)
      smooths the descending ladder and Eb→Gm is a near-key step; no
      transition Ernest marked "keep" was disturbed.
    - **Loving You's phrases gap CLOSED**: Mixxx's restart flushed the
      m4a's beatgrid; ran `fill_phrases` against the m4a and adopted the
      row onto the converted mp3 (`convert_m4a.adopt_metadata` reused for
      exactly its purpose), then `fill_beat_phase` for the mp3. Also
      filled beat_phase for the 8 other new-to-the-set tracks — **all 20
      tracks now have full beat-phase coverage**, so the planner's
      snare-parity auto-check runs on every transition (previously it
      silently skipped the new half of the set).
    - **Gradual bass swap** (playbook gap #2): `perform_transition`'s
      bass handover is now a smoothstep ramp of the outgoing deck's low
      EQ across progress 0.35→0.65 instead of an instant kill at the
      midpoint ("gradualness IS the technique"). Incoming bass still
      untouched per the 2026-07-14 hip-hop note.
    - **Echo-out exit wired end-to-end** (playbook gap #4 — the big one):
      the runner half (`echo_out_exit`, reserved Echo unit 2 slot 3,
      ramps effect mix up as deck volume drops) already existed and was
      live-validated 2026-07-14, but NO planner path ever emitted it.
      Now: new `exit_style=echo_out` dj_notes directive (parsed in
      `track_directives`) → `build_plan` overrides the technique to
      `echo_out_exit` (4 beats, single move, no sync, no tempo bridging)
      → `perform_transition` handles the move explicitly (echo ramp,
      stop outgoing, start incoming clean; plain-fade fallback when the
      Echo slot isn't loaded in the GUI) → the preview renderer renders
      it audibly (ffmpeg `aecho` + fade tail, incoming clean, splice).
      **Piloted on You're Makin' Me High → How Many Ways** (92.1→77.9,
      the 18% closer drop where every blend bridge sounded forced).
      NOTE: needs the one-time GUI step of Echo loaded in Unit 2 slot 3
      after any effects reset — `echo_ready` readback guards it.
    - Plan rebuilt (mix-to-listen), 19/19 previews re-rendered including
      the audible echo-out at #19. 125/125 tests pass (122 + 2 runner
      echo tests + 1 planner exit_style test).
  - **DONE 2026-07-19, twentieth round**: second preview-feedback pass —
    Ernest certified transitions #02–#06 "incredible, surprisingly good"
    and #15 (If→Touchin Lovin) "VERY GOOD, almost immaculate", and asked
    what made the difference (answered below); remaining complaints
    fixed.
    - **The recipe behind the good ones** (answered from the actual plan
      data, not a guess): the certified transitions all had (1) REAL
      beatsync engaged — either full sync (no play_bpm hold, e.g.
      If→Touchin) or hold+`beatsync_phase` (the round-fourteen fix,
      heard here for the first time); (2) full beat-phase parity
      coverage (only completed for the whole set this round); (3) modest
      tempo gaps from the data-driven reorder. The complained-about ones
      each broke one leg: #17 (Loving You→Wall to Wall) had a play_bpm
      hold blocking full sync — REMOVED, now mirrors the immaculate #15
      recipe exactly; #01/#07 were parity-aligned but entering on the
      wrong COUNT-in-bar.
    - **Count-aware alignment upgrade** (`count_shift_beats` in
      onset_analysis + wired into build_plan's auto-check): parity (mod
      2, measured from audio) now combines with bar position (mod 4,
      from the beatgrid, same assumption as the ear-confirmed hand fixes
      of 2026-07-16/17); measured parity wins on conflict. On rebuild it
      auto-nudged TEN transitions — including exactly the two Ernest
      flagged for count mismatch (#01 Me&U→Rock The Boat, #07
      Entourage→Escapade). 4 new tests.
    - **Sisqo's 137bpm is REAL** — librosa's independent estimate agrees
      (136), so no grid repair; it's a genuine outlier with no honest
      blend partner in-set. Per Ernest ("hard cuts sparingly... blend
      them together"), the second hard cut (Sisqo→If) became an
      **echo-out exit** — break in (kept, his call), echo tail out, If
      enters clean at its true start (its beat_drop entry directive
      removed).
    - **You're Makin' Me High extended** per Ernest: rides from 0:56.85
      to ~3:28 (most of the song, out during the final vamp, ride 200);
      echo-out pilot kept — preview's abruptness was largely the
      too-early exit.
    - **Bridge candidates found for the two hard spots** (library search,
      presented to Ernest): Aaliyah — Are You That Somebody (138.1bpm,
      0.8% from Sisqo's 137) could blend AFTER Sisqo; The-Dream —
      Rockin' That Shit (78.0bpm, 0.1% from How Many Ways) could sit
      before the closer. Both would need enrichment + his taste call.
    - 19/19 previews re-rendered; 129/129 tests pass.
  - **DONE 2026-07-19, twenty-first round**: Mya's own album version in,
    Are You That Somebody inserted (Ernest's picks), plus the first
    LIVE beatgrid repair.
    - **Mýa — It's All About Me (1998 album copy)** replaces the
      Sisqo-comp copy — IDENTICAL recording (264.9s both), so lyrics/
      timeline/chroma transferred verbatim. Crucial find: Mixxx analyzed
      this copy at **94/Gm** where the Sisqo copy read 137/D — the same
      swing groove genuinely flips Mixxx's detector between 2/3-related
      grid interpretations. Phrases/beat_phase NOT transferred (they
      were 137-grid-based and would poison the beat math).
    - **First live beatgrid repair via the control API**: Are You That
      Somebody's grid (138.05, the same 3/2-family misread) was pulled
      down with `beats_set_twothirds` → 92.04, confirmed via readback —
      putting it in the same grid family as Mya's 94 so the two decks
      genuinely sync (2.1% apart). The long-backlogged "grid repair from
      enrichment" item now has a proven manual recipe.
    - New chain: Movin' On → (Ernest's certified break) Mýa — It's All
      About Me → **real blend, 0.703 score** → Are You That Somebody
      (verse landing at 'Boy, won't you pick me up at the park', 1:24.3,
      timeline built fresh from LRCLIB) → echo-out → If. The set is 21
      tracks now.
    - **macOS Unicode landmine documented the hard way**: the Mýa path
      uses decomposed NFD ("y"+combining accent) on disk; a hand-typed
      NFC path silently created phantom cache rows and `apply_analysis`
      updated ZERO rows without erroring. Cleaned up by re-homing all
      cache rows onto the NFD track_id and patching bpm/key directly.
      Rule: always fetch track_ids from the DB/playlist, never retype
      paths with accented characters.
    - 20/20 previews re-rendered, 0 failures; 129/129 tests pass.

  - **DONE 2026-07-19, twenty-second round**: live crash on the new
    Mya→Aaliyah chain, root-caused and double-fixed.
    - **Crash**: `RuntimeError: verse landing missed (expected 84.270s,
      Mixxx reports ~76.6s)`, twice, deterministically. Root cause in the
      log's own words: `anchoring on [Channel2] beat (137.00 BPM)` — when
      Ernest's live Mixxx loaded Mýa's copy it re-analyzed it onto the
      **137 grid**, not the 94 the muted-deck read had given (the same
      swing-groove detector instability), so ride/fade beat math built
      for a 94 grid ran on a 137 deck and the pre-roll fell ~7.7s short.
    - **Fix 1 — repaired Mýa's grid live** (`beats_set_twothirds`,
      137→91.33), after first catching a stale-readback trap: an
      eject+reload cycle briefly reported 90.0 (the previous deck
      value); a 20-second settle-and-watch confirmed the real persisted
      grid was 137 before repairing. Library/playlist/dj_notes updated
      to the 91.33 grid (ride 135 beats); Mya (91.33) ↔ AYTS (92.04)
      are now 0.8%% apart — a genuine full-sync pair.
    - **Fix 2 — landing misses no longer kill the set**: the hard
      RuntimeError in `perform_transition` is now a loud warning + a
      snap of the deck to the intended landing position — one audible
      jump on one transition instead of a dead stage. Same softening
      philosophy as the load_deck bpm identity barrier. Regression test
      added.
    - 130/130 tests pass; plan rebuilt (#14 Mya→AYTS now scores 0.748);
      20/20 previews re-rendered.
  - **DONE 2026-07-19, twenty-third round**: Cassie→Al B. Sure! (album)
    →Rock The Boat chain built; a real bug in that build broke Cassie's
    opener and got fixed same-round; plus four more live-feedback fixes.
    - **Cassie → Al B. Sure! (album, 91.6bpm/Ebm) → Rock The Boat**
      chain built per Ernest's pick from the earlier bpm/key search.
      Cassie's ride extended to reach the requested exit point.
    - **Broke, then fixed, Cassie's opener in the same round**: extending
      the ride by moving `cue_seconds` from 0 to 19.57 (to skip to the
      first verse) silently dragged the ENTIRE `juggle_brake_intro`
      juggle/brake/rewind mechanism into the middle of the song with it
      — `cue_seconds` on an opener is both the load position AND the
      exact point the juggle rewinds to and resumes from, not just "where
      the ride starts counting." Ernest caught it immediately by ear
      ("the beginning sounds terrible... don't mess up Cassie's
      verses"). Fixed by reverting `cue_seconds` to 0 and reaching the
      same intended ending purely via `ride_beats` (0→207, auto-nudged
      to 208 for count parity) — same technique, computed from the
      correct baseline. Recorded as a permanent rule in
      `docs/DJ_STYLE_GUIDE.md`.
    - **Echo-out exit's real bug, found and fixed**: Ernest's complaint
      ("it just leaves silence, we want to keep the beat going") was
      correct — the original implementation rang the echo tail to full
      volume-zero, THEN stopped the outgoing deck, THEN started the
      incoming one: fully sequential, a real gap of dead air. Redesigned
      `echo_out_exit()` to take an optional `to_deck` — the incoming
      deck now starts playing and the crossfader moves DURING the same
      ~1s ramp, so something is always audible; the plain-fade fallback
      (no Echo loaded) got the identical fix. The opener-tease use
      (`echo_tease_drop`, no `to_deck`) is deliberately unchanged — that
      context wants a real brief silence before replaying the same
      track. New regression test asserts no point in the write sequence
      has both decks silent at once. Preview renderer updated to match
      (crossfade instead of splice for echo-out).
    - **Movin' On → Mya blend confirmed real** (bpm 0.9% apart) — Mya's
      `entry_style=beat_drop` removed, letting the default technique
      picker choose a genuine blend instead of a hard cut, per Ernest's
      explicit "don't use the brake/stop" ask.
    - **Mya's ride extended** to verse 1 → full chorus 1 (both internal
      repeats) → verse 2 → full chorus 2, exiting before the closing tag
      line, per Ernest's spec.
    - **Don't Wanna Fall in Love → All For You, real bug found**: All
      For You's own dj_notes literally said "beatsync_phase aligns the
      beat" as justification for holding it at its own native 113.5 —
      but Jane Child is deliberately held at Escapade's bumped 115.24,
      so the two decks sat 1.7% apart in tempo for the ENTIRE 32-beat
      overlap (phase-only sync doesn't hold tempo matched, only snaps
      phase once) — exactly Ernest's "snares not matching" complaint.
      Removed the hold; real full sync now locks both tempo and phase to
      Jane Child's live rate, `settle_rate` glides back after — the same
      recipe as the "almost immaculate" If→Touchin transition. Confirmed
      via the real plan JSON: `incoming_bpm_target: None`.
    - **Repeated the stale-prose-directive bug in a new shape** while
      writing the All For You fix note: described the OLD removed value
      as literal text ("the play_bpm=113.5 hold was wrong") with no real
      trailing directive for that key — since it was now the ONLY match
      in the text, the parser (correctly, per its own last-match rule)
      read it as live and the hold silently came back. Caught by
      re-checking the rebuilt plan's JSON rather than trusting the note
      text was right, fixed by rewording to avoid the literal
      `key=value` shape anywhere except the real trailing directives.
      Worth remembering as a durable rule: never write `key=value` in
      prose for a key being discussed but not set, in ANY dj_notes.
    - **How Many Ways researched, not moved**: fresh library-wide search
      confirms The-Dream — Rockin' That Shit (78.0bpm, 0.1% off) is the
      ONLY genuinely close-tempo match anywhere in the library — same
      track flagged for a different slot earlier and left as an open
      question pending Ernest's call, now that the echo-out fix may make
      the existing exit work without relocating anything.
    - 131/131 tests pass (130 + 1 no-silence-gap regression); plan
      rebuilt; 21/21 previews re-rendered, 0 failures.

  - **DONE 2026-07-19, twenty-fourth round**: six ear-feedback fixes plus
    a new ear-override directive.
    - **New `trust_ride_beats` directive**: locks a human-certified ride
      length against the beat-phase auto-nudge. Needed because the
      nudge's snare-parity input can be a near-coin-flip (LWND's
      confidence is 0.015) — when the ear says the count is off by one,
      the ear outranks the measurement. Parser + build_plan gate + test.
    - **LWND → Entourage count fix**: ear said "perfect beat match, wrong
      count by 1" at the auto-nudged 75 — shifted to 76 and locked with
      trust_ride_beats. Direction of a one-count error isn't knowable
      from data; if still off, the documented fallback candidate is 74.
    - **Entourage → Escapade**: removed Escapade's play_bpm hold (the
      "hit at real tempo instantly" hold left the decks 7.6% apart the
      whole overlap — the exact un-beat-matched complaint); real full
      sync now slows Escapade to Entourage's live tempo for the blend,
      settle_rate glides it back to native after, landing lengthened
      24→32 beats per "blend starting earlier". Ernest explicitly ok'd
      the slow-down-then-restore shape.
    - **AYTS → If**: echo-out exit dropped (Ernest disliked the abrupt
      end); plain synced blend instead. If now cues onto its hard
      industrial instrumental 8 beats in (4.836s, skipping the very
      beginning per Ernest) with ride reduced by the same 8 beats
      (187→179) so the ear-certified "almost immaculate" exit anchor
      into Touchin, Lovin lands on the exact same beat index; locked
      with trust_ride_beats.
    - **Al B. Sure! (album) → Rock The Boat**: ride cut 122→40 (~26s) —
      exit right after the first part of the chorus per Ernest. Flagged
      as approximate: no synced lyrics exist for this exact copy.
    - **You're Makin' Me High**: entry moved to the instrumental
      beginning, 8 beats in (5.326s), keeping the most-of-song ride
      (311 beats to ~3:28).
    - **YMMH → How Many Ways**: echo-out replaced with the explicit ask —
      HMW cues at 0:41, `entry_style=gentle_blend` forces a fully-synced
      24-beat overlap (HMW sped ~18% up to meet YMMH, Ernest's explicit
      call), then settle_rate glides it back to its native 77.9 ballad
      tempo as the closer plays out.
    - All values verified against the rebuilt plan JSON (not note text).
      132/132 tests pass; 21/21 previews re-rendered.
  - **DONE 2026-07-20**: added `full_track` to How Many Ways — it's the
    closer now (Al B. Sure! album/Rock The Boat/AYTS reorders since
    pushed it off the old closer slot), so it needed the flag explicitly
    re-added to play out completely rather than a fixed duration.
    Confirmed via the rebuilt plan's `finale` event: `play_to_end: True`,
    `seconds: 247.1` (the real remaining length). 132/132 tests pass.

## Next steps (roughly in order of value)

1. **Human audible confirmation for spinback/fade** — echo-out is
   confirmed (above); spinback and fade are still only technically
   validated (correct end states via readback), never confirmed by ear.
   Quick listen next time Ernest is at the board.
2. **Transition preview rendering** — ffmpeg-stitch each planned transition
   into a ~30s snippet for offline audition (`brain/preview_transitions.py`).
   The tightest iteration loop on mix quality; no Mixxx needed.
3. **Phase-align hard-cut experiment** — A/B `beatsync_phase` on ordinary
   hard cuts. Do not silently add it to verse tour: that path was already
   live-validated with native-tempo, quantized cuts because phase-pull can
   move a lyric cue. Promote only after an audible test proves the pre-roll
   and cue semantics.
4. **whisperX fallback for unsynced lyrics** — recurring gap (7/24, then
   8/22 in the next batch — some tracks LRCLIB just doesn't have synced
   lyrics for, mostly deep-catalog G-funk/West Coast cuts). Forced
   alignment (whisperX or similar) against the plain lyrics + the actual
   audio file generates real timestamps offline, no LRCLIB dependency.
   Real effort (new dependency, GPU/CPU cost, a new pipeline stage) —
   still backlogged, not started.
5. ~~**Generic OpenAI-compatible engine**~~ **DONE 2026-07-14** — see above.
   Original text kept for context:
   covers xAI (Ernest has a key), local Ollama/LM Studio, and hermes with one
   client + base-URL/model config. NemoClaw/H engines stay while credits last.
6. **Typed Rust control namespace** — codegen `controls.rs` from
   MIXXX_CONTROL_SURFACE.md so the board is compile-time-checked.
7. **Cross-machine identity** — relative-path track ids + per-machine roots
   (Linux mounts differ; macOS↔macOS already works — see HANDOFF). Optionally
   keep a `library.sqlite3` copy on the USB itself.
8. **Grid repair from enrichment** — auto-fire `beats_set_halve/double`
   when detected BPM is 2x/0.5x its genre-neighborhood median.

## Known gotchas (short list; details in HANDOFF)

- Mixxx persists deck-analysis (bpm/beatgrid) to its DB **minutes** late;
  clean quit doesn't force it. Re-check later or Analyze via GUI.
- AirPlay routes die silently when idle ("zombie route") — re-pick the
  HomePod in Control Center + relaunch Mixxx before any real run.
- `hai_agents` auths via `~/.holo/.env` on this Mac; NemoClaw needs Docker
  Desktop + `openshell forward start --background 8642 hermes`.
- Verse cuts must NOT beatsync (phase-pull fights the lyric cue).
- LRCLIB lyric cache entries predating 2026-07-13 lack `synced_lyrics`;
  timeline builder force-refetches those once.

## 2026-10-22 — next pairing audition, Sorry (unheard)

Live vol-02 is still M, SHA `42a74d4c63e855c3a12474083859d3b5dc63ce8cad68e8d299858c9f6185bdbe`; Janet N is approved but not installed. Prepared private `Data/claw-dj-candidates/rnb-cooldown-mix-vol-02/audition.10-22-sorry-pacifico-ghetto.json`: Pacifico → Sorry → Ghetto, two 32-count gentle standard blends, native pitch, no filter exit/inferred snare jump. Sorry cue exactly 0:00, outgoing fade 166.209–185.409s to avoid its quiet outro. Pacifico cue/fade anchor and Ghetto cue pinned. Timing pins are not human approval; energy/vibe, vocal overlap, harmonic fit and count alignment remain unheard. No model review requested. Full mini and both audition dry-runs plus fake-control real-runner execution/cleanup passed, real sockets forbidden. No live playback/install, plan/playlist/note/lock mutations or commits. Source and checks retained privately; keep one audition/verdict round at a time. SWV → 112 at 36 counts still awaits ear.
