# Repair combo1 transport timing, not its music

## Human intent / reproduction

Ernest asks to fix repeated transition3 failures using:

```bash
.venv/bin/python -m hands.audition_transition \
  --plan experiment-christina-milian-cool-dre-say-i-etc \
  --transition 3 --lead-bars 2 --tail-bars 2 \
  --fx-wet .7 --incoming-lead-beats 4 --incoming-fade-beats 44
```

Supplied failures include 56–86ms late volume/HPF acknowledgements, predominantly
request RTT, and `[Channel1]: source-clock read too slow for a 30 ms start check`.
Child failure is propagated as `Combo1 source-anchored scheduler exited 1; no
legacy fallback`. Do not mask this with a longer deadline, a new epoch, retries,
less effect, different source/cue/tempo, or a long full-plan playback.

Keep 50ms native deadline and 30ms cue/source-clock verification unchanged.
Preserve preview-only overrides, gentle16+beat fades, callout/unrelated events,
source restrictions, exact effect identities and verified cleanup. No recording,
rendering, source/global-library/grid changes, plan versions, commits or pushes.
No assistant music audition in this pass. .65 liked/.70 acceptable remains
passage-specific; positive-lead and full44beat-ramp musical approval not inferred.

## Evidence and backend change

Before patch, 240 read-only volume queries at20Hz, all4 decks/AutoDJ stopped:
median5.016ms, max73.805ms, one>50ms (`/tmp/clawdj-timing-before.json`). Thus a
stall is reproducible without stronger FX, song playback or many concurrent
writes. Original server executes TCP callbacks in the GUI event loop.

Mixxx fork `repos/mixxxes/mixxx`, branch `localhost-control-api`:
- `src/network/controlapiserver.{h,cpp}`: GUI facade + dedicated QThread worker.
  TCP server, accepted sockets and subscription proxies created/deleted on worker.
  ping/get/gain/control-atomic writes/subscriptions bypass GUI event processing.
  Accepted sockets use LowDelayOption and flush replies. Ping exposes runtime
  `control_api_version:2`, `timing_thread:"dedicated"`.
- FX setters retain the GUI-owned effects-message-pipe single producer. Dispatch
  them as high-priority GUI events, ACK only AFTER that handler has applied the
  control. Never acknowledge an unapplied queued effect update to evade50ms.
  This does not prove the audio engine consumed an FX message or an audible tail.
  A long in-progress GUI handler can still exceed50ms and must still abort.
- Track loads remain GUI-thread PlayerManager operations with asynchronous
  replies; pending GUI work does not block other clients or shutdown. Optional
  request IDs retained; same-socket pipelined replies cannot overtake a pending
  load/FX request. Disconnected clients/pending subscriptions are removed safely.
- `src/coreservices.cpp` explicitly destroys/joins server before PlayerManager,
  effect/control/settings teardown. Worker never waits synchronously on GUI.
- Qt tests cover blocked-GUI direct controls/subscriptions, pending load isolation
  and shutdown, per-connection ordering, load correlation ID, and **no early FX
  ACK** while its GUI handler is blocked.

Python `MixxxControl.capabilities()` returns runtime ping metadata. Handoff
session refuses old/missing worker identity before writes; native CLI repeats
this guard in BOTH live paths before preparation/writes. Dry-run stays offline.
CLI prints expected RuntimeError diagnostics/cleanup-attempted warning without
traceback or false `done`; native key/time/RTT errors are still emitted. This is
error presentation, not a replacement for the backend timing repair.

## Validation, with no music playback

- Offline cached-build incremental moc/compile/archive/relink for changed Mixxx
  sources and test. CMake executable currently missing; no new configure, full
  clean build, dependency download, or /Applications replacement was performed.
  Helper/log: `/tmp/clawdj-build-control-worker.py`,
  `/tmp/clawdj-mixxx-worker-build.txt`.
- 27 Qt control/server tests passed, including4 new server tests:
  `/tmp/clawdj-worker-controls-tests.txt`.
- 263 focused Python tests passed: `/tmp/clawdj-worker-python-tests.txt`.
  Rust workspace tests, fmt, clippy -Dwarnings, release rebuild passed. Actual
  CLI mock-server test refuses old API in both live modes with zero control
  access/writes: `clawdj-cli/tests/control_api_capability.rs`.
- Four scoped strict prompt lints and both repo diff-checks passed. Reproduction
  and full-plan disconnected --port1 dry-runs passed:
  `/tmp/clawdj-worker-{repro,full}-dry.txt`.
- Initial dedicated-worker runtime,240 samples EACH at20Hz, all decks stopped:
  GET median0.335ms/max5.087ms; same-value SET median0.337ms/max1.110ms;
  neither had>50ms. `/tmp/clawdj-timing-after-worker.json`.
  These are idle/early-worker diagnostics, NOT a final active-playback pass.
- One no-playback FX session preflight failed Echo UI identity during incomplete
  startup; native-clear restoration reported. Did not retry until a pass. The
  main mixer was not ready because startup was waiting on audio configuration.
  No identity guard bypass or `loaded=1`-only proof was substituted.

## Runtime deployment / remaining blocker

After stopped-deck/AutoDJ checks, gracefully closed original app, staged and
ad-hoc-signed rebuilt executable in:

`repos/mixxxes/mixxx/build-arm64-make/stage/Mixxx.app`

`codesign --verify --deep --strict` passed. `/Applications/Mixxx.app` is untouched
and still the OLD server; opening it later must be refused for this handoff.
Final worker build opened with --control-api-port9995. Later rebuild staging
used the startup dialog's explicit Exit, not a forced kill or audio reconfigure.

Restart exposed saved `soundconfig.xml` output **AirPlay** absent from current
macOS device inventory (Mac mini Speakers and U27P4K/HDMI only). Mixxx is waiting
at its no-output startup dialog. Asked human which output; do NOT silently
select speakers/monitor or persist an empty audio configuration. Existing saved
soundconfig was not edited. All4 decks stopped, no audition launched. The
output must be resolved and completed startup/actual Echo identity checked
before an intentionally requested short active-playback validation. Timing is
improved at transport level, NOT yet certified for real music or whole set.

Full plan SHA256 remains
`c277a249dae8fa0e8bc03cfc87df6877f7966cc036b7cf86fc18d8b3f2b295b1`.
Wet.50/lead0/fade16 defaults, beat-ready cue19.445578s, outgoing anchors and
callout unchanged. No source replacements, notes/grid changes or plan copies.

## PDD ownership / limitation

Read workspace and Monoclaw playbooks; read-only intent intake at
`/tmp/clawdj-timing-fix-intent.json`. Existing core handoff / Python handoff,
control client and audition prompts updated with tests and adapters. Mixxx
backend is an external fork dependency. No implicit ownership migration or
semantic-sync certification: missing baseline `.pdd/repository-id` blocker stays.
