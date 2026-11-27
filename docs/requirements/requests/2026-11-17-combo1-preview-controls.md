# Combo1 preview controls, positive sound feedback, continuing transport faults
Received: 2026-11-17. Action: add controls; clarify listening vs execution evidence; correct cleanup/invalid preview input.
Status: requested implementation; current default combo1 liked by human; new parameter combinations need ears. No musical default/full-plan edits authorized by experimentation alone.

## Original intent
“and combo 1 does sound good, any way to make the combo 1 effect more, just like how we went from 0.35 to 0.5 ? also any way i can control deck 2, coming in a little earlier with the blend and rate of blend?”

## Supplied evidence (not agent playback)
Multiple seam3 logs include old0:00 and new19.445578/grid32 cues. Six of eleven displayed seam3 attempts complete, including five using the beat-ready cue. Human likes combo1; this is not a whole-set, seam4, new-overlap or reliability approval.
- Avolume4.599s:123.7ms late (RTT122.7, dispatch1.0), BEFORE FX4.799s.
- Bvolume14.748s:122.0ms late (RTT118.8, dispatch3.2).
- Filter5.399s:60.1ms late (RTT33.0, dispatch27.1).
- Bvolume18.497s:90.1ms late (RTT85.9, dispatch4.1).
- One prepared source-anchor miss; no next-bar repair.
- Initial cleanup KeyError 'value' plus unrestored FX2 mode/enabled/channel1..3 routes. Subsequent restoration successes do not disprove this.
- --lead-bars -1 silently became1. This is bad validation, not a supported timing technique.
- Full run was deliberately Ctrl-C stopped in first song, before FX. Seam2 also completed, without these new FX controls; do not change it.

## Follow-up listening feedback — wet .65/.70 in THIS blending context
Human: “how do I control when the 2nd deck starts to fade in? i like --fx-wet .65 I'd even try .7” and after .70/fade44: “this was fine, so in this blending case, --fx-wet .7 even sounded fine”. Record .65 liked/.70 acceptable for heard seam3 outgoing effect, not the old standalone excerpt where .60 was too much. Do NOT infer complete44beat fade acceptance: .70/fade44 aborted12.248s (86.2ms late, RTT85.2/dispatch1.0). Other new failures: .55/fade16 B13.598s53.3ms (49.0/4.3), B11.348s103.4ms (102.5/.9); .60/fade32 filter6.699s74.8ms (58.6/16.1), B25.996s103.5ms (101.8/1.7); .65/fade32 B12.198s116.5ms (111.7/4.8), B11.948s108.1ms (106.9/1.2). One .60/fade16 run completed, not a reliability fix.
Every pasted command omitted incoming-lead-beats, so B remained at9.599s. Existing flag controls actual start:0 at16exitbeats(~9.6s),4 at12exitbeats(~7.2s),8 at8exitbeats(~4.8s, same time as FX onset). Incoming fade44 is26.4s long, not a launch delay. Positivelead experiment still awaits listening. Keep .70 maximum,50ms ceiling, all full-plan defaults/callout unchanged; no auto playback/code changes required to explain existing flag.

## Required behavior
1. Preview-only independent flags: --fx-wet finite0..0.70 (.55 next candidate); --incoming-lead-beats finite0..8 (0 default separation;4 enters one bar before outgoing fade reaches0); --incoming-fade-beats finite16..64 (default outgoing fade length;24 slower than16). Fade rate is channel gain, NOT track BPM/playback rate.
2. Work on a deep copy of selected explicit channel-fader echo/filter event, shared native handler. Preserve original incoming cue19.445578, outgoing anchor, notes/restrictions/callout/other seams; leave saved full JSON unchanged. Refuse unsupported events, invalid/nonfinite/bool values before API discovery/connection. Reject negative/zero lead-bars and negative tail-bars; no silent clamp.
3. Positive incoming lead explicitly permits bounded foreground overlap at user's request. Default is still separated and the old forced synced32beat recipe remains rejected. Keep outgoing16+beat gentle fade, FX timing/feedback/HPF/tail,50ms cap and source epoch. Incoming16+beat ramp independent, no new key/sync/seek/nudge. Do not claim phase matching or no-overlap when override overlaps.
4. Early incoming must be audible: snapshot BOTH crossfader orientations, require normal deck side or CENTER, temporarily CENTER1 so B can rise while A remains audible. Verify native preparation, one crossfader side switch only at A gain0, verify incoming side before restoring original orientations with B live. No wrong-side/custom-route takeover or abrupt CF cut.
5. Horizon includes max(outgoing fade+tail, outgoing fade-lead+incoming fade), plus safety margin. Full-plan callout timing is not automatically adjusted: preview overrides do not include the overlay; long incoming rises must be separately reviewed before persistence.
6. Cleanup uses independent unsubscribed connections for decks AND unit restoration/readback, also full-run failure/Ctrl-C stop. Line protocol has no IDs: interrupted exchange poisons/closes original; never consume its pending ACK as another request's result, retry a mutation or mask missing GET value as KeyError. Connection loss still prevents guaranteed silence/restoration; warn manual stop when verification fails.
7. Current RTT/dispatch/sourcegate reliability remains UNRESOLVED. Bars/strength knobs, fewer writes/NODELAY and successful retries are not fixes. No higher deadline, retry-until-pass, long-mix recommendation or automatic playback. Preserve exact failure evidence.

## Scope/evidence
Prompts: hands/audition_transition, hands/fx_handoff, core/fx_handoff, hands/mixxx_control. Caller adaptation: legacy run_mix_plan cleanup.
Synthetic Python/Rust tests and disconnected original-source dry-runs only; no recording/rendering/source/library/grid edits, saved plan versions, commits or pushes. Existing PDD repository-id baseline blocker remains; no implicit identity migration or semantic certification.
