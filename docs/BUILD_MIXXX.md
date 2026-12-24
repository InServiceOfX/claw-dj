# Building the patched Mixxx fork (macOS + Linux)

The control API (`--control-api-port`, everything `hands/mixxx_control.py`
and `core-rust/clawdj/src/control_api.rs` talk to) lives on the `master`
branch of the fork at `repos/mixxxes/mixxx`
(`git@github.com:ernestyalumni/mixxx.git`). Stock Mixxx does NOT have this —
you must build this fork, not `brew install mixxx` / `apt install mixxx`. No
CMake flag gates it; it's compiled in whenever the binary exists, off unless
you pass `--control-api-port`.

Which commit has what (all are on `master`; the older `localhost-control-api`
branch stops at the third):

| Commit | Adds | Ping reply |
|---|---|---|
| `df2bb1851a` (July) | the control API itself | `pong` only |
| `2739b82945` (July) | macOS sandbox may listen on the port | |
| `694493d6fe` (Nov 23) | dedicated worker thread; combo 1 needs it | `timing_thread: dedicated`, `control_api_version: 2` |
| `0852e67f1a` (Nov 27) | `list`, `list_builtin_effects`, `select_builtin_effect`, safe deck count; the Rust client uses these | `owner_thread_deck_count: true` |

## Current state on this Mac (2026-12-24)

`/Applications/Mixxx.app` is the fork's `master` at `0852e67f1a`, built from a
clean configure on 2026-12-24 (`2.7-alpha-450-g0852e67f1a`, Qt 6.10.3). It
replaced the July build (`722eac1bce`, Qt 6.8.3), which answered a plain
`pong` and so could not run combo 1.

```bash
open -a Mixxx --args --control-api-port 9995
printf '{"op":"ping"}\n' | nc -w 2 127.0.0.1 9995
# {"control_api_version":2,"ok":true,"owner_thread_deck_count":true,"pong":true,"timing_thread":"dedicated"}
```

- **Same settings and library.** The app is sandboxed with the same bundle id
  (`org.mixxx.mixxx`), so it uses the same folder,
  `~/Library/Containers/org.mixxx.mixxx/Data/Library/Application Support/Mixxx`,
  and the saved access to the two music folders still works with a new ad-hoc
  signature. The database format (schema 40) and the decoders (Apple CoreAudio
  for mp3 and m4a) are the same as in the July build.
- **Tests on the build.** The fork's 6 control API tests and its 3 real-mixer
  runs driven by claw-dj's `mixxx_decks` example pass. Mixxx's own suite:
  1,313 pass. Not passing, all in upstream code the fork does not touch:
  4 controller-script timer tests; 1 first-sound test, which the older build
  fails with the same numbers; 1 QML start-up test that crashes the test
  program. Two more fail only when run after other tests and pass alone.
- **Checked on the installed app, silently.** All 506 controls that claw-dj
  names exist. 30 of 30 reloads parked on the cue. 18 of 18 judged blend
  starts landed on the planned beat, with the same readings as on the July
  app. Forced faults were repaired (6 of 6 and 3 of 3). One full pass through
  `run_plan`. Combo 1 ran to the end 4 times out of 4. **Nobody has listened
  to this build yet.**
- **Rollback.** The July app is kept as a zip, verified identical, in
  `Data/claw-dj-backups/mixxx-app-before-reinstall-2026-12-24/`. Settings and
  the library database from before the new app first ran are in
  `Data/claw-dj-backups/mixxx-settings-before-reinstall-2026-12-24/`. To go
  back: quit Mixxx, move `/Applications/Mixxx.app` aside,
  `ditto -x -k <zip> /Applications/`, start it. The settings need no restore:
  the new build did not change the database format.
- **Evidence** (logs, test output, the silent test scripts):
  `Data/claw-dj-reviews/mixxx-rebuild-2026-12-24/`.

### Quit Mixxx from its own menu, never from a script

A quit request from outside the app (`osascript ... quit`,
`NSRunningApplication.terminate`) ends Mixxx at once **without** its normal
shutdown: the log has no "Mixxx shutdown complete" line and `mixxx.cfg`,
`effects.xml` and `samplers.xml` are not written. Settings changed in that
session are lost. The July build and the new build both behave this way.
The library database is safe either way; it is written as it changes.
Mixxx > Quit (Cmd+Q) does the normal shutdown.

### Known differences from the July build

- Nine Apple Audio Unit effects (AUNetSend, AUNewPitch, AUParametricEQ,
  AUPitch, AUReverb2, AURogerBeep, AURoundTripAAC, AUSampleDelay,
  AUSoundIsolation) take longer than Mixxx's 2 second limit while the app
  starts, so they have no parameters. All nine are in the hidden effect list.
  claw-dj uses built-in effects only.
- Mixxx now warns in its log when a client uses an old control name
  (`[Master],num_decks`, `[Master],volume` and similar). The old names still
  work.

### Disk use that can be reclaimed

`buildenv/mixxx-deps-2.6-arm64-osx-rel-f46c645` (and its zip, 4 GB) and
`build-arm64-make` (4.2 GB) belong to the July and November builds and are no
longer needed. They were left in place.

## History: 2026-11-18 control timing build (superseded on 2026-12-24)

The current handoff requires ping `timing_thread:"dedicated"`, not merely an
open port. Fork's network/control thread owns sockets/proxies and gain/clock
operations; FX setters retain GUI ownership via high-priority events and reply
only after the owner-thread handler, not before application. Track loads are
asynchronous GUI operations. Native50ms and cue30ms remain strict.

This machine's cached build is `build-arm64-make`; dependencies already present.
CMake executable is currently absent, so the repair used offline cached
moc/compiler/archive/link recipes (helper `/tmp/clawdj-build-control-worker.py`,
log `/tmp/clawdj-mixxx-worker-build.txt`). No clean configure/download, no
replacement of `/Applications/Mixxx.app`. 27 Qt control/server tests passed.

Signed self-contained runtime: `repos/mixxxes/mixxx/build-arm64-make/stage/Mixxx.app`.
When no other Mixxx is running, open from workspace:

```bash
open -a "$PWD/repos/mixxxes/mixxx/build-arm64-make/stage/Mixxx.app" \
  --args --control-api-port 9995
```

Don't run a second instance or force-quit playing decks. Opening the old
`/Applications` app later will be refused by combo1 preflight. Current restart
is waiting at no-output startup dialog: saved AirPlay no longer in macOS device
inventory. Ask the operator which output to use; do not choose speakers/HDMI,
continue without outputs, or overwrite soundconfig silently. No music played.

Full details/evidence: [timing repair request](requirements/requests/2026-11-18-combo1-control-worker-timing.md).
Idle latency and synthetic tests are not active-playback/audible FX validation.

## macOS (arm64) — verified 2026-12-24 on this machine

Needs the Xcode command line tools, `cmake` and `ninja`
(`brew install cmake ninja`; 4.4.5 and 1.13.2 were used).

```bash
cd repos/mixxxes/mixxx
git checkout master                    # 0852e67f1a or later

export BUILDENV_RELEASE=1
source tools/macos_buildenv.sh setup   # only sets variables; cmake downloads the deps bundle
cmake -S . -B build-arm64-2.7 -G Ninja \
      -DCMAKE_TOOLCHAIN_FILE="$MIXXX_VCPKG_ROOT/scripts/buildsystems/vcpkg.cmake" \
      -DCMAKE_BUILD_TYPE=RelWithDebInfo \
      -DBULK=ON -DCOREAUDIO=ON -DHSS1394=ON -DMACOS_BUNDLE=ON -DMODPLUG=ON \
      -DQML=ON -DWAVPACK=ON \
      -DVCPKG_TARGET_TRIPLET=arm64-osx-min1100-release
      # first configure fetches mixxx-deps-2.7-arm64-osx-rel-ee6dc7fe (4.4 GB
      # unpacked) into buildenv/ and checks its SHA256; about 90 s
cmake --build build-arm64-2.7 --parallel 12   # 1,161 steps, about 3 min on the M4 Pro

# The fork's own tests. The second line needs claw-dj's example driver:
#   (cd ../../claw-dj/core-rust && cargo build --locked --offline -p clawdj --example mixxx_decks)
QT_QPA_PLATFORM=offscreen build-arm64-2.7/mixxx-test --gtest_filter='ControlApiServerTest.*'
MIXXX_RUST_MIXER_DRIVER="$PWD/../../claw-dj/core-rust/target/debug/examples/mixxx_decks" \
  QT_QPA_PLATFORM=offscreen build-arm64-2.7/mixxx-test \
  --gtest_filter='ControlApiServerTest.*:DeckCounts/RustMixerTest.*'   # 9 pass, none skipped

# The build-tree Mixxx.app is NOT self-contained — bundle and sign it:
cmake --install build-arm64-2.7 --prefix "$PWD/build-arm64-2.7/stage"   # -> build-arm64-2.7/stage/Mixxx.app
codesign --verify --deep --strict build-arm64-2.7/stage/Mixxx.app
```

Do not run the staged binary just to ask its version: `Mixxx --version` reads
the real settings folder on the way. The version is in the first lines of
`mixxx.log` after a normal start.

The earlier recipe (July, `build-arm64-make`, deps 2.6) is in git history.

**Do NOT run `tools/macos_release_buildenv.sh` directly** — it's CI-only
and exits immediately. Use `macos_buildenv.sh setup` with
`BUILDENV_RELEASE=1` set instead, as above.

**Gotcha that cost real time (fixed in the fork, commit `722eac1bce`):**
macOS bundles from `cmake --install` are App-Sandboxed. Without
`com.apple.security.network.server` in the entitlements, the control
API's `listen()` fails with a silent "Unknown error" (EPERM) even though
`--control-api-port` parses fine — the port just never opens. Already
fixed in `packaging/macos/Mixxx.entitlements` on this fork; if building
from a checkout that predates that commit, add the key yourself and
re-sign:

```bash
codesign --force -s - --entitlements packaging/macos/Mixxx.entitlements \
  path/to/Mixxx.app
```

This produces an **ad-hoc-signed, unnotarized** app — fine for yourself,
but anyone else downloading it will hit Gatekeeper ("Mixxx can't be
opened because it is from an unidentified developer"). Workaround for
recipients: right-click → Open (not double-click) the first time, or
`xattr -cr Mixxx.app` to strip the quarantine flag. Real notarization
needs an Apple Developer account ($99/yr) — not set up here.

Install as the default app and launch with the control API. Quit Mixxx from
its own menu first (see "Quit Mixxx from its own menu" above), and check that
no deck is playing and nothing is streaming.

```bash
LSR=/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister
ditto -c -k --sequesterRsrc --keepParent /Applications/Mixxx.app ~/Mixxx-previous.app.zip   # rollback copy
rm -rf /Applications/Mixxx.app
ditto build-arm64-2.7/stage/Mixxx.app /Applications/Mixxx.app
codesign --verify --deep --strict /Applications/Mixxx.app
"$LSR" -f /Applications/Mixxx.app                     # make macOS and Spotlight pick this copy
"$LSR" -u "$PWD/build-arm64-2.7/stage/Mixxx.app"      # forget the staging copy
open -a Mixxx --args --control-api-port 9995
```

Copy the settings folder's `mixxx.cfg`, `mixxxdb.sqlite`, `effects.xml`,
`soundconfig.xml`, `sandbox.cfg` and `samplers.xml` somewhere safe before the
first start of a new build. The saved speaker must be connected, or Mixxx
stops at its "no output device" dialog; ask Ernest which output to use rather
than choosing one.

## Linux — NOT yet independently re-verified on this exact fork checkout

Reconstructed from the fork's own CI recipe (`.github/workflows/build.yml`,
Ubuntu job) and `tools/debian_buildenv.sh` — high confidence since it's
the fork's own tested CI config, but treat the first run as unverified
until it's actually been done end-to-end here. A prior Linux box did
build this successfully in a `BuildGcc/` directory (see `docs/HANDOFF.md`
/ `docs/QUICK_MIX_DEMO.md`), but the exact commands used there weren't
recorded — use the CI-derived recipe below instead of guessing at that
history.

```bash
cd repos/mixxxes/mixxx
git checkout master                    # since 2026-11-27 the full control API is on master

./tools/debian_buildenv.sh setup       # apt-installs Qt6/build deps (Debian/Ubuntu + derivatives)
mkdir BuildGcc && cd BuildGcc
cmake -DCMAKE_BUILD_TYPE=RelWithDebInfo \
      -DQT6=ON -DQML=ON -DBULK=ON -DFFMPEG=ON -DLOCALECOMPARE=ON \
      -DMAD=ON -DMODPLUG=ON -DWAVPACK=ON -DINSTALL_USER_UDEV_RULES=OFF ..
make -j$(nproc)
```

**Known OOM gotcha (HANDOFF.md, hit on a 16-core/15GiB machine):** RelWithDebInfo
link jobs can OOM-freeze the machine at high `-j`. If the build stalls or
the machine hangs, use `nice -n19 make -j4` instead of a high parallelism
count, especially on <16 GiB RAM.

Run it:
```bash
./mixxx --developer --controller-debug --control-api-port 9995
# log should show: [clawdj] init: clawdj mapping loaded
```

**Portability note:** unlike the macOS bundle, this Linux build links
against system Qt6/libs — the binary is NOT portable across distros or
even Ubuntu versions without matching library versions. Building a truly
portable artifact (AppImage) is not currently set up; see "Prebuilt
binaries" below for what that means for distribution.

## Prebuilt binaries on GitHub — feasible, worth doing, with caveats

**macOS: yes, straightforwardly.** `cmake --install`'s bundle is
self-contained (`fixup_bundle` copies in its Qt/dependency libs), so
zipping `stage/Mixxx.app` and attaching it to a **GitHub Release** (not a
regular repo file — Release assets support up to 2 GB, well over our
~184 MB bundle, and don't bloat the git history the way committing a
binary would) works for anyone on arm64 macOS. They still hit the
Gatekeeper friction above — document the `xattr -cr` workaround
prominently in the release notes, since that's the single biggest
"why won't this open" support question you'll get.

**Linux: partial.** A `.deb` built by the CI recipe above only installs
cleanly on the *same* Ubuntu/Debian version+arch it was built on — not a
universal Linux binary. Real portability would need an AppImage build
(Mixxx upstream doesn't currently produce one either, per the CI
matrix). For now, either (a) publish per-distro `.deb`s and accept the
narrower audience, or (b) just document the build-from-source steps above
as the Linux path and only ship a macOS prebuilt binary. (a)+the source
docs together is the pragmatic move — most Linux users building
open-source audio tools are comfortable compiling anyway.

**GPL compliance:** Mixxx is GPLv2. Redistributing binaries requires
source availability — trivially satisfied here since the fork's source
*is* the public GitHub repo the Release lives under. No extra written
offer needed as long as the Release links back to the exact commit/tag
that produced the binary.

**Practical setup:** tag a release (`git tag v0.1-clawdj-macos && git push
--tags`), zip `stage/Mixxx.app`, attach via `gh release create v0.1-clawdj-macos
Mixxx-macos-arm64.zip --notes "..."` (or the GitHub web UI), and note the
exact source commit hash in the release body so it's reproducible.
