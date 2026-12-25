# One song's voice over the next song's beat ("Without Me" over "Billie Jean")

[@offtherackjack on TikTok](https://www.tiktok.com/@offtherackjack/video/7705847682903919904)
· 24.98 seconds · posted 2026-11-08 · analyzed 2026-12-24

Caption: "Without Me X Billie Jean 🎧". The clip shows both waveforms with bar
numbers, so the timing below is read off the screen and checked against the
sound.

## Source and evidence

- Workspace archive: `Data/Public/Videos/TikTok/offtherackjack_7705847682903919904_without-me-vocal-over-billie-jean.mp4`
- SHA-256: `714541053d3bf6e26079fae58d3f46f411bd3eeb0cc3d24b957fa3130e171464`
- [Timeline](transcript.md)

| Frame | Observation |
| --- | --- |
| [0:03.4](screenshots/003.4s.jpg) | Both songs loaded. "Without Me" plays at about its bar 48, "Billie Jean" waits before its bar 1. |
| [0:09.0](screenshots/009.0s.jpg) | Two cue points, one on each song, sit on the same line: bar 49 and bar 7. The outgoing waveform is still in full colour. |
| [0:11.0](screenshots/011.0s.jpg) | The outgoing waveform is thin and green: only the voice is left. "Billie Jean" carries the drums and the bass line. |
| [0:17.5](screenshots/017.5s.jpg), [0:19.5](screenshots/019.5s.jpg) | Left hand on the outgoing channel and its effect, right hand on the other effect control. The next cue points are bar 57 and bar 15. |
| [0:21.5](screenshots/021.5s.jpg) | Hands off. "Billie Jean" is alone as its own singer comes in. |

What happens, counted in bars of about 2 seconds (117.5 BPM):

1. "Billie Jean" comes in under the whole of "Without Me" at its bar 7 and runs
   there for **3 bars**.
2. One stem pad takes the drums, the bass and the music out of "Without Me". The
   low end drops by about 6 dB at 11 s and is back by 13 to 14 s, now from the
   other song. Eminem's voice rides alone for **5 bars**.
3. An effect and the fader take the voice out at bar 15, exactly where Michael
   Jackson starts to sing.

So the whole move is 8 bars, and two voices never sing at once.

## Hip-hop and R&B transfer

This is the most useful clip of the six, and it fits a hip-hop set better than
the set it was made for: a rapper's verse over the next record's loop is what a
blend tape does. Three things make it work, and all three can be checked before
anyone listens:

- the next song has 8 or more bars **without its own voice** at its start;
- the snares of the two songs fall together (`brain.backbeat_check`);
- the keys fit, because the voice now sings over the other song's music.

claw-dj can already separate a song (`brain.stem_separation`) and Mixxx gives
every part of a stem file its own volume, so no change to Mixxx is needed. See
[the build notes](../../../requirements/requests/2026-12-25-voice-over-the-next-beat.md).
