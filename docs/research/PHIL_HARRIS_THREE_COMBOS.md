# Phil Harris — three DJ combos (2026-11-17 intake)

**Current status: implemented / unheard experimental adaptations (2026-11-17 follow-up).**
The user authorized implementation and iterative tests. See
[the experiment guide](../EXPERIMENTAL_FX_COMBOS.md) for Rust/Python code, exact
commands, safety limitations, test evidence and current live setup blockers.
The initial intake/translation analysis below is retained as research history;
its proposal-only/no-code statements describe that earlier pass, not current status.
These are candidates for hip-hop/R&B auditions, not approved mix recipes.

## Source and local archive

- Creator: [@djphilharris](https://www.tiktok.com/@djphilharris)
- Video: <https://www.tiktok.com/@djphilharris/video/7697287199431216406>
- User supplied the downloaded `Download.mp4`; no re-download or online caption claim.
- Renamed, without re-encoding: `djphilharris_7697287199431216406_three-dj-combos_echo-filter-slip-fader.mp4`.
- Local workspace archive: `Data/Public/Videos/TikTok/djphilharris_7697287199431216406_analysis/` (outside this repository).
- Open its `index.html` for original-video playback, transcript and three labeled contact sheets.
- Video: 41.215011 seconds, 576×1024, 30 fps.
- SHA-256: `90675ec9ffc3bfefddf219c2ecd2dcc3342d1c2d1b253dbc851047e83cbd69d5`.
- Provenance/individual frame hashes: `source.json`; stream metadata: `probe.json`.
- Transcript: `transcript.txt`, `.srt`, and `.json` with word timestamps; local `mlx-whisper 0.4.3`, cached `mlx-community/whisper-small-mlx`, English, previous-text conditioning disabled. Machine transcription, not a human listening verdict.
- `build_archive.py` reconstructs the frame clusters/contact sheets and manifest from the source plus ASR JSON, using ffmpeg/ffprobe/Pillow. Inference required no upload or network request.

## What the video says and shows

| Combo | Spoken setup | Demonstration cluster | Observation and port candidate |
|---|---|---|---|
| 1 | ~3.8–11.1s: echo at “three quarter notes” with high pass, towards the end of a phrase | 9.0–13.5s, context at 5.5s; actual action ~11–13.5s | Left hand sweeps a mixer knob while right hand works beat FX; echo plus HPF, not a mandatory song exit. |
| 2 | ~13.7–19.5s: slip mode activated with “these beat jumps,” mixed with a filter | 19.0–23.0s, context at 15s; beat-pad action ~20–22.5s | Right hand taps fractional-beat screen pads while left hand moves filter. Literal beat-jump and momentary slip-roll semantics must be distinguished. |
| 3 | ~23.5–28.2s: echo on “quarter notes,” mixed with volume fader | 28.0–35.0s, context at 25s; gating ~29.5–34.5s | Left hand repeatedly closes/reopens a vertical channel fader while right hand controls FX. Deliberate rhythmic gating, not an ordinary blend. |

Clusters contain **37 full-resolution stills** in total, every 0.5 seconds within each window plus a setup frame. Three labeled contact sheets were visually inspected. Additional broad 0.5-second screenshots and a 3-second overview remain in the local archive for context. Boundaries are editorial estimates from frames plus ASR, not a frame-perfect motor/control trace.

### Timestamped ASR (unaltered wording)

```text
00.00–06.16 Here are three DJ combos every DJ should have in their arsenal. So the first combo is echo at
06.16–11.06 three quarter notes with high pass. Use them towards the end of a phrase sounds a bit like this.
13.74–19.42 Second combo will be slip mode activated with these beat jumps mixed with a filter sounds a bit like
19.42–28.24 this. The third combo will be echo on quarter notes mixed with the volume fader looks a bit like this.
35.16–36.96 Follow for daily DJ tricks and tips.
```

The ASR merges the tail of combo 2's sentence and combo 3's setup into one segment. Do not treat that segment as the demo boundary. The closing TikTok screen is not another combo.

## Does combo1 teach a two-song transition?

The spoken instruction is “Use them towards the end of a phrase” (~6–11s),
followed by the short FX demo (~11–13.5s). It is not an explicit lesson that
identifies/starts an incoming song and teaches a complete handoff. The images
show the filter/beat-FX treatment; they do not establish a complete two-track
recipe or conclusively prove only one audible source. Treat it as a phrase-end
accent that CAN be adapted to a transition, not a requirement to exit the song.

Our standalone audition applies/reverses HPF, switches Echo wet off, and later
fades the same record. That reset should not simply be copied into an exit:
for a proposed handoff apply Echo/HPF to outgoing A, match B's actual musical
backbeat/phrase and entry, gently transfer level over16+beats, keep A filtered
while it leaves, leave B clean, then clear A's tail before resetting. Echo time
.75beat at100BPM is450ms; do not alter the delay rhythm just to get 'more effect'.
The choice and vocal overlap require listening; no full-plan approval inferred.

Listening feedback 2026-11-17: Ernest prefers wet.35/.40 over.20 on Say I
instrumental. Newly allowed stronger trials.45..70 remain untested by ears;
intermittent control deadlines remain unresolved. Not a two-track verdict.

## Important translation details

1. **Units:** DJ effect labels of 3/4 and 1/4 normally mean fractions of one beat, not three beats or one full beat. Candidate starting values are `echo_beats=0.75` and `0.25`, respectively, but mark them as the interpretation to calibrate, not measured settings from this low-resolution screen. At 90 BPM those are 500 ms and 166.7 ms. In local Mixxx source `src/effects/backends/builtin/echoeffect.cpp`, `delay_time` is explicitly in beats when tempo is available and seconds otherwise. Refuse unknown tempo rather than silently using seconds. Map the parameter's exposed control scale, not a guessed normalized fraction; disable triplets and verify quantize behavior.
2. **Pad semantics:** the screen visibly has fractional pads; the narrator says beat jumps. Mixxx `LoopingControl::slotBeatJump` in `src/engine/controls/loopingcontrol.cpp` seeks or moves an active loop; it is not a press/release roll. `beatlooproll_N_activate` is the candidate for a momentary slip repeat that returns to the advancing song timeline. Compare and name the modes explicitly. Do not call a jump a faithful roll or claim the original performance was conclusively identified.
3. **Effect identity:** `[EffectRack1_EffectUnitN_EffectM],loaded` only proves something is loaded, not Echo identity. The existing one-time Echo reservation is useful context, not proof. No load-by-name control exists in the documented API; no hardcoded effect-list indices. A dedicated reserved unit/slot and explicit operator confirmation/build-specific identity verification are prerequisites for live experiments. Verify routing, pre/post-fader behavior and no unrelated decks/slots sharing the unit before mutation.
4. **Filtering:** a QuickEffect `super1` knob need not be a filter if another chain is loaded. Confirm the reserved chain, neutral position and high-pass direction before sweeping. A generic enabled/loaded readback is insufficient identity proof.
5. **Fader gating:** combo 3 is an explicit local deliberate-cut experiment. It does not waive the 16-count normal-fade rule or authorize automatic echo-outs. Preserve `docs/intents/intent__no-abrupt-cut-offs-echo-cut-and-brake-exits-only-22291d42.md` and existing approved seams.

## Proposed implementation map (not completed code)

Existing code was traced rather than assuming the historical surface document is current:

- `core-rust/clawdj/src/control_api.rs`: current Rust TCP transport. The surface doc's older “MIDI only” statement is historical, not the current runtime.
- `core-rust/clawdj/src/gesture.rs`: existing `stutter`/other gestures and control naming. Its stutter sets slip on and then off rather than restoring an arbitrary initial state, and early errors can bypass cleanup. Do **not** directly wrap it and claim complete restoration.
- `core-rust/clawdj/src/pitch_play.rs`: bounded score compilation/execution is a useful model for validation, timing and fake-client tests.
- `hands/pitch_play.py`, `prompts/core/pitch_play_Rust.prompt`, `prompts/hands/pitch_play_Python.prompt`: established Python-preflight/Rust-scheduler pattern, original-source checks and explicit opt-in execution. Reuse contracts, not copy-pasted independent source-policy implementations.
- `hands/run_mix_plan.py`: existing Echo routing/tail behavior is prior implementation context, not proof that these three combos are available or sound right.
- `hands/live_kit.py`: shared gentle-fader checks; keep ordinary paths untouched.

Propose a bounded three-combo score/scheduler module and CLI adapter with explicit, inspectable event schedules. Rust owns timing; Python owns source/setup/evidence where needed. Dry-run must remain connection-free. Expose actual beat lengths, wet/send/feedback, filter excursion, pattern, duration and lateness limits. No implicit tempo sync, cue movement, plan edits, library selection, playback or recording.

PDD intake was run read-only on the exact request and follow-ups. ID: `users-ernestyeung-openclaw-workspace-data-public-e6818f63`. Local result: archive `intent-plan.json`. Its lexical suggestions (including popups and stem layers) are **not** authoritative ownership; do not apply against unrelated modules. The proposed new combo parts need scoped prompt/architecture mapping and human meaning review before generation. Original request and independent acceptance examples are preserved in [the request record](../requirements/requests/2026-11-17-phil-harris-three-combos.md).

## Iterative testing ladder

1. **Contract/synthetic:** pure event compiler tests at 70/90/110 BPM and explicit half/double-time interpretations. Check finite bounded parameters, event ordering, beat fractions, pulse release, no forbidden source intervals, no normal-fade bypass. Dry-run must not construct a TCP client.
2. **Fake Mixxx:** assert every control write, snapshot-before-write, effect/control refusals, busy-runner/deck refusal, lateness/stall abort, all-controls cleanup attempts after injected failures and truthful restoration errors. Preserve unrelated deck/unit state and prohibit loading FX by a magic index.
3. **Synthetic audio / authorized local calibration:** verify measured echo spacing and post-fader tail, HPF direction, slip return and fader envelope. A correct schedule alone does not prove audio-engine response or sound quality.
4. **User-selected hip-hop and R&B mini-experiments:** short exact original-source excerpts; clean verse/phrase boundaries and current effective DJ restrictions; never cut a verse to make a demo convenient. Try one combo at a time, low intensity first, one controlled parameter change per iteration. Keep backbeat alignment and leave other seams unchanged.
5. **Human verdict:** record exact source identity/hash, excerpt, BPM convention, parameters, dry-run score and user verdict. Status vocabulary: proposed → implemented/unheard → auditioned/rejected/revise → human-approved. Only promote into an authored plan after explicit listening approval, with plan revision/source safeguards.

No live audition, Mixxx connection, new runtime functions, automated software-test results, recording, plan edit, commit or push is claimed by this intake.

## Media verification

The renamed source fully decoded through ffmpeg without errors. Probe matches 41.215011s, 576×1024/30 fps. Three contact sheets visually inspected; all 37 cluster frames generated successfully. Source audio volumedetect: mean −16.1 dBFS, peak 0.0 dBFS (the reference reaches digital full scale; do not infer calibrated loudness or clipping absence). Extracted analysis audio is mono 16 kHz WAV; the MP4 is unchanged. These checks are media evidence, not combo implementation tests or listening approval.
