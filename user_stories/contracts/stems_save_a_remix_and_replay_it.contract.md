<!-- pdd-story-contract derived-from-story="../story__stems_save_a_remix_and_replay_it.md" story-hash="5538225a464351c5" issue-ref="/Users/ernestyeung/.openclaw/workspace/repos/claw-dj/docs/intents/intent__stems-save-a-remix-and-replay-it-65f1e7ba.md" -->

# Contract: Intent: Stems: save a remix and replay it

> Generated from the human-verified user story + issue. Do not hand-edit:
> it is regenerated to align whenever the Story changes. Humans verify the
> Story (`../story__stems_save_a_remix_and_replay_it.md`), not this contract.

## Covers
- AC1: Save the last successfully planned or played vocal-over-instrumental remix as durable, human-readable JSON containing its tracks, chosen settings, resolved vocal level, and full layer plan.
- AC2: Reload saved remixes after a page or process restart and restore a selected remix's tracks and settings for replay or revision.
- AC3: Dry-run or play a saved remix from its stored plan without remeasuring or recalculating the performance.
- AC4: Refuse replay before contacting Mixxx when source audio is missing or required separated stems are missing or stale.
- R1: Give each saved remix a default or user-supplied name and preserve existing remixes by adding a numeric suffix when a name is already in use.
- R2: Require explicit live-play consent for saved-remix playback, using the same consent control as other stem-layer playback.
- R3: Allow saved-remix replay and dry-run from the command line as well as from the Stems workflow.

## Context
A creator has selected one vocal and one instrumental and has completed a successful dry run or live play. The layer session retains the selected tracks, vocal start, instrumental-only bars, count shift, ending, tempo mode, resolved vocal level, and generated layer plan. Saved remixes are durable user-authored decisions stored as one readable JSON file per remix under `brain/data/remixes`; they contain no audio. Live playback depends on Mixxx, while replay validation may also depend on the continued availability and freshness of source files and separated stems.

## Acceptance Criteria
1. Given a successful most-recent layer plan or play, when the creator saves it with either the default name or a custom name, then a durable JSON remix record is created containing both tracks, all chosen settings, the numeric vocal level actually resolved for that performance, and the full layer plan, without starting playback, recording audio, rendering audio, or contacting Mixxx.
2. Given an existing saved remix, when the Stems page or process is reloaded and the creator loads that remix, then it remains discoverable and its vocal, instrumental, and saved options are restored into the editable workflow; saved remixes are listed newest first.
3. Given a saved remix whose dependencies remain valid, when the creator requests a dry run or explicitly authorizes live playback, then the stored layer plan is replayed as it stands without remeasuring tracks or recalculating its level or timings; the same dry-run and live-play capabilities are also available for a saved remix file from the command line.
4. Given that a saved remix references a missing source track, missing separated part, or stale separated part, when replay is requested, then replay is refused with a plain actionable message before Mixxx is contacted or altered.
5. Given that the requested remix name is already used, when another remix is saved with that name, then a distinct numbered name and file are created and the existing saved remix remains unchanged; given that the latest plan failed or was refused, saving that unsuccessful plan is unavailable or rejected.

## Oracle
These details matter for pass/fail:
- The saved record is durable across reloads and contains identifiers or paths for both tracks, vocal start, instrumental-only bar count, count shift, ending, tempo mode, the resolved numeric vocal level, and the complete successful layer plan.
- Loading a saved remix restores the saved pair and options into an editable state rather than merely displaying metadata or creating a new plan implicitly.
- Replay and dry-run consume the stored plan without invoking analysis, measurement, level calculation, or planning that could change the saved performance.
- Live replay occurs only after the explicit `Play in Mixxx now` authorization used by ordinary stem-layer playback.
- Invalid replay dependencies produce a refusal before any Mixxx connection, command, transport change, or other playback side effect.
- Saving creates JSON decision data only and has no playback, recording, rendering, or Mixxx side effect.
- A naming collision produces a new numbered save and does not overwrite or mutate the existing remix.
- Only a successful dry run or successful live play can become the session state eligible for saving.
- The saved-remix list is ordered newest first, and dry-run and live replay accept a saved remix file through the command-line interface.

## Non-Oracle
These details should not matter:
- Exact button placement, styling, icons, capitalization, or non-error explanatory wording.
- Internal route names, module boundaries, function names, in-memory data structures, or whether browser state is restored through one request or several.
- The exact generated filename or numbering punctuation, provided collisions create distinct, predictably numbered saves without overwriting.
- JSON key ordering, indentation, incidental metadata, or additional backward-compatible fields.
- The exact wording of dependency errors, provided the message plainly identifies why replay was refused.
- Mixxx connection implementation details, provided explicit consent and the no-contact-on-invalid-replay rule remain observable.

## Negative Cases
- Saving a failed, refused, or otherwise unsuccessful plan as though it were the last successful remix.
- Saving only track names or form options while omitting the resolved vocal level or full executable layer plan.
- Recomputing tempo, timing, cues, beat maps, ending, or vocal level during replay and thereby changing the saved performance.
- Overwriting an existing saved remix because another save requested the same name.
- Recording, rendering, embedding, or otherwise storing audio in a saved remix.
- Starting playback or touching Mixxx as a side effect of saving, loading, listing, or validating a remix.
- Attempting live replay without explicit live-play authorization.
- Contacting or altering Mixxx before detecting a missing track or missing or stale separated stem.
- Losing saved remixes merely because the Stems page, server, or command-line process restarts.

## Non-Goals
- Recording or rendering the live remix to an audio file.
- Changing full-set planning behavior or the format and behavior of unrelated saved mix plans.
- Rebuilding saved remixes by scanning the music library when their user-authored JSON files are absent.
- Defining cosmetic details of the Stems page or prescribing a particular internal storage or routing architecture beyond the issue-pinned durable remix location and JSON record.

## Candidate Prompts
- `brain/api/api_stems_Python.prompt` — Exposes the Stems operations needed to save, list, load, validate, dry-run, and explicitly play remixes. (primary)
- `brain/stem_remixes_Python.prompt` — Owns durable saved-remix records, collision-safe creation, listing, loading, and validation semantics. (primary)
- `brain/web/stems_JavaScript.prompt` — Provides the creator-facing save, saved-list, load, dry-run, and consent-gated play workflow. (primary)
- `hands/stem_layer_Python.prompt` — Provides command-line dry-run and live replay of an already saved layer plan. (primary)
- `brain/stem_layer_plan_Python.prompt` — Defines the complete layer-plan decisions and timings that must survive saving and replay unchanged. (related)
- `brain/stem_separation_Python.prompt` — Shares validation of required separated stems and their freshness before playback. (related)
- `hands/mixxx_control_Python.prompt` — May enforce that invalid or unauthorized replay does not contact or alter Mixxx. (possible)

## Notes
- Mixxx is issue-pinned because replay targets its control API and the safety boundary is specifically whether it has been contacted or altered.
- The default remix name is the vocal title followed by `over` and the instrumental title; a creator may replace it before saving.
- A calculated vocal level must be persisted as the resolved numeric value that was heard, not merely as an instruction to calculate it again.
- Saved remixes live with other human decisions under the gitignored `brain/data/remixes` directory, one readable JSON file per remix.
- Tests should use fixtures for a successful plan, a failed plan, duplicate names, a missing source file, a missing separated stem, and a stale separated stem, with a spy or fake Mixxx client to prove absence of external calls on save and refused replay.
