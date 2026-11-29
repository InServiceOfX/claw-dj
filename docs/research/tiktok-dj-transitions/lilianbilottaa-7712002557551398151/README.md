# BPM ramping from 136 to 165 with a loop and instrumental cue

[@lilianbilottaa on TikTok](https://www.tiktok.com/@lilianbilottaa/video/7712002557551398151)
· 28.420 seconds · analyzed 2026-11-28 from Ernest's download

The supplied post caption promotes the account's DJ tips, mixing techniques and
transitions. The clip itself titles the move **BPM RAMPING** and labels the tempos
**136 → 165 BPM**. The public page was inaccessible during review, so the
caption comes from Ernest and the technical evidence comes from the MP4.

## Source and evidence

- Workspace archive: `Data/Public/tiktoks/lilianbilottaa-7712002557551398151/`
- Original: `lilianbilottaa-bpm-ramping-136-to-165-7712002557551398151.mp4`
- Original SHA-256: `cefeecc1eecf3a13b9537486f542228c09e0cfc5e48ebce766f1c2442d914d81`
- [Audio transcript and on-screen instruction timeline](transcript.md)

| Frame | Observation |
| --- | --- |
| [0:00.3](screenshots/000.3s.jpg) | Title, tempo endpoints and `TRANS 1/2` beside the controls. |
| [0:02.5](screenshots/002.5s.jpg) | Right side labeled `LOOP` and `INCREASE BPM`. |
| [0:04.5](screenshots/004.5s.jpg) | Left pads labeled `HOT CUE INSTRU` while the right-side ramp labels are still visible. |
| [0:06.5](screenshots/006.5s.jpg) | `FADER CUT` appears near the mixer. |
| [0:14.5](screenshots/014.5s.jpg) | `HOT CUE INSTRU` returns while `FADER CUT` is displayed. |
| [0:18.5](screenshots/018.5s.jpg) | Hands return to the center and right controls as the low end recedes. |
| [0:21.5](screenshots/021.5s.jpg), [0:22.5](screenshots/022.5s.jpg), [0:23.5](screenshots/023.5s.jpg) | `TRANS 1/2` and `LOOP` are visible again, with a smaller on-screen value changing from `1/2` to `1/4` and back. |

In 5 ms RMS windows of the 16 kHz mono audio, the opening pulse edges shrink
from roughly 0.22 seconds at 1.9–2.8s to 0.18 seconds at 4.4–4.9s. Under the
half-beat interpretation suggested by `TRANS 1/2`, that is consistent with the
displayed speed-up. Fits to low-frequency peak times yield about 165 BPM in
4.9–7.9s, 10.8–15.5s and 21.0–23.9s. The rhythmic burst near 21s is louder and
still near 165 BPM. The master audio establishes the pulse change and landing
tempo. The controller footage leaves the exact loop length, deck routing, FX
settings, ramp curve and cue quantization unresolved.

## Hip-hop and R&B transfer

Use a clean drum or instrumental loop to carry the tempo change, then give the
next track a clear beat-1 arrival at a stable tempo. Try it on an uptempo
hip-hop or dance-R&B seam after a finished vocal line. A first candidate is
**88 → 94 BPM** (+6.8%) on a four-bar drum passage, followed by at least 16
counts for the channel-fader handoff. The clip's +21.3% change and rhythmic
cuts are options for a showcase pass. The first comparison can omit the cuts,
so the tempo movement is the only new audible gesture. For a vocal-led or
swing-heavy pair, check the groove and the snare independently of the BPM
readout. Confirm half/double-time counting before assuming the tracks need a
ramp at all.

For Mixxx, reuse the [control surface](../../../MIXXX_CONTROL_SURFACE.md) and
[live mini-experiment workflow](../../../LIVE_MINI_EXPERIMENTS.md). Verify source
loop bounds and keylock, use the linked `rate_ratio` / `rate` controls with BPM
readback, and count loop wraps or use a separate monotonic beat count. A
looping deck's raw source position wraps, so a ramp driven directly by
`Live.automate` on that deck can reset its progress. Verify the incoming cue
and audible backbeat at the target tempo before opening its channel. Compare
the same pair and phrase landing with a steady-tempo handoff. Judge whether
the energy lift earns the audible speed change, whether the bass stays clean,
and whether the incoming voice enters without clipping a pickup. Check the
exact source exclusions and audition one seam before considering planner use.
