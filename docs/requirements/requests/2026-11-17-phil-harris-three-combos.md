# Request: Phil Harris three DJ combos

- Received: 2026-11-17
- Action: add
- Status: experimental implementation authorized by the follow-up preserved in `2026-11-17-phil-harris-eq-reference.md`; implemented/unheard, no live/listening approval
- Source: direct user conversation; public TikTok reference
- Scope: opt-in DJ technique experiments, Rust deterministic hands and Python orchestration where necessary; not a change to existing approved mixes.

## Original request (verbatim)

/Users/ernestyeung/.openclaw/workspace/Data/Public/Videos/TikTok for this file in there: Download.mp4 help me rename it into an appropriate filename, I got the video from here: https://www.tiktok.com/@djphilharris/video/7697287199431216406?is_from_webapp=1&sender_device=pc&web_id=7691175570239751694 then, for claw-dj repo, here /Users/ernestyeung/.openclaw/workspace/repos/claw-dj parse this video for audio transcript and screenshots and take a "cluster" around when he actually shows you in the video how to do a DJ technique on the deck. And then after parsing, implement Rust and if necessary Python functions to do these techniques on mixxx please with claw-dj please.

## Follow-up (verbatim)

and while these are techniques for electronic music, we could try it for hip-hop and rnb. and these techniques are subject or the Rust/PYthon AI tools in claw-dj are subject to our iterative testing please. there should be 3 techniques

or "combos"

## Experimental scope (authorized in follow-up; no separate approval of exact drafted wording)

Provide three named, opt-in, parameterized experiments:

1. Echo plus high-pass sweep near a phrase end.
2. Slip-mode rhythmic beat-pad manipulation plus filter; compare a literal beat-jump interpretation with slip-loop-roll behavior before calling either a faithful reproduction.
3. Short echo plus rhythmic channel-fader gating, explicitly a deliberate cut experiment, never a general fade-policy exemption or an automatically selected abrupt exit.

Rust should own deterministic event scheduling and Mixxx control execution. Python may handle the human-facing experiment CLI, configuration and evidence. Reuse the current TCP client/gesture path instead of introducing another runtime. Preserve originals, current plans, source exclusions, gentle normal fades and existing approvals. No automatic library selection, playback, recording, plan mutation or publishing. Dry-run should need no Mixxx connection. Explicitly selected live tests require their own authorization and restoration of touched controls. No musical/listening approval inferred from tests.

## Independent acceptance examples

- I can inspect each of the three demonstration clusters and the timestamped transcript before choosing an experiment.
- I can adjust duration, timing, echo wet/feedback/time, filter excursion, rhythmic pattern and intensity, and compare controlled iterations on hip-hop and R&B excerpts.
- A dry run prints exactly what would happen without touching Mixxx or my mix plans.
- A missing or wrong effect, unsupported control, unsafe source interval, late schedule or failed state snapshot refuses before performing the combo.
- Ordinary blends retain the existing gentle-fader rule. Combo 3's cuts are explicit and local to the audition, never authorized by a model's choice alone.
- An abort attempts complete cleanup and reports restoration failures rather than claiming a clean restore.
- Automated checks and my own listening verdicts are separate evidence, linked to exact parameters and source recordings.

## Evidence and unresolved details

See `docs/research/PHIL_HARRIS_THREE_COMBOS.md`. Video wording is not a calibrated control trace: Pioneer echo fractions must not be confused with whole quarter-note beats, and “beat jumps” must not silently be replaced with loops. Source-level Mixxx mapping and a synthetic test should settle these before an audition.
