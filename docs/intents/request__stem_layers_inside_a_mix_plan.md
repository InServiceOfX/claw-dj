# Request: play a mix plan's acapella-over-instrumental pairs as the Stems page does

Ernest, 2026-11-29, on the Mix page with the 166-song plan `hiphop-sunday-vol-01`
(spelling as typed):

```text
for the current mix plan you're going to help me go through it and make sure
the DJ transitions are sounding great and using our latest tools and guidance
for DJ transitions ... instead of pressing Start Mix, I want you to take a look
at it and guided by our claw-dj repo make edits to make the transitions sound
great. Here's something new: with the success of how we mixed, with
http://127.0.0.1:8787/#stems I want you to mix these 2 songs:

01. Wham! — Careless Whisper (Instrumental)
02. UGK with Outkast — Int'l Players Anthem (I Choose You) (Explicit Acappella)

just like how it'd be done in stems, with the UGK and Andre 3000 vocals of
International Player Anthem playing over Careless Whisper instrumental just as
if we were mixing them together on the "stems" page. but you're gonna
incorporate that into our overall Hip-Hop Sunday mix. same with these 2
respective stems:

03. Raekwon — Criminology (Acappella)
04. Jay-Z — 99 Problems (The Prodigy Remix - Instrumental)

and this: 22. Teena Marie — Square Biz (Instrumental) with this:
38. AZ Feat. SWV — Hey AZ (Acappella)

right now i don't know what would mix with: 10. Pet Shop Boys — West End
Girls (Montreal Instrumental) just play a small sample of it somewhere on its
own, short length, not the whole song.
```

Kind: feature (the layer inside a mix), plus plan edits for this mix.

Status: built by hand on branch `feat/stem-layers-in-mix`, 2026-11-29. **No
`pdd intent plan` or apply was run for it**; the prompts carry dated decision
sections instead (listed below). Nothing has been heard: Mixxx was not
started.

## What the request turned out to need

1. **The layer itself.** A mix plan's `vocal_over_bed` transition only pressed
   Mixxx's beatsync on the acapella deck. An acapella has no drums, so that
   sync had nothing true to lock to. The Stems page instead times the vocal
   from its full mix, rides the instrumental's tempo beat by beat, and sets a
   level. The mix runner now does the same on its own two decks
   (`hands.stem_layer.run_layer_in_mix`), from a layer plan the build stores on
   the transition (`brain.mix_stem_layers.attach`).
2. **Choosing the pair.** The order optimizer seated each acapella as if it
   were a song, by a BPM and key read off a drumless file, and the pairing
   step then took whichever instrumental ended up next to it. In this plan it
   paired Hey AZ with the 99 Problems instrumental and Criminology with Supa
   Star. A pair is now pinned with an ordered bunch (instrumental, then
   acapella), and a bunch is one unit to the optimizer.
3. **A vocal cut at another speed.** The Hey AZ acapella runs 0.42% slow
   against the 12-inch's Dirty Version, so the two would not line up and the
   layer fell back to an unmeasured backbeat. The planner now finds that speed
   difference and uses it.

## Decisions recorded in prompts

- `prompts/hands/stem_layer_Python.prompt`: STEMS-INMIX-1..8
- `prompts/brain/stem_layer_plan_Python.prompt`: STEMS-PLAN-SPEED-1..3
- `prompts/brain/mix_stem_layers_Python.prompt`: new unit
- `prompts/brain/plan_mix_build_Python.prompt`: MIX-LAYER-1..2, MIX-BUNCH-1..3
- `prompts/brain/mix_optimizer_Python.prompt`: OPT-BUNCH-1

Story: `user_stories/story__when_a_mix_has_an_acapella_over_an_instrumental_it_plays_as_on_the_stems_page.md`.

## Choices made for this mix that Ernest has not heard

- Hey AZ over Square Biz runs at a tempo between the two (103.7 BPM: the vocal
  +10.6%, the instrumental -8.7%). The two records are 21% apart, so every
  choice stretches something.
- The order: the opening run, the slow songs behind it, and Square Biz closing
  the mix are pinned by bunches.
- Thirteen blends were lengthened (see PROGRESS.md, same date).
