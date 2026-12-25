# Backbeat/count decisions and strict cue verification — 2026-10-23

## Accepted request and authorization

Source: Ernest's Desktop transition logs dated October 17, 20 and 22, followed
by these explicit messages:

> back up , skip audition, just build tghe plan please

> just go ahead and implement the .py changes as well and we'll test after the fact later when i'm back

> i'm just gonna run the current mix; we'll do the audtion testing later, just implement the change already it's ok

Keep Maxwell Sumthin' Sumthin' -> The Urban Theme together. Preserve existing
approved musical recipes, do not invent a millisecond nudge or listening
approval, and do not interrupt the current run. The authorization waives a
live audition before implementation/preparation, not truthfulness about sound.

## Contract

- BG1: An ambiguous count choice must not automatically become a whole-beat
  ride adjustment, cue displacement, or inferred snare_align jump. This applies
  to ordinary and mixed double-time grids. Keep count1_verified=false; distinguish
  unresolved bar position from a measured snare parity.
- BG2: Weak reads must not trigger a guessed whole-beat ride correction. Explicit
  existing human snare_align directives and trusted recipes remain authoritative.
- BG3: A new load may explicitly request cue_tolerance_ms in (0,250], finite and
  not boolean. Omitted/None retains legacy playback behavior and call arguments.
- BG4: Strict verification requires a stopped deck, temporarily disables
  quantize, verifies the source position holds, restores quantize on success or
  failure, and checks again after engine settlement. A 600 ms miss cannot be
  called verified under a 20 ms tolerance. Invalid tolerances are rejected before
  a full-run or audition connection. No guessed beat jump or nudge is substituted.
- BG5: A strict cue failure does not start the incoming deck. The full runner
  stops/neutralizes both decks; audition cleanup remains mandatory. Persistent
  loss of the control connection cannot guarantee a successful stop.
- BG6: An actively running plan and its inputs are not replaced. Prepare a full
  candidate separately, preserving all original recordings, approved cues,
  source fade anchors, transitions, exclusions and skip handoffs outside the
  explicitly changed entry. No generic rebuild, playback or render is required.

The runtime runner/onset helpers are conventional dependencies, not newly
adopted generated dev units. Managed source requirements were updated in
prompts/brain/plan_mix_build_Python.prompt and
prompts/hands/audition_transition_Python.prompt. Deterministic PDD intent planning
ran with ID safe-backbeat-decisions-and-verified-cue-starts--ae7843fe; no model
apply/sync, generated story contract or semantic certification is claimed.

## Findings and limits

The legacy count helper assumes grid beat0 is count1; when the snare parities
conflict, +/-1 can both satisfy parity. The planner now withholds that ambiguous
choice instead of merely labelling a guess while executing it. The legacy pure
math helpers remain available unchanged; the planner gates their application.
This is not a new reliable musical downbeat detector. Even an unambiguous
snare/grid result is not independent proof of count1.

Legacy cue verification accepts about one second of error. An in-memory
reproduction accepted 9.7274s requested / 10.3274s observed as verified.
New strict verification fixes that contract for explicitly opted-in loads,
without retroactively changing approved starts (e.g. Say I requested0.000s,
observed about0.37s in the accepted audition). The exact engine behavior of a
new strict file-head start remains to be tested live, including after beatsync.

## Implementation and evidence

- brain/build_mix_plan.py: withhold ambiguous ordinary/double-time and weak-read
  whole-beat corrections; do not reintroduce them as inferred snare_align.
- hands/run_mix_plan.py: opt-in strict cueing, event propagation, preflight and
  fail-closed cleanup; default legacy behavior retained.
- hands/audition_transition.py: validate and forward the explicit load tolerance.
- tests/test_alignment_safety.py: new fake-control regressions. Existing valid
  tests were retained. Baseline105 tests passed; seven selected suites now pass
  211 tests. The new tests failed on the pre-fix implementation.
- Existing Q verification: all eight recent approved seam control sequences still
  match their heard miniatures, and the full812-event fake-control run passes.

Backup before edits:
Data/claw-dj-backups/rnb-cooldown-mix-vol-02/build-R-2026-10-23_081400/
(plan/state/journal snapshots plus copies of the already-dirty source files).

Full UNHEARD candidate:
Data/claw-dj-candidates/rnb-cooldown-mix-vol-02/mix_plan.10-23-R-maxwell-file-head.json
SHA256 48c65efe0acb0dc22b23473362068f085727f63cad5c5d9c44fa3619bc9593c4.
Only two execution events differ from Q: The Urban Theme preload requests0.000s
with strict20ms verification; its own body183->199 compensates the16-grid-beat
earlier entry and retains outgoing source139.254464s/grid232 into Marvin Gaye.
All269 transition events and all31 active saved pair audition recipes remain
unchanged. Full dry-run and fake-control simulation pass. Active Q and all plan
inputs remain unchanged because Ernest started the current full mix. Pending
note/order intent is saved beside the candidate, NOT marked human-approved or
installed. Apply plan-only notes/lock and current revisions after the stream if
this candidate is promoted. Do not blindly run an old installer.

## 2026-10-29 follow-up — three installed source-time repairs

The October23 Maxwell candidate was never installed; the current artifact
still requested9.7274s. Ernest requested repair of only109/159/235 from the
Desktop October22/28 logs. These now opt in to measured source-time starts:
tempo-only sync while stopped, strict original cue, source-clock outgoing
anchor, and actual settled source-phase verification before the fade. A full
beatsync after play can seek to another grid tick and invalidate inferred
parity. Joe's75/154 grids need real75/77 cadence normalization. New Edition
and the exact Lloyd I Want You Remix remain98-grid recordings; no re-grid or
version swap was justified by the measured windows.

All266 other audition setups/events and all31 prior note records are unchanged.
The three new repair notes are agent-authored, pending live listening. The
shared path rejects bad source clocks, weak evidence, a wrong tempo multiplier,
an out-of-window blend and a >30ms start miss. It does not establish count1 or
erase existing approved jump/nudge recipes. See the accepted October29 intent,
matching story/prompts and tests/test_measured_backbeat_start.py. No generic
Build, real playback, library/grid write or commit accompanied this repair.


Live-clock correction (2026-10-29): audition109 failed at +32.3 ms against the
unchanged 30 ms limit. Local Mixxx enginebuffer.cpp sets playposition updates
at 15 Hz (about67 ms); bpmcontrol.cpp updates beat_distance on each audio
callback. Do not launch or verify a millisecond start using the display slider.
Require exact first_beat_seconds on both measured models; unwrap the callback
phase with the coarse beat number and that grid origin. Timestamp each phase
read and project both deck samples to one instant before comparing. Reject
invalid/stale clocks or excessive read latency. Preserve the 0:00 source head
and wait until its first grid tick before checking phase; never seek past it.
The 30 ms guard, three pairings/cues, gentle fades and all266 other audition
recipes are unchanged. CueVerificationError prints a concise CLI error and
uses the existing stop-both-decks cleanup. Live listening remains pending.


Human-approved launch timing (2026-10-29): Ernest kept109 and159, then
approved the private235 one-count-later comparison and requested the entire
current mix ready for run_mix.sh. Preserve all268 other audition recipes.
An optional approved_launch_delay object on backbeat_start records beats=1,
author=human, approved=true and a nonempty quote. Reject missing approval,
bools, larger/arbitrary offsets or agent approvals. Add exactly one outgoing
real musical beat to the existing next-start result (including its normal
next-cycle choice), without altering the original cue, detector phases or
confidence. Verify phase against that explicitly heard target with the
existing30ms guard. Label it human-approved launch/error-vs-heard-target,
not a newly measured snare identity. No after-start seek, full/phase sync,
rebuild, reorder or hidden fallback. Absent approval metadata preserves all
existing behavior. Keep exact provenance and pending/approved states.


Deadline-based start scheduling (2026-10-30): full-run109 stopped with+38.8ms
against the30ms limit. A synchronous poll that first sees position>=launch
already starts late. Project each timestamped outgoing source sample to the
current host time before selecting the next approved phase. Refresh the host
launch deadline ahead of time, estimate command delivery from half a bounded
preflight control-write round trip, then wait/send Play without blocking TCP
reads in the final interval. Reject excessive write latency or scheduler
stalls before play; retain post-start phase/tempo checks, original cues,
quantize restoration, source-window bounds and30ms limit. No post-start seek
or new inferred count correction. Keep109/159/235 approvals and all plan
artifacts byte-identical. Test transport writes, engine queuing, callback
phase sampling and multiple launch positions, not only instantaneous writes.
Full CLI CueVerificationError should exit with a concise stopped-safely
message using existing cleanup, without a traceback. Validate --start-at109
against this actual plan; it restarts the outgoing song from its cue and then
continues the remaining original event sequence. No automatic live playback.


One silent relaunch after a small measured miss (2026-11-01): full-run event
331 stopped at +37.2 ms. Play was sent 1.3 ms before the deadline, and the
Play request itself took 25.1 ms, so the snare was about 37 ms late. Half of
the fast quantize-write round trip cannot predict that slower Play. When the
first phase check misses by at most 80 ms and the incoming deck is still
silent, stop it, put the original cue back, and send Play once more on the
next legal snare. Add the measured lateness to the command lead, clamped to
-20..+80 ms, and remember that extra lead for later measured starts in the
same run. A second miss, a miss larger than 80 ms, a deadline miss before
Play, or a jump after quantize is restored still stops the mix. Keep the
30 ms guard, the original cue, and no seek after a start that is allowed to
continue. Do not change plan bytes, cues, or the 109/159/235 approvals.
No automatic live playback.

Tight measured window on the silent retry (2026-11-02): Joe — And Then... →
Joe — Sweeter Than Sugar stopped after the relaunch. The 32-beat fade already
ended inside a 30s measurement, and the next snare is one 2-beat cycle later,
so the fade tail crossed window_end. The first start still refuses a blend
outside that window. The one silent relaunch may extend the fade by at most
one real backbeat cycle past window_end. A larger slip still stops the mix.
No automatic live playback.

## 2026-12-23 follow-up — why a blend was sometimes one count off, and the two guards

Ernest, 2026-12-23: "sometimes our backbeat matching is great, and sometimes
it's not ... just a few cases where it's off by 1 count and it's just so
close. Please investigate the reasons why and both suggest and implement a
fix." He also allowed Mixxx to be used for the investigation.

### What was measured

Silent trials on the installed Mixxx (2.7.0-alpha build of 2026-07-15), both
channel faders at zero, using the runner's own load, ride, anchor, play, sync
and jump code on real seams of `hip-hop-anthology-vol-01`:

- **The start sequence is exact.** 112 of 112 starts whose incoming song was
  parked on its cue landed on the planned beat, to within 0.03 of a beat. That
  includes ordinary pairs, a double-time grid on either side, and the planned
  one-beat jump sent 0, 0.03, 0.1, 0.25 and 0.6 s after the sync. The 0.6 s
  pause added on 2026-12-21 changed nothing and is removed.
- **The parking was not.** About one load in forty (2 of 114, then 2 of 122
  different songs loaded in mix order, then 8 of 70 in a tight reload loop)
  left the incoming song somewhere other than its cue. Each time it was parked
  exactly one grid beat earlier, and each time the start then came in exactly
  one beat off.
- **Cause.** When Mixxx finishes checking a freshly loaded track it re-seeks
  the deck to its own intro marker (`CueControl::trackAnalyzed`), unless the
  deck has already left the seek-on-load position. Our cue seek is queued for
  the next audio callback. If the re-seek arrives inside that window it
  replaces ours. With quantize on, the marker is snapped to the nearest grid
  beat. For a song whose first beat sits more than half a beat into the file,
  that is the beat before grid beat 0: one beat before a cue on beat 0.
  Timeline of one case: seek to 0.5973 s at 69.5 ms, deck found at -0.0626 s
  at 138 ms, never corrected.
- **Why it went unnoticed.** The non-strict check accepted any position within
  `max(0.2% of the track, 1 second)` of the cue. The 2026-07-14 re-assert loop
  was written for this very race and only fired on misses larger than that.
  The run log even printed it: `cue 0.60s verified at -0.06s`.
- **How exposed a plan is.** 88 of the anthology's 122 cues, 99 of Hip-Hop
  Sunday's 166 and 185 of R&B vol. 2's 271 are inside the first second of the
  file. A third of the anthology's songs (33) have a first beat more than half
  a beat in, so for them a lost race is a whole beat.
- **An approved start that was the rare case.** Say I (Clean) with a 0:00 cue
  parks at 0.000 s in 28 of 30 loads and at 0.3686 s (its intro marker, grid
  beat 0) in 2 of 30. The audition Ernest approved on 2026-10-22 logged
  `cue 0.00s verified at 0.37s`: the rare one. Left as it is; see "Not done".

### Contract

- LC1 (replaces the non-strict half of BG3). A cue given in seconds is parked
  within 12 ms of the request. The runner keeps putting it back until it holds
  for half a second. If it never holds it warns, states the real position and
  carries on: it still never raises, never touches quantize and never stops a
  mix over a cue. A cue given as a fraction of the track keeps the loose check.
  The strict opt-in (`cue_tolerance_ms`, BG3 to BG5) is unchanged.
- LC2. After every ordinary synced start (play, sync, any planned jump, any
  millisecond nudge) and before the fade moves, the runner reads both decks on
  Mixxx's own grid (`beat_prev`, `beat_next`, `beat_distance`, checked against
  the coarse slider) and works out which beat the incoming deck came in on.
- LC3. When that is a clean whole beat away from the plan, the incoming deck is
  jumped back onto it while the crossfader is still fully on the outgoing
  side. A measurement that is not a clean whole beat, further than four beats,
  taken with unlocked tempos or too slowly is reported and left alone.
- LC4. The planned fade anchor is trusted only after a plain ride under the
  runtime bar guard; whole bars are not a slip. After a skip, a same-song
  handoff, a tempo ramp, a listener-locked ride or a fill that plays out beats
  before the anchor, only the start itself is judged. A measured start
  (`backbeat_start`), a cut, a tempo-bridge hold, an intro loop, a layer and an
  FX handoff are not judged at all. A cue that is not on a grid beat is not
  judged.
- LC5. `--landing fix|check|off`, `CLAWDJ_LANDING` and a per-transition
  `"landing"` field choose the behaviour; `fix` is the default. Every judged
  start writes one line to a run log under `brain/data/runs/` (or
  `CLAWDJ_RUN_LOG_DIR`; `CLAWDJ_RUN_LOG=off`), so a blend that sounded wrong
  can be told apart afterwards: did the run not do what the plan said, or was
  the plan wrong?
- LC6. Neither guard changes a plan, a cue, a ride count, a fade shape or an
  approved recipe. On a run where nothing slips, the only difference is that
  the fade starts about 0.15 s later, and a jump seam starts its fade 0.45 s
  sooner than on 2026-12-21 to 23 (as it did when those seams were approved).

### Evidence

- `tests/test_landing.py`, `tests/test_landing_runner.py` (64 tests: two
  simulated decks on a fake clock, the parking loop, the ride context, the run
  log, a failed FX handoff) and the revised `tests/test_alignment_safety.py`.
  Whole suite: 1,078 tests, with the same three failures as before the change.
- Live and silent, on the changed code:
  - 18 of 18 ordinary starts that were judged reported "on its planned beat",
    and an independent read on the planner's grid agreed each time. Two more
    starts into a deliberate tempo-bridge hold were correctly left unjudged.
  - 12 of 12 songs deliberately left one beat before their cue were detected,
    jumped forward before the fade and confirmed on plan, including a
    double-time grid on the incoming side and on the outgoing side.
  - 6 of 6 planned one-beat jumps deliberately dropped on the way to Mixxx were
    detected and made again.
  - The reload loop that displaced 8 of 70 loads before the change parked 70
    of 70 on the cue after it. No displacement happened to occur in that run,
    so the put-back itself is shown by the unit test, not by this loop.
- **Not heard.** No audible playback was made for this work.

### Not done

- Say I (Clean) in `rnb-cooldown-mix-vol-02` and `-03` still asks for 0:00.
  It now always starts from 0:00, which is what played in about nine runs in
  ten before. The start Ernest approved was the other one (0.3686 s). Pinning
  the cue to 0.368617 s would play the approved start every time; that is his
  call.
- Mixxx itself fixed a "rare off-by-one beat issue with quantize and sync"
  upstream (PR 16086, merged 2026-03-04). That fix is in the fork's source.
  Whether the installed July build contains it was not established, and the
  two guards above do not depend on it.

## 2026-12-24 follow-up — Build settles one-count misses with a second read

Ernest, 2026-12-23, asked to "both suggest and implement a fix" for blends that
are one count off. The two guards above fix a run that slips from its plan. This
is about a plan that is itself one count off. Until now Build left those alone
(BG1, BG2), and the corrections made afterwards by hand were lost at the next
Build. He is about to need one, because he is taking duplicates out of the
anthology.

### Why this fits BG1

BG1 forbids turning an ambiguous count into a correction. The planner's own drum
read is ambiguous by itself, and there BG1 stands unchanged. The snare lattice
from Beat This! frames is a second, independent measurement of where the snares
are at the exact beats of that blend. Against the 27 blends Ernest had judged by
ear by then, it was right on all 21 it called, including both where the two
reads disagree. Where it does not call a blend, the planner's read was right on
2 of the 5 it was sure about, so that read alone never moves anything.

### Contract

- SR1. The last step of a Build that may move a blend measures every beat-locked
  blend as it will play. Only a read that is settled on both songs counts: the
  blend's own window and the whole song agree.
- SR2. Snares one beat apart are brought together with the smallest move: the
  incoming one-beat jump, or the blend one outgoing beat earlier. On a grid that
  counts twice, half a musical beat can be made up on either song. Then the
  blend is measured again.
- SR3. A start that a person or a DJ note chose never moves, by the jump either.
  Only the outgoing song leaves a beat earlier. A ride locked by ear, a measured
  start, a layer and an FX handoff are not touched.
- SR4. What the read cannot call stays where the planner put it and is shown as
  "check by ear", also when the planner's own read says "matched".
- SR5. A corrected blend is a measurement, never a listening approval. The words
  used are "together", "corrected", "apart" and "unsure".
- SR6. A failure of this step keeps the finished plan and prints the reason.
  `plan_cli build --no-second-snare-read` leaves it out.
- SR7. A mix that is already built is not changed by any of this.
  `backbeat_check --write` there still needs both reads.

### Evidence

- `tests/test_backbeat_check.py`: the moves, the chosen starts, what is left
  alone. `tests/test_plan_foundation.py`: the step inside a Build, leaving it
  out, and keeping the plan when it fails.
- Trial Build on a copy of Ernest's data, 189 songs, 188 blends: both reads found
  37 one beat apart before the step and none after it; 129 together, 47 of them
  after a move; 57 not called.
- **Not heard.** The songs must have been measured once
  (`brain.downbeat_frames`); Build says how many are missing.
