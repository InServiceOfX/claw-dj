# Scratch out of a mix using an eight-bar intro

[@deejaypryme on TikTok](https://www.tiktok.com/@deejaypryme/video/7711411588380642573)
· 39.109 seconds · analyzed 2026-11-28 from Ernest's download

The video shows two decks, their waveforms and the hands on the mixer and
platters. The public post page was inaccessible during review. The title and
all technique steps below come from the local video.

## Source and evidence

- Workspace archive: `Data/Public/tiktoks/deejaypryme-7711411588380642573/`
- Original: `deejaypryme-scratch-out-of-a-mix-7711411588380642573.mp4`
- Original SHA-256: `66cd18b8dbc0bebbb40df7d17ed68cb87d0205f8efcde58dc1b0967a4205c0bb`
- [Audio transcript and on-screen instruction timeline](transcript.md)

| Frame | Observation |
| --- | --- |
| [0:00.6](screenshots/000.6s.jpg), [0:04.5](screenshots/004.5s.jpg) | The right platter is worked under the title. The creator labels the new material an eight-bar intro. |
| [0:05.5](screenshots/005.5s.jpg) | “DROP IT ON THE ONE.” The right waveform is advancing. The instructional overlay follows the gesture. |
| [0:08.5](screenshots/008.5s.jpg), [0:10.5](screenshots/010.5s.jpg) | Let the new beat ride for four bars. |
| [0:11.5](screenshots/011.5s.jpg), [0:12.5](screenshots/012.5s.jpg), [0:13.0](screenshots/013.0s.jpg) | Spin the right deck back, baby scratch it back in, then drop it on the one again. The right waveform returns to its early cue region. |
| [0:14.5](screenshots/014.5s.jpg), [0:17.5](screenshots/017.5s.jpg), [0:20.5](screenshots/020.5s.jpg) | The creator calls for another four-bar ride and works around the channel controls. |
| [0:21.5](screenshots/021.5s.jpg), [0:23.5](screenshots/023.5s.jpg), [0:25.5](screenshots/025.5s.jpg) | “4 BARS TO SCRATCH.” Hands move to the left platter and fader while the right waveform advances through the back half of the intro. |
| [0:30.5](screenshots/030.5s.jpg), [0:33.5](screenshots/033.5s.jpg) | The right waveform has moved beyond bar 8. The left-deck scratch exit is followed by “ECHO OUT.” |

A useful reading is **preview → rewind → relaunch → scratch out**. The initial
four-bar preview lets listeners recognize the incoming beat. Relaunching its
eight-bar intro gives the blend a fresh count 1 and gives the outgoing scratch
a four-bar window at the end of that intro. Once the outgoing deck becomes a
scratch source, the incoming deck keeps the underlying rhythm going.

The 1.165-second recurrence in the 1.8–5.5 kHz amplitude envelope across the
ride windows is consistent with a two-beat backbeat cycle at about 103 BPM.
Four bars at that tempo take about 9.3 seconds, consistent with the waveform
bar progression. This is an estimate from the recorded mix. Cue identity,
signed deck shifts, exact fader cuts, echo settings and whether the echo
feeds only the left deck remain observational limits.

## Hip-hop and R&B transfer

This is the stronger first candidate for claw-dj. It gives the incoming
record's familiar drum intro room to register and lets the outgoing DJ phrase
answer rhythmically. Try it where the outgoing verse has already resolved and
the incoming recording has a verified eight-bar instrumental intro with no
early pickup. A short recognizable syllable or drum hit from the outgoing
record makes a better scratch source than an active verse. For smoother R&B,
try a single scratch answer in the reserved window with the rest left open.

1. Audition a plain, backbeat-matched eight-bar blend as the baseline. Use the
   exact recordings and verify the cue, the bar downbeat, and both snares.
2. Try the second-pass intro with its first four bars as the blend. Use the
   second four bars as the scratch window. Keep the incoming bed and its
   backbeat continuous. Finish the last outgoing jab ahead of the incoming
   pickup. Use gentle channel-fader ramps for the actual blend and reserve
   crossfader cuts for the scratch layer.
3. Add the first four-bar preview and reset in a separate pass. Re-cue the
   exact intro and relaunch against the continuing clock on beat 1. If the
   outgoing recording's remaining musical material cannot carry the reset
   cleanly, keep the second-pass entry by itself. Try an outgoing-only echo
   after the scratch is solid and the echo is explicitly requested.

In Mixxx, use the [live mini-experiment workflow](../../../LIVE_MINI_EXPERIMENTS.md)
and existing [cue and mixer controls](../../../MIXXX_CONTROL_SURFACE.md) with the
two original recordings. The Rust `spinback` gesture stops its deck. A controlled
re-cue and scheduled release must follow it before the deck can rejoin. Time
in alternating `scratch2` motion is local to the platter gesture while cue
release is timed from the stable playing deck. The existing `echo_out_exit`
helper performs a quick dry cut and can start the destination if passed
`to_deck`. An already-playing destination needs an audition of the outgoing
effect tail and routing without a second launch. Check excluded source ranges
on both normal play and the rewind, then compare whether the added preview and
scratches strengthen the seam while keeping the incoming vocal clear.
