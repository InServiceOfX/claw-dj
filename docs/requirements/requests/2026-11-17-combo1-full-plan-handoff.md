# Combo1 in the existing full plan — explicit authorization

Human: “let's try to use combo 1 to transition in the full mix plan”; alternatively blend into another part of another song. Implement the named Say I seam first, do not invent another source/section or promote a standalone accent as integration. Edit THIS WIP in place; no saved versions/commits/pushes. Original-source live playback only, no recording/rendering or global-note/source edits.

## Preferences and scope

Exact standalone Say I excerpt: wet.20 disliked/too subtle; .35/.40 liked; **.50 preferred/sounded good**; .55 potentially useful; .60 too much. Actual flag --wet, not --mix; fractions, not40. Preferences are excerpt-specific, not approval of new two-song blend.

Transition4 only: instrumental deck2 -> full vocal deck1; wet.50, feedback.35, Echo.75nativebeat, HPFpeak.65. Original outgoing anchor190.445578s, incoming cue19.5884s, gentle32beats. FX enters at beat16, rises over8beats and stays high until outgoing stopped; source gain reaches0 at32,2beat Echo tail, stop/reset. B clean and continues live after handoff. This is an adaptation of the short tutorial, not its explicit two-record recipe. Combos2/3 off; second EQ lesson research-only.

Preserve call-out as one11.76s overlay at bed38.262625s, never foreground/transition endpoint/restarted clip. Preserve other transition recipes. Pin subsequent vocal body to original source phase-anchor320 (~192.367s) so new tail/preload consumes ride rather than shifting Jackie handoff.

## Implementation/evidence

- Scoped modules/prompts: hands/fx_handoff.py, core-rust/clawdj/src/fx_handoff.rs. Internal clawdj fx-handoff compile-only default; explicit live via shared full-run/preview session. Real dispatch on event.fx_combo; no metadata-only shortcut or concurrent standalone program.
- Before playback: both originals unrestricted under current notes, hashes/probes, empty reserved FX2, actual Echo/Filter identity via current manifest/preset/runtime UI, isolated routing dry until target. Current selector identities/manifest identity signature rechecked at handoff (visible ID/backend order, QuickFilter mappings/preset digest; unrelated runtime rack saves excluded). Foreign/conflicting effects refused rather than replaced. Native inward-rounded whole-source guards during handoff, restore guards afterward (B can reach ordinary EOF).
- Shared full runner and exact-event audition: `python -m hands.audition_transition --plan experiment-christina-milian-cool-dre-say-i-etc --transition 4 --lead-bars 2 --tail-bars 2 [--dry-run]`; roughly30s audio. `run_mix.sh --start-at3` now DOES include this FX event, overlay earlier; still a long song ride, not the preview. Start-at4 excludes overlay.
- First actual preview REFUSED before B started: preparation consumed the original .35beat ready gap. Both decks stopped/FX restored, confirmed API. Corrected implementation gives prep2beats before SAME source anchor, then waits near original anchor and checks before/after next-beat gate; no later-bar fallback. This was an actual preparation change, not retry-until-success of unchanged timing code.
- ONE preview after that correction completed: verified identities, source ready189.3136s for prep, final gate190.2523s toward190.4456s, native two-source32+2beat completion, incoming live,8beat vocal tail, stop_all. Logs `/tmp/clawdj-combo1-handoff-live-after-prep-fix.txt`; initial refusal `/tmp/clawdj-combo1-handoff-live.txt`. No late native ACK on this run. Full end-to-end mix not played; human blend/backbeat/tail verdict pending.
- Post-run API: all4play0, FX2 slot3 loaded0/enabled0, unit mix1/mode0/enabled1, original deck2-only routing, outgoing filter.5, decks1/2 volume1/loop0/quantize1. Outgoing original SHA256 remains0f441c4cad193eeb9034ab4a3fb7125ca79e5e09a59aadefd03e2d31769114f8. No audio recording artifact.

## Safety/reliability limits

50ms native ACK threshold remains; max configurable handoff threshold capped50ms. Known standalone57..109ms stalls are NOT fixed/proven fixed by this completion. Every native execution error/cancellation attempts independent mute/stop on BOTH decks; joined child before restoration. Do not silently fall back to plain blend. Stop verification gates gain/filter restoration. Network outage/SIGKILL can defeat cleanup; manual-stop warning rather than silence guarantee.

Validation: **251 focused Python tests passed**, Rust workspace suite/clippy-Dwarnings/fmt passed, strict scoped prompt lints and diff checks passed, native compile-only --port1 and full22event/short-preview --port1 dry-runs passed without connection. No PDD synchronization certification.

Fake/source-free Python tests and Rust fake controls/clock cover dispatch, busy/occupied/unknown-config/notes refusal, no incoming effect/seek events,16+beat gain slopes, HPF hold/tail/reset, incoming live on success, missing-readback zero writes, ACK/clock stall/both-deck cleanup and cancellation. Actual-source dry-runs are connection-free. Current PDD semantic baseline remains blocked by missing .pdd/repository-id; no implicit initialization/migration or synchronization certification.
