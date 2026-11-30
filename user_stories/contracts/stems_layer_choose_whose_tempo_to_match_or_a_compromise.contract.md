<!-- pdd-story-contract derived-from-story="../story__stems_layer_choose_whose_tempo_to_match_or_a_compromise.md" story-hash="aa91ee09b3169983" issue-ref="/Users/ernestyeung/.openclaw/workspace/repos/claw-dj/docs/intents/intent__stems-layer-choose-whose-tempo-to-match-or-a-com-70ebcbb8.md" -->

# Contract: Intent: Stems layer: choose whose tempo to match, or a compromise

> Generated from the human-verified user story + issue. Do not hand-edit:
> it is regenerated to align whenever the Story changes. Humans verify the
> Story (`../story__stems_layer_choose_whose_tempo_to_match_or_a_compromise.md`), not this contract.

## Covers
- AC1: Analyze a selected vocal and instrumental even when their source tempos differ significantly.
- AC2: Offer three tempo strategies: match the vocal, match the instrumental, or compromise between both tempos.
- AC3: Keep matching the vocal tempo as the default strategy.
- AC4: Produce a dry-run plan showing each track's planned tempo and percentage tempo change.
- AC5: Warn in plain language when either track moves by more than 8 percent instead of rejecting the pair.
- R1: Preserve pitch with keylock and retain beat alignment in the planned layer without rendering audio.

## Context
A vocal-only track and an instrumental-only track have already been selected and have readable analysis data, including their original tempos. The tempo difference may exceed the previously accepted clean-layer range; for example, a 100.9 BPM vocal paired with a 93.0 BPM instrumental. The user is planning a vocal-over-instrumental layer rather than requesting a rendered audio file.

## Acceptance Criteria
1. Given a selected vocal and instrumental with significantly different tempos, when the user analyzes the pair, then analysis succeeds and presents tempo-planning choices rather than refusing the pair solely because the tempos are far apart.
2. Given an analyzed pair, when the user chooses match-vocal tempo, then the plan keeps the vocal at its source tempo, moves the instrumental to that tempo, and reports both tracks' planned tempos and percentage changes.
3. Given an analyzed pair, when the user chooses match-instrumental tempo, then the plan keeps the instrumental at its source tempo, moves the vocal to that tempo, and reports both tracks' planned tempos and percentage changes.
4. Given an analyzed pair, when the user chooses compromise, then the plan assigns both tracks a shared intermediate tempo between their source tempos and reports each track's percentage change; for 100.9 BPM and 93.0 BPM, the shared tempo is about 96.9 BPM.
5. Given no explicit tempo strategy, when the dry-run plan is produced, then match-vocal is used by default; whenever a planned change for either track exceeds 8 percent, the plan includes a plain-language warning, keeps keylock enabled, preserves beat alignment, and does not render audio.

## Oracle
These details matter for pass/fail:
- Analysis remains available for a selected pair despite a large tempo difference.
- The user can select exactly the three required strategy outcomes: vocal tempo, instrumental tempo, or an intermediate compromise tempo.
- The default outcome targets the vocal's source tempo.
- Match-vocal and match-instrumental leave the chosen reference track at its source tempo and target the other track to the same tempo.
- Compromise produces one shared target tempo lying between the two source tempos; the example pair produces approximately 96.9 BPM.
- The returned or displayed dry-run plan identifies each track's target tempo and signed or directionally unambiguous percentage change.
- A tempo movement greater than 8 percent produces an understandable warning associated with the affected track and does not turn the plan into a tempo-distance rejection.
- The plan indicates that keylock is enabled and that the tracks are beat-aligned.
- Planning does not create a rendered audio artifact or implicitly start playback.

## Non-Oracle
These details should not matter:
- Exact GUI layout, control type, styling, labels, or ordering of the three choices, provided each choice is understandable and selectable.
- Exact warning wording, provided it plainly identifies that the affected track is moving by more than 8 percent.
- Internal function names, module boundaries, data classes, route implementation, or calculation helpers.
- Exact decimal precision or rounding of target tempos and percentage changes.
- The representation used to describe beat alignment, provided the plan preserves aligned backbeats or snares.
- Whether analysis values come from cached read-only analysis or are freshly read, provided the selected tracks are not modified.

## Negative Cases
- Refusing or omitting a plan solely because the selected tracks' tempos are far apart.
- Offering only automatic matching without allowing all three required strategies.
- Defaulting to the instrumental or compromise strategy when the user has not chosen one.
- Moving the reference track away from its source tempo in match-vocal or match-instrumental mode.
- Producing a compromise target outside the interval between the two source tempos or assigning different compromise targets to the tracks.
- Omitting either track's target tempo or tempo-change percentage from the dry-run plan.
- Silently moving a track by more than 8 percent without a plain-language warning.
- Changing pitch because keylock is disabled, losing intended beat alignment, rendering an audio file, or starting playback as a side effect of planning.

## Non-Goals
- Extracting stems from full mixes or changing how vocal-only and instrumental-only tracks are discovered.
- Rendering, exporting, or persisting a mixed audio file.
- Defining unrelated vocal-level, ending, library-management, or track-selection behavior.
- Guaranteeing audio quality for every extreme tempo change beyond warning the user about movements over 8 percent.

## Candidate Prompts
- `prompts/brain/api/api_stems_Python.prompt` — Exposes analysis and layer-planning behavior for the selected stem pair. (primary)
- `prompts/brain/stem_layer_plan_Python.prompt` — Defines the dry-run layer plan, tempo targets, movement reporting, warnings, keylock, and alignment. (primary)
- `prompts/brain/web/stems_JavaScript.prompt` — Provides the user-facing analysis and tempo-strategy choices on the Stems page. (primary)
- `prompts/hands/stem_layer_Python.prompt` — Consumes the layer plan while preserving its tempo, keylock, and alignment decisions. (primary)
- `brain/stem_crate_Python.prompt` — Supplies the selectable vocal-only and instrumental-only tracks and their analysis metadata. (possible)
- `hands/mixxx_control_Python.prompt` — May enforce tempo, keylock, and beat-alignment controls if a planned layer is later performed live. (possible)

## Notes
- The issue-pinned example uses a 100.9 BPM vocal and a 93.0 BPM instrumental: match-vocal targets 100.9 BPM, match-instrumental targets 93.0 BPM, and compromise targets about 96.9 BPM.
- Percentage changes should be computed consistently from each track's source tempo to its planned tempo; harmless rounding differences are acceptable.
- The warning threshold is strictly more than 8 percent, so behavior at exactly 8 percent need not warn unless the product deliberately uses a more conservative policy.
- “Nothing is rendered” distinguishes this planning operation from audio export; later explicit live-layer execution is outside this Story's required outcome.
