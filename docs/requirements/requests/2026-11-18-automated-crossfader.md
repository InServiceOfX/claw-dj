# Automated Mixxx crossfader control

Ernest: “I want control over the cross fader as well”; “specify automatic
crossfader movement, in general no manual. we're trying to develope AI tools,
Rust preferrably then Python tools for computer use of mixxx.” Subsequent
clarification: “we don't wanna do anything manual”.

Add preview-only, fully automated crossfader movement in the shared Rust
handoff executor, with Python audition parameter adapter. Not a manual gesture
or instruction to move UI. `--crossfade-start-beats` is measured from the
outgoing fade start (0 through outgoing fade length), `--crossfade-beats` is
full left-to-right/right-to-left travel over 16..64 beats. If duration is
given without start, start defaults to 0. Neither knob changes incoming launch,
channel-volume ramps, tempo, cue, wet, FX identity or original saved JSON.
Without the new knobs behavior remains unchanged. Explicit crossfade can change
actual loudness: channel fades AND Mixxx crossfader curve both apply, and
earlier crossfader movement can attenuate a deck before the other begins.
A side-routed outgoing Echo tail may be attenuated by the crossfader.

Python verifies outgoing side BEFORE orientation changes, snapshots and
validates ordinary deck-side/center routing, then routes deck1 LEFT and deck2
RIGHT; custom/opposite routing refused. Native prepare verifies these actual
orientations, native clock schedules full travel and extends total horizon;
Python verifies incoming side before restoring original assignments. On
failure stop both before restoring, never assume a network outage was cleaned
up. No forced sync, source nudge, manual fader, or relaxation of 50ms limit.
The existing CENTER bypass remains for early lead when no crossfade is chosen.

Tests are fake-only and disconnected; no playback or human musical approval.
Original-source safety/headroom and 50ms remain strict; extra automation adds
control writes and may expose timing limits, not cure them. Previously
rejected historical synced overlaps are not silently enabled. No plan edits,
recording, version, commit or push. Read-only PDD intake
`/tmp/clawdj-crossfader-intent.json`; repository identity blocker remains.
