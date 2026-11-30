# Intent: Stems: save a remix and replay it

<!-- pdd-intent-id: stems-save-a-remix-and-replay-it-65f1e7ba -->
<!-- pdd-intent-sha256: 65f1e7ba50dff5a511d654f8cff6248302cc68a6ff59b945ae938b2f7feb50b7 -->

## Record

- Intent ID: `stems-save-a-remix-and-replay-it-65f1e7ba`
- Kind: `add`
- Supersedes: none
- Approval ID: `stems-save-a-remix-and-replay-it-65f1e7ba`
- Source kind: `inline`
- Source reference: `not applicable`
- Request SHA-256: `65f1e7ba50dff5a511d654f8cff6248302cc68a6ff59b945ae938b2f7feb50b7`
- Project scope: `repository`
- Adoption scenario: `existing_pdd_change`

- Technology: `python`

## Original Request

> Ernest, 2026-11-29, verbatim, about the vocal-over-instrumental layer he had just played from the Stems page (Raekwon "Criminology (Acappella)" over Jay-Z "99 Problems (The Prodigy Remix - Instrumental)", tempo matching the instrumental, fade after the vocal, level left to the planner): "For the current "remix" I have on http://127.0.0.1:8787/#stems how do I "save" it? As a user if I like something I'd like to save it. no need to record the live right now, just the .json or whatever needed for mixxx to replay it, with the options i chose."
>
> Facts today:
> - The Stems page can plan and play a pair but keeps nothing: after a reload the picks and options are gone.
> - `python -m hands.stem_layer --save-plan FILE` already writes the full layer plan JSON (both tracks, cues, both beat maps, tempo, levels, ending), but nothing can play a saved plan back, and the page has no way to ask for it.
> - The page's layer session remembers the vocal, the instrumental and the options of the last plan or play.
>
> What the operator wants:
> 1. A "Save this remix" action on the Stems page for the pair and options that were last planned or played there. It saves exactly that: the vocal, the instrumental, the vocal start, the bars of instrumental alone, the count shift, the ending, the tempo mode, the vocal level as it was resolved (a calculated level is saved as the number that was heard, so a replay sounds the same), and the full layer plan, so Mixxx replays the same performance without measuring again.
> 2. Each saved remix has a name. The default is "<vocal title> over <instrumental title>"; he can type another. Saving never overwrites another saved remix: a name already in use gets a number added.
> 3. A "Saved remixes" list on the Stems page, newest first, each with: Play (live in Mixxx, through the same explicit "Play in Mixxx now" tick as any layer), Plan (dry run), Load (puts its vocal, instrumental and options back into the form so he can change something and save again), and Remove (asks first; removes only the saved file).
> 4. Replay uses the saved plan as it stands. If a track's file is gone, or a separated part's stems are missing or stale, replay is refused with a plain message before Mixxx is touched.
> 5. The same from the command line: play or dry-run a saved remix file.
>
> Rules:
> - A saved remix is a small JSON file of decisions and timings, never audio. Saving does not record, render, start playback or touch Mixxx.
> - Saved remixes live with the other human decisions in the gitignored data folder (brain/data/remixes), one file per remix, readable by hand. They are his work and cannot be rebuilt by scanning, so nothing deletes or rewrites one except his own Remove or a save of that same remix.
> - Saving is only possible for a plan that succeeded (a dry run or a play that did not fail); a failed or refused plan cannot be saved.
> - No saved mix plan and no full-set planner behaviour changes.

## Must Stay Unchanged

- It saves exactly that: the vocal, the instrumental, the vocal start, the bars of instrumental alone, the count shift, the ending, the tempo mode, the vocal level as it was resolved (a calculated level is saved as the number that was heard, so a replay sounds the same), and the full layer plan, so Mixxx replays the same performance without measuring again.
- Saving never overwrites another saved remix: a name already in use gets a number added.
- - A saved remix is a small JSON file of decisions and timings, never audio.

## Examples

- None stated.

## Candidate Product Areas

- Plans one vocal-over-instrumental layer from read-only analysis.
- Performs a brain.stem_layer_plan plan live through the Mixxx control API.
- ROUTES registered by playlist_editor.make_handler retain the existing stem lists, hand overrides, bed suggestions, pair analysis, live-...
