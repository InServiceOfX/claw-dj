# Intent: Stems: separate any full song into stems and layer them live

<!-- pdd-intent-id: stems-separate-any-full-song-into-stems-and-laye-13971a6b -->
<!-- pdd-intent-sha256: 13971a6b1b9c0dbe1ad28594a682b2fac6442186b0208df51943cbe72928e25b -->

## Record

- Intent ID: `stems-separate-any-full-song-into-stems-and-laye-13971a6b`
- Kind: `add`
- Supersedes: none
- Approval ID: `stems-separate-any-full-song-into-stems-and-laye-13971a6b`
- Source kind: `inline`
- Source reference: `not applicable`
- Request SHA-256: `13971a6b1b9c0dbe1ad28594a682b2fac6442186b0208df51943cbe72928e25b`
- Project scope: `repository`
- Adoption scenario: `existing_pdd_change`

- Technology: `not stated`

## Original Request

> Ernest, 2026-11-29, verbatim: "does mixxx and claw-dj have the ability to do live stem separation? As a user of mixxx, our fork of mixxx specifically, and claw-dj, I'd like to be able to do live stem separation, or at least have a mix plan that can do so. If this is feasible let's do it, modify the mixxx code if necessary. Also, I *really* really like how the mix of Careless Whisper and vocals of UGK and Andre 3000 went."
>
> This supersedes the 2026-10-31 instruction "Propose it, don't build it yet" for docs/proposals/STEM_SEPARATION_DEMUCS.md.
>
> Measured on his Mac on 2026-11-29 (facts, not wishes):
> - The installed Mixxx fork already plays Native Instruments stem files (.stem.mp4): a deck that loads one reports stem_count 4 and exposes [ChannelN_Stem1..4] volume and mute through the control API. Stem order is drums, bass, other, vocals. No Mixxx source change is needed.
> - Mixxx only recognises the file as stems when it carries the moov/udta/stem manifest atom; five stereo streams alone load as an ordinary track.
> - Demucs (htdemucs, MIT) separates a 5-minute song in about 60 seconds on the CPU, and the four stems add back up to the original within about -42 dB. The Apple GPU (PyTorch MPS) path is 3-4x faster but returns wrong audio (stems do not add up), so it must not be used.
> - Mixxx has no real-time separation and Demucs cannot run sample-by-sample, so separation happens ahead of the moment the stems are needed, never inside the audio engine.
>
> What the operator wants:
> 1. On the Stems page, find any full song in the library and make stems for it ("Make stems"). This runs in the background, one song at a time, shows progress, and is refused while a live mix, a live layer or an analysis is running in Mixxx-critical ways only if it would disturb them (separation itself does not touch Mixxx).
> 2. A song with stems appears in both Stems lists: its separated vocal among the vocals and its separated instrumental among the instrumentals, each labelled "separated" so a studio acapella or instrumental stays distinguishable.
> 3. Picking a separated vocal and/or a separated instrumental plans and plays exactly like any other pair (vocal level, ending, tempo mode, count shift all apply). The layer loads the stem file on the deck and mutes the stems that are not wanted: drums, bass and other for a vocal; vocals for an instrumental. The stem mutes are put back afterwards.
> 4. Timing comes from the full song itself: a separated stem is sample-aligned with its source, so the source's measured beat map and snare apply with offset 0 and the backbeat is measured, not guessed.
> 5. Levels: a separated vocal is quieter than its whole song and a separated instrumental slightly quieter; the plan accounts for that from the measured loudness of the parts, and the operator's explicit vocal level still wins.
> 6. Choosing a full song that has no stems yet as a vocal gives a plain message that it needs stems first and names the page action, never a command-line flag.
>
> Rules:
> - The separated file is a cache of source material, not a demo, a mix or a recording. It is written outside the music library folders and outside the repository (default ~/Music/claw-dj/stems, overridable by CLAWDJ_STEMS_DIR), lossless so it stays sample-aligned, with a sidecar record naming its source track, the model and the measured loudness of its parts. The original file is never modified. Nothing else is rendered: the layer still plays live in Mixxx from the stem file.
> - The separator and its heavy dependencies (PyTorch, Demucs) stay out of the base install: the separation worker runs in its own uv-managed environment as a child process.
> - If the source file changes (size or modified time), its old stems no longer count.
> - No saved mix plan and no planner behaviour for full mixes changes in this step. Using stems inside a full set's transitions (for example dropping the outgoing vocal during a blend) is a later step that waits for his listening verdict on separated layers.

## Must Stay Unchanged

- This supersedes the 2026-10-31 instruction "Propose it, don't build it yet" for docs/proposals/STEM_SEPARATION_DEMUCS.md.
- The Apple GPU (PyTorch MPS) path is 3-4x faster but returns wrong audio (stems do not add up), so it must not be used.
- - Mixxx has no real-time separation and Demucs cannot run sample-by-sample, so separation happens ahead of the moment the stems are needed, never inside the audio engine.
- Choosing a full song that has no stems yet as a vocal gives a plain message that it needs stems first and names the page action, never a command-line flag.
- The original file is never modified.

## Examples

- - Mixxx only recognises the file as stems when it carries the moov/udta/stem manifest atom; five stereo streams alone load as an ordinary track.
- Using stems inside a full set's transitions (for example dropping the outgoing vocal during a blend) is a later step that waits for his listening verdict on separated layers.

## Candidate Product Areas

- Plans one vocal-over-instrumental layer from read-only analysis.
- ROUTES registered by playlist_editor.make_handler: GET /api/stems (?kind=vocals|instrumentals&q=&refresh=1) -> PlaylistApp.stem_list...
- Performs a brain.stem_layer_plan plan live through the Mixxx control API.
- Vanilla ES module for the Stems page's analysis and live-layer controls.
- The single plan-aware entry to mix composition, callable from both the GUI and the CLI so the two cannot produce different artifacts.
