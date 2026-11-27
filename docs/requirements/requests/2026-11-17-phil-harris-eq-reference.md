# Request: second Phil Harris reference; empirical testing rather than genre assumptions

- Date: 2026-11-17
- Action: add research reference; authorize experimental implementation of the previous three combos
- Status: accepted intent; no live/listening approval inferred
- New video's scope: parse/archive/research only, not automatic runtime adoption
- Previous implementation scope: opt-in three-combo experiments and controlled Mixxx song auditions; preserve existing mixes

## Original request (verbatim)

please do the same here: /Users/ernestyeung/.openclaw/workspace/Data/Public/Videos/TikTok/Download.mp4 https://www.tiktok.com/@djphilharris/video/7683561103367867670?is_from_webapp=1&sender_device=pc&web_id=7691175570239751694 and while i want to encourage you to implement and try it out, it's subject to iterative testing with me. because someone said: "https://www.tiktok.com/@djphilharris/video/7683561103367867670?is_from_webapp=1&sender_device=pc&web_id=7691175570239751694" on here: "asplsn0
This only works mostly for house music. Rnb and hiphop is a different for all u newcomers" let's be empirical and try it. So again please rename appropriately the Download.mp4 filename and then parse it out please, into claw-dj repo. let's just parse it out and then look into implementing the previous 3 combos as experimental and try it out with mixxx and some songs

## Meaning

The comment is user-supplied context, not independently fetched evidence or a
universal genre rule. Evaluate on particular recordings/excerpts, compare a
baseline, vary one parameter per trial and keep the human verdict separate from
software-test results. The user's follow-up authorizes the previously proposed
experimental implementation; it does not certify a particular technique's
sound, require immediate unattended playback, or approve integration into an
existing mix. The new reference teaches a 16-bar EQ blend and remains research
in this pass.

## Artifacts

- `docs/research/PHIL_HARRIS_EQ_BLENDING.md`
- `docs/research/PHIL_HARRIS_THREE_COMBOS.md`
- `docs/EXPERIMENTAL_FX_COMBOS.md`
- `user_stories/story__try_three_dj_combos_empirically_on_hiphop_and_rnb.md`
- `prompts/core/fx_combos_Rust.prompt`, `prompts/hands/fx_combos_Python.prompt`
