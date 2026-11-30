<!-- pdd-story-status: built-2026-11-29; unheard in Mixxx -->
<!-- pdd-story-areas: mix_stem_layers, stem_layer, stem_layer_plan, plan_mix_build, build_mix_plan, mix_optimizer, run_mix_plan -->
<!-- pdd-story-prompts: mix_stem_layers_Python.prompt, stem_layer_Python.prompt, stem_layer_plan_Python.prompt, plan_mix_build_Python.prompt, mix_optimizer_Python.prompt -->

# User Story: An acapella over an instrumental inside a mix plays as it does on the Stems page

Related: [vocals-only and instrumental-only tracks are layered](story__when_i_add_vocals_only_and_instrumental_only_tracks_i_layer_them_i_do_not_play_the_acapella_in_full.md),
[the Stems page layer](story__when_i_pick_a_vocal_and_an_instrumental_mixxx_plays_them_together_live.md),
[choose whose tempo to match](story__stems_layer_choose_whose_tempo_to_match_or_a_compromise.md).

## Story

As a DJ building a long mix, when I put an acapella and the instrumental I
want under it into the set, I want that pair to sound in the mix the way it
sounds when I play the two on the Stems page: the vocal's snare on the
instrumental's snare for the whole vocal, at the level I chose. The rest of
the mix carries on around it: the song before blends into the instrumental,
and the instrumental blends into the song after.

## Source

Ernest, 2026-11-29, verbatim: "I want you to mix these 2 songs ... just like
how it'd be done in stems, with the UGK and Andre 3000 vocals of International
Player Anthem playing over Careless Whisper instrumental just as if we were
mixing them together on the 'stems' page. but you're gonna incorporate that
into our overall Hip-Hop Sunday mix." Full request:
`docs/intents/request__stem_layers_inside_a_mix_plan.md`.

## Acceptance criteria (observable)

1. **The same measured layer.** Building a plan plans each acapella-over-
   instrumental pair with the Stems planner. The built transition carries that
   layer plan, and the plan lists every pair under `stem_layers` with its
   tempo, level, backbeat state and warnings.
2. **I choose the pair.** An ordered bunch of the instrumental followed by the
   acapella keeps that pair together. The acapella never decides where the
   pair sits in the order, and no other acapella takes that instrumental.
3. **My choices for a pair live in the acapella's DJ note**: `layer_level_db`,
   `layer_tempo`, `layer_alone_bars`, `layer_count_shift`, `layer_vocal_from`,
   `layer_vocal_to`. With none, the layer matches the vocal's tempo at the
   calculated level, eight bars after the instrumental is alone.
4. **Nothing about a sounding instrumental jumps.** It is already playing when
   the layer starts. Its tempo moves to the layer's at no more than 1% a
   second and returns afterwards at half that; its gain and mids move over
   four seconds each way. It is never stopped, faded or reloaded by the layer.
5. **The vocal waits for its bar.** It starts off the instrumental's own
   clock. If the mix reaches the layer late, the vocal comes in whole bars
   later, never a single beat.
6. **The instrumental plays on.** After the last word the vocal deck stops and
   the mix blends out of the instrumental as it would out of any song. If the
   instrumental is too short for the whole vocal and that blend, the vocal
   fades over 16 counts first and the build says so.
7. **A pair that cannot be measured still plays**, with the older beatsync
   layer, and the plan says why (a file not on this machine, a looped
   full-song bed, an unreadable backbeat).
8. **An acapella cut at a slightly different speed is still timed from its
   full mix** (AZ "Hey AZ (Acappella)" runs 0.42% slow against the 12-inch's
   Dirty Version).
9. **Out of scope / must not:** nothing is rendered or recorded; Build never
   touches Mixxx; the Stems page's own layer and saved remixes are unchanged;
   count 1 stays "guessed" (A/B with `layer_count_shift=2` or `-2`).

## Evidence

`hiphop-sunday-vol-01`, first build 2026-11-29: the optimizer placed the three
acapellas by their Mixxx BPMs (157, 97.3, 187) and the pairing step gave Hey AZ
the 99 Problems instrumental and Criminology the Supa Star instrumental. Each
layer was a beatsync of a drumless file.

Tests: `tests/test_mix_stem_layers.py` (the layer on simulated decks, the plan
attachment, the runner hook, the speed-corrected alignment, bunch ordering).
