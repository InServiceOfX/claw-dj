<!-- pdd-story-prompts: prompts/core/fx_combos_Rust.prompt, prompts/hands/fx_combos_Python.prompt, prompts/core/fx_handoff_Rust.prompt, prompts/hands/fx_handoff_Python.prompt -->
<!-- pdd-story-status: accepted-intent-2026-11-17; exact agent wording not separately approved -->
<!-- pdd-story-intent: docs/requirements/requests/2026-11-17-phil-harris-three-combos.md -->

# User Story: Try three DJ combos empirically on hip-hop and R&B

## Story

As a DJ working with my AI assistant, I can experiment with all three combos
from the Phil Harris reference on hip-hop and R&B recordings in Mixxx, compare
controlled iterations and decide with my ears what to keep. Neither a creator's
confident tutorial nor a comment saying it mostly works for house decides the
result for us.

## Acceptance criteria

1. The three source demonstrations and their transcript are reviewable with
   timestamps and clustered screenshots. Claims, visible actions and unresolved
   interpretation are distinguishable.
2. I can choose each combo separately, tune its parameters and audition a
   matched no-effect baseline on the same original excerpt. An experiment is
   not silently added to a saved mix.
3. I can inspect a dry-run timeline before playback, without connecting to
   Mixxx. Live audition is an explicit choice with a stop/cleanup path.
4. The assistant preserves my originals, recording restrictions, current mixes
   and prior approvals. A deliberate rhythmic cut does not weaken my normal
   gentle fades.
5. Automated checks show implementation behavior; they do not claim I heard or
   liked the result. My verdict is tied to the exact recording, excerpt and
   settings, and a rejected trial does not change an approved mix.
6. The second EQ-blending reference is parsed as research first. Its 16-bar
   structure is not automatically imposed on hip-hop or R&B arrangements.

## Human correction — rejected local handoffs (2026-11-17)

Ernest explicitly rejected the full-plan overlaps by ear: off-count/vocal clash,
late natural fade, and109.9/148.4ms crossfader ACK failures. His request to fix
those local seams permits in-place WIP repair, not promotion to an approved
recipe. Use earlier source candidates with gentle16beat exit THEN16beat clean
intro entry; outgoing Echo+HPF near the ending phrase, no foreground two-bed
blend, key bridge or guessed half-beat jump. Preserve the one-shot callout and
unrelated seams. Distinguish prepared/armed from actual FX-active actions and
listening approval. Strict50ms includes dispatch age; no timing tolerance
increase or retry-until-success. Exact request/evidence:
`docs/requirements/requests/2026-11-17-rejected-say-i-handoffs.md`.

## Must not

- Do not universally declare these techniques suitable or unsuitable for a genre
  without auditions and an appropriately limited conclusion.
- Do not treat a beat jump and a slip-loop roll as proven equivalent.
- Do not substitute prepared renders for original-source Mixxx playback.
- Do not promote a trial into a full mix without my listening approval and
  request to integrate it.

## Source

Ernest's direct request and clarification on 2026-11-17 are preserved in
`docs/requirements/requests/2026-11-17-phil-harris-three-combos.md` and
`docs/requirements/requests/2026-11-17-phil-harris-eq-reference.md`.
This story is drafted from those requests, not derived as an approval of code.
