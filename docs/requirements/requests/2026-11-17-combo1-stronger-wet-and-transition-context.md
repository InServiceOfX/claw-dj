# Combo1: stronger effect and source/transition clarification

Source: Ernest's current listening feedback and pasted terminal output. Action: parameter-range correction, human audition evidence, and research question. No full-mix promotion or plan version requested.

Exact product-intent excerpt:
> i didn't like --wet .20 i liked --wet .35 and --wet 40 (i.e. more effect). Any chance we can have some more effect? Also did the original source video for Combo 1, did it or was the DJ teaching us how to transition between songs with it or it was just stand alone just 1 song? Because how would Combo 1 work with transitioning between 2 songs?

Interpret `40` as `.40`, consistent with the pasted successful `--wet .4`, NOT numeric40. Record .20 disfavored and .35/.40 preferred on THIS exact excerpt, not a universal approved transition. User attempted .45/.70 but these were refused by the previous .40 software cap. Permit bounded explicit wet trials0..0.70; recommend .50 then .60, default stays .20, feedback .35/filter peak .65/volume .3/timing/source rules unchanged. More wet changes Dry/Wet proportion, not echo decay or rhythmic interval. No new playback in this code-change pass.

Runtime evidence (duplicate pasted logs are not extra trials): some .35 and .40 runs completed; others aborted with post-ACK lateness109.5ms at9.950s filter,58.7ms at20.150s volume,85.1ms at20.000s volume. Cleanup reports four stopped decks, deck3 ejected, FX restored. This is intermittent deadline failure at BOTH strengths, not proven caused by wet; it was NOT fixed by restarting Mixxx. Preserve50ms threshold and refuse catch-up. Root cause remains unproven. Do not claim transport completion proves audible timing or tails. Do not recommend retry-until-success as a fix.

Original archive/research: narrator says echo with high-pass 'towards the end of a phrase'; short effect demonstration, NOT an explicit complete two-song handoff lesson. A transition application is our proposed adaptation: affect outgoing A only, align incoming B's musical backbeat/phrase, bring B dry/clean as A filters and fades over16+beats; echo tail should not crowd B's vocal. Avoid imposing tutorial-shaped EDM exits on hip-hop/R&B. Existing single-track accent reverses the HPF and turns echo wet off before its later final fade; it is NOT already an echo-tail handoff. Keep second EQ reference research-only and combos2/3 inactive.

PDD: read-only current intent plan saved /tmp/clawdj-more-wet-intent.json; lexical candidates include unrelated arrange UI. Do not apply those automatically. Existing missing repository-id semantic baseline blocker remains. Scoped prompt/tests/code updates reviewed explicitly; no generation/sync certificate asserted.
