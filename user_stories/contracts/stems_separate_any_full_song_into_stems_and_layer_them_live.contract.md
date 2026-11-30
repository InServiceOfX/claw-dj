<!-- pdd-story-contract derived-from-story="../story__stems_separate_any_full_song_into_stems_and_layer_them_live.md" story-hash="eb2814c0cc3da135" issue-ref="/Users/ernestyeung/.openclaw/workspace/repos/claw-dj/docs/intents/intent__stems-separate-any-full-song-into-stems-and-laye-13971a6b.md" -->

# Contract: Intent: Stems: separate any full song into stems and layer them live

> Generated from the human-verified user story + issue. Do not hand-edit:
> it is regenerated to align whenever the Story changes. Humans verify the
> Story (`../story__stems_separate_any_full_song_into_stems_and_layer_them_live.md`), not this contract.

## Covers
- AC1: A full song can be separated ahead of playback into vocals and instrumentals by a background job that exposes progress and runs one job at a time.
- AC2: Valid separated parts appear in the vocal and instrumental selectors with a visible `separated` distinction from studio-made parts.
- AC3: Separated vocals and instrumentals support the same layer-planning controls as other parts and play live by selecting the required stems.
- AC4: Separated parts inherit sample-aligned timing from the source song, including its measured beat map and snare timing with zero offset.
- AC5: Layer planning accounts for measured part loudness while preserving the operator's explicit vocal-level choice.
- R1: Separation produces a lossless, manifest-bearing stem cache outside the source library and repository without modifying the original song.
- R2: Cache validity depends on the source path, size, and modification time, with sidecar provenance for the source, separation model, and measured part loudness.
- R3: Separation runs outside the audio engine in an isolated worker environment and must not use the known-invalid Apple GPU path.
- R4: Selecting a full song without valid cached stems as a vocal reports that stems must first be created using the `Make stems` page action.

## Context
The library contains readable full-song audio files, studio-made vocals or instrumentals where applicable, source analysis with measured beat maps and snare timing, and zero or more cached separated stem files. A running Mixxx-compatible control service can load Native Instruments stem files and expose per-stem mute controls in drums, bass, other, vocals order. Demucs and its heavy dependencies are available only to a child worker in its own uv-managed environment. The default cache is `~/Music/claw-dj/stems`, overridable by `CLAWDJ_STEMS_DIR`.

## Acceptance Criteria
1. Given a library song without valid cached stems, when the operator invokes `Make stems`, then one background separation job creates a lossless, Mixxx-recognizable stem file plus provenance and loudness metadata, reports progress, leaves the source unchanged, and makes the resulting vocal and instrumental available after completion.
2. Given valid separated stems for a song, when the Stems lists are viewed or searched, then the song's vocal appears among vocals and its instrumental appears among instrumentals, and both are identified as `separated` without causing studio-made parts to be mislabelled.
3. Given a separated vocal, a separated instrumental, or both, when the operator plans and starts a live layer, then the normal vocal level, ending, tempo mode, and count-shift controls apply; playback loads the stem file and audibly selects vocals by muting drums, bass, and other, or selects the instrumental by muting vocals.
4. Given a separated part with source analysis, when its layer timing and level are planned, then timing uses the source song's measured beat map and snare with offset `0`, measured part loudness informs gain compensation, and an explicit operator vocal level remains authoritative.
5. Given a full song selected as a vocal whose cache is absent or stale because the source size or modification time changed, when planning or playback is requested, then the operation is refused with a plain message naming the `Make stems` page action rather than a command-line flag.

## Oracle
These details matter for pass/fail:
- A completed separation yields independently selectable vocal and instrumental results backed by a valid Native Instruments stem file containing the required stem manifest, not merely multiple unlabelled audio streams.
- The stem channels are interpreted in drums, bass, other, vocals order; vocal playback mutes drums, bass, and other, while instrumental playback mutes vocals.
- Stem mute states changed for a live layer are restored after the layer finishes or is stopped, including failure cleanup.
- The separation job is asynchronous from the page request, reports observable status or progress, and enforces at most one active separation job.
- Separation occurs before playback and outside the Mixxx audio engine; it is not sample-by-sample or real-time separation.
- The original source file's bytes and metadata are not modified by separation.
- Generated audio is lossless and sample-aligned with the source, and timing uses source analysis with offset `0` rather than guessing a backbeat from the separated vocal.
- The sidecar identifies the source track and separation model and records measured loudness for the separated parts.
- The cache is outside music-library folders and the repository, defaults to `~/Music/claw-dj/stems`, and honors `CLAWDJ_STEMS_DIR`.
- A cached result ceases to count as valid when the source file size or modification time differs from its recorded provenance.
- The worker uses an isolated uv-managed environment so PyTorch and Demucs are not base-install dependencies, and it does not select the PyTorch MPS execution path.
- Explicit vocal-level input takes precedence over automatic loudness compensation.
- Missing or stale stems produce a user-facing instruction naming `Make stems` and do not direct the user to a CLI flag.

## Non-Oracle
These details should not matter:
- Exact page layout, colors, typography, progress-bar styling, or wording beyond clearly identifying separated parts and the `Make stems` action.
- Internal module boundaries, class names, helper names, route implementation structure, or worker IPC format.
- The exact cache filename layout or sidecar serialization format, provided cache isolation, provenance, validation, and metadata requirements remain observable.
- Exact progress percentages or update frequency, provided queued or running work and eventual success or failure are visible.
- The exact separation model version, provided the model is identified in metadata and produces the required aligned parts.
- Whether a layer uses a separated vocal, a separated instrumental, or both; each supported selection must behave correctly.
- Incidental performance differences across supported CPU machines.

## Negative Cases
- Separation modifies, replaces, tags, or writes alongside the original library song.
- Separation runs inside the audio callback, blocks live playback as a real-time separator, or uses the known-invalid Apple GPU path.
- Multiple separation workers process songs concurrently despite the one-song-at-a-time requirement.
- A file containing several stereo streams but no stem manifest is treated as a valid playable stem file.
- A stale cache remains selectable after the source size or modification time changes.
- A separated vocal derives timing by guessing from vocal audio instead of reusing the source's measured beat and snare analysis.
- Automatic loudness normalization overrides an explicit vocal level chosen by the operator.
- Stem mutes leak into later playback after the live layer ends or fails.
- Studio acapellas or instrumentals are relabelled as separated, or separated parts are indistinguishable from them.
- Missing stems produce only a command-line instruction, silently fall back to the full mix, or attempt separation during playback.

## Non-Goals
- Real-time or sample-by-sample source separation inside Mixxx.
- Changing saved mix-plan behavior or using stems automatically within full-set transitions.
- Rendering the live layer as a demo, recording, or precomposed mix.
- Modifying Mixxx source when its existing stem-file playback and control API already provide the required behavior.
- Replacing or reclassifying existing studio-made acapellas and instrumentals.
- Guaranteeing that separation may start when another Mixxx-critical operation would be disturbed; separation may be refused in that case.

## Candidate Prompts
- `prompts/brain/api/api_stems_Python.prompt` — Exposes stem lists, selection analysis, separation actions and live-layer operations to the Stems page. (primary)
- `prompts/brain/stem_crate_Python.prompt` — Classifies and lists separated vocals and instrumentals alongside studio-made parts. (primary)
- `prompts/brain/stem_layer_plan_Python.prompt` — Plans aligned timing, tempo, count shift, ending and loudness for separated live layers. (primary)
- `prompts/brain/stem_separation_Python.prompt` — Owns ahead-of-playback separation, stem packaging, cache validation, metadata and job progress. (primary)
- `prompts/brain/web/stems_JavaScript.prompt` — Provides the operator-facing `Make stems`, progress, selection and layer controls. (primary)
- `prompts/hands/stem_layer_Python.prompt` — Performs the planned layer through stem loading, per-stem muting and state restoration. (primary)
- `hands/mixxx_control_Python.prompt` — Shares the live control boundary needed to load stem files and safely manipulate per-stem controls. (related)
- `hands/live_kit_Python.prompt` — May share reusable live-playback and cleanup behavior used by hand-built stem layers. (possible)

## Notes
- Mixxx and Demucs are issue-pinned dependencies because the required output is a Mixxx-recognizable Native Instruments stem file produced ahead of playback by the isolated separator.
- The measured reference behavior is approximately 60 seconds of CPU separation for a five-minute song with stems summing to the source at about `-42 dB` residual; these measurements are useful fixtures but are not universal pass/fail timing or quality thresholds.
- Separation itself does not touch Mixxx, so unrelated live activity is not by itself grounds for refusal; refusal is appropriate only when starting the work would disturb a Mixxx-critical live mix, live layer, or analysis operation.
- The separated vocal is expected to measure quieter than the whole song and the instrumental slightly quieter, but pass/fail depends on using measured part loudness correctly rather than fixed gain constants.
