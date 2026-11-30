# 2026-11-29 — transition demos and the "choose transitions" request

## What Ernest approved

After hearing the five first demos he asked for both a model choice and a hand
choice of transition, plus a GUI page listing the options. The plan he
approved in conversation (not yet written as a requirements source):

1. One shared list of transition options: name, what it does, what the songs
   need, whether he has heard and liked it, and a demo.
2. By hand: the transition editor's free-text technique becomes a pick from
   that list, with a matching command. The build must act on it. Today the
   hand-picked technique is only a label patched onto the built plan. If a song
   lacks what the option needs, the build says so and does nothing else quietly.
3. By model: the model sees the list and each seam's evidence and may pick.
   A hand pick and DJ notes always win; with no pick the ordinary blend stays.
4. A Transitions page: the list, "find demos in this playlist", and a play
   button per demo.
5. When two songs' snares disagree and count 1 is unproven, a recipe is not
   offered on that seam unless Ernest gave the ear override.
6. The three strict 8-bar recipes first, then the ramp and scratch-out.

## What `pdd intent apply` did with it

The request text PDD received was his one-line question, so its output covers
far less than the plan above and far more of the repository:

- Its story and its new `transitions_JavaScript` prompt describe a page that
  shows options and opens the existing editor, the label-only behaviour item 2
  is meant to replace. Nothing in them makes the build act on a hand pick.
- Its prompt step rewrote ten existing prompts and `architecture.json`
  (2,087 lines added, 504 removed), including pop-ups, the live kit and the
  audition script, and added `harmonic_alignment` and `mix_safety` prompts.
- Its sync step then estimated a global regeneration of 65 modules and stopped
  on its own budget limit. No code was generated.

All of it is kept here, unapplied: `pdd_intent_apply_propagation.patch`
(`git apply` restores it) and `generated/` (new prompts, story, contract and
story test, with `.txt` added so nothing picks them up). The two intent
records in `docs/PRODUCT_INTENT.md` and `docs/intents/` remain.

Model route used: `PDD_FORCE_LOCAL=1 PDD_ALLOW_INTERACTIVE=1
PDD_MODEL_DEFAULT=chatgpt/gpt-5.6-sol` (the `codex login` subscription).
The xAI key was out of credit.

## Not decided

How to build it. Most of the affected code (the mix builder, the runner, the
page HTML) has no prompt and is conventional code, so it needs
characterization tests and scoped changes, not a project-wide regeneration.
