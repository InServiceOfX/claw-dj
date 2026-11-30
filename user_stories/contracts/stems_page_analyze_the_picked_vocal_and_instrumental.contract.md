<!-- pdd-story-contract derived-from-story="../story__stems_page_analyze_the_picked_vocal_and_instrumental.md" story-hash="2987b02317cf5496" issue-ref="/Users/ernestyeung/.openclaw/workspace/repos/claw-dj/docs/intents/intent__stems-page-analyze-the-picked-vocal-and-instrume-aed9e928.md" -->

# Contract: Intent: Stems page: analyze the picked vocal and instrumental

> Generated from the human-verified user story + issue. Do not hand-edit:
> it is regenerated to align whenever the Story changes. Humans verify the
> Story (`../story__stems_page_analyze_the_picked_vocal_and_instrumental.md`), not this contract.

## Covers
- AC1: One Stems-page Analyze action analyzes the selected vocal, selected instrumental, and related full mixes of the vocal's song.
- AC2: Analysis populates BPM, key, lyrics, chroma, phrases, and beat timing, with visible progress while work is running.
- AC3: After analysis completes, the vocal and instrumental lists refresh so updated musical details, including BPM and key, are visible.
- AC4: Missing-tempo or missing-analysis failures use plain language and direct the user to the Analyze action rather than exposing command-line remediation.
- R1: Analysis uses the muted analysis deck and neither starts playback nor renders audio.

## Context
The user is on the Stems page with one vocal and one instrumental selected. Either or both selected tracks may lack prior analysis, and the vocal's song may have related full mixes that also lack metadata. A reachable Mixxx control service provides a muted analysis deck for BPM and key analysis. Tests may use fixtures for selected stems, related full mixes, analysis progress, successful metadata updates, and planning or playback failures caused by missing tempo or analysis.

## Acceptance Criteria
1. Given a selected vocal and instrumental with missing analysis, when the user invokes the single Analyze action, then analysis covers both selected tracks and the available related full mixes of the vocal's song.
2. Given analysis is running, when work advances across the requested tracks and enrichment steps, then the page displays clear progress updates and does not begin playback or render audio.
3. Given analysis succeeds, when the operation completes, then missing BPM, key, lyrics, chroma, phrases, and beat timing are populated as available, and the refreshed vocal and instrumental lists show the updated musical details.
4. Given planning or playing the selected pair fails because tempo or required analysis is missing, when the failure is shown, then the page explains the missing information in plain language and directs the user to the Analyze action.
5. Given analysis or enrichment fails, when the failure reaches the page, then the user sees a clear error message and the page does not falsely report successful completion.

## Oracle
These details matter for pass/fail:
- A single user-visible Analyze action applies to the currently selected vocal and instrumental rather than requiring separate per-track actions.
- The analysis request includes related full mixes of the selected vocal's song when such tracks are available.
- BPM and key analysis is performed through the muted Mixxx analysis path, with no playback-start operation.
- The resulting persisted or returned analysis state can contain BPM, key, lyrics, chroma, phrases, and beat timing for the applicable tracks.
- Progress is observable while analysis runs, and success or failure is clearly distinguishable.
- Successful completion triggers or yields refreshed stem-list data in which updated BPM and key are visible.
- Missing-tempo or missing-analysis errors identify the problem in user-facing language and point to the Analyze action.
- No audio render operation is initiated by analysis, planning-error handling, or playback-error handling.

## Non-Oracle
These details should not matter:
- Exact button label capitalization, placement, styling, progress-line formatting, or error-message wording.
- Internal route names, helper names, module boundaries, request sequencing, or storage representation.
- The number of progress messages or the order of independent enrichment steps.
- Whether list updates use refetching, cache invalidation, returned records, or another equivalent refresh mechanism.
- Metadata values beyond those supplied by deterministic fixtures or the configured analysis dependencies.
- Behavior for metadata fields that are genuinely unavailable after a successful best-effort enrichment step.

## Negative Cases
- Analyze processes only one selected stem while silently leaving the other unanalyzed.
- Related full mixes of the vocal's song are omitted when they are available and required for vocal metadata population.
- The page reports completion without exposing updated list data or without making successful BPM and key updates visible.
- A missing-tempo or missing-analysis failure tells the user to pass a command-line flag or otherwise requires command-line remediation.
- Analysis starts audible playback, performs the requested live layer, or renders an audio file.
- Progress is absent during a running operation, or an analysis failure is presented as success.
- Planning or playback proceeds as though required tempo or analysis exists when it is still missing.

## Non-Goals
- Starting or controlling playback of the selected vocal and instrumental.
- Rendering, exporting, or building an audio mix.
- Changing the musical planning or live-layer algorithm beyond surfacing actionable missing-analysis errors.
- Adding hand overrides, bed suggestions, or unrelated Stems-page controls.
- Defining a command-line analysis workflow or exposing command-line flags to the user.

## Candidate Prompts
- `prompts/brain/api/api_stems_Python.prompt` — Defines the Stems API for selected-track analysis, related full mixes, progress, metadata results, and safe execution boundaries. (primary)
- `prompts/brain/web/stems_JavaScript.prompt` — Defines the Stems-page Analyze interaction, progress and error presentation, and refreshed vocal and instrumental lists. (primary)
- `prompts/brain/stem_crate_Python.prompt` — Supplies the vocal and instrumental list records whose BPM, key, and other musical details must refresh after analysis. (related)
- `prompts/brain/stem_layer_plan_Python.prompt` — Shares the missing-tempo and missing-analysis conditions that planning must report as actionable Stems-page errors. (related)
- `prompts/hands/mixxx_control_Python.prompt` — May govern the safe Mixxx control path used for muted analysis without starting playback. (possible)

## Notes
- Mixxx is issue-pinned because the requested BPM and key analysis specifically uses its muted analysis deck.
- A representative fixture is an acapella with no BPM, a selected instrumental, and related full mixes of the vocal's song whose metadata may also be incomplete.
- Related full mixes are analyzed to support the selected vocal; their presence must not cause playback or rendering.
- Error text may vary, but it must remain understandable without command-line knowledge and must identify the Analyze action as the remedy.
