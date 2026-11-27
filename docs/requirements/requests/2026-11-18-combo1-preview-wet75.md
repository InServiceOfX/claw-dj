# Combo1 preview: permit wet .75

Ernest requests `--fx-wet .75` to experiment. Transition audition and shared
handoff validation accept finite wet values 0..0.75 inclusive; values above .75
remain invalid. The full plan and its default wet .50 are unchanged. This does
not alter the separate standalone `--wet` helper, timing deadlines, incoming
lead bounds 0..8, source cues, fade behavior, or authorization for playback.

Validate in Python and Rust, rebuild release, run disconnected dry-run only.
No claim of musical preference for .75 or active playback reliability.
Read-only PDD intent: `/tmp/clawdj-wet75-intent.json`; existing repository-ID
baseline blocker remains; no migration or semantic-sync claim.
