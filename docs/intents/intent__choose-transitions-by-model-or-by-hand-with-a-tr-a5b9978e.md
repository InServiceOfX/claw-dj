# Intent: Choose transitions by model or by hand, with a Transitions page

<!-- pdd-intent-id: choose-transitions-by-model-or-by-hand-with-a-tr-a5b9978e -->
<!-- pdd-intent-sha256: a5b9978ea87d93693e41137330571d50da044a4d95bffd2e0ec655d00af39bf0 -->

## Record

- Intent ID: `choose-transitions-by-model-or-by-hand-with-a-tr-a5b9978e`
- Kind: `add`
- Supersedes: none
- Approval ID: `choose-transitions-by-model-or-by-hand-with-a-tr-a5b9978e`
- Source kind: `inline`
- Source reference: `not applicable`
- Request SHA-256: `a5b9978ea87d93693e41137330571d50da044a4d95bffd2e0ec655d00af39bf0`
- Project scope: `repository`
- Adoption scenario: `existing_pdd_change`

- Technology: `not stated`

## Original Request

> should we just rely on the LLM to choose which of these transitions to apply and also allow the user to specify them for the choice of type of transition? LEt's do both and for the latter, should we have in GUI have a page to remind the user of these "options" for transitions?

## Must Stay Unchanged

- None stated.

## Examples

- None stated.

## Candidate Product Areas

- Sparse override layer at plans/<slug>/transitions.json, stored as a list KEYED BY THE (from_track_id, to_track_id) PAIR rather than by...
- Clicking a transition opens an editor for technique, beats, showcase move, effects and note.
- Registers '3 .
- SPARSE PATCH: {from_track_id, to_track_id, technique?, beats?, showcase_move?, effects?, note?, author?, base_rev}.
