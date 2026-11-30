# TikTok DJ-transition research

Each ingest records the source, a timestamped transcript or audio timeline,
representative screenshots, and a candidate application. The original three
are from 2026-10-30. Two more were analyzed from Ernest's local downloads on
2026-11-28. Raw videos, audio extracts and unreviewed ASR are in the workspace
media archive. The notes reference the
[transition playbook](../../DJ_TRANSITIONS_PLAYBOOK.md) and
[Mixxx control surface](../../MIXXX_CONTROL_SURFACE.md).

| Video | Technique | Closest claw-dj concept | Proposed addition |
|---|---|---|---|
| [tayxsounds-7701063954830839053](tayxsounds-7701063954830839053/README.md) | **Drop swap / drop switch**: blend in during the build, then swap MID and LOW EQs so the incoming drop lands where the outgoing drop would | `entry_style=beat_drop`, `bass_swap`, the playbook's "drop-to-drop" gap | `drop_swap` technique: cue = `D_in - N bars`, start at `D_out - N bars`, LOW killed / MID at about 10 o'clock / volume 50% -> volume up -> MID swap -> LOW swap -> outgoing down at the drop |
| [lilianbilottaa-7682170614508965128](lilianbilottaa-7682170614508965128/README.md) | **Crossfader rhythm on a 1-beat acapella loop with reverb** | `transformer_cut` flourish | `loop_chop_rhythm` flourish: `beatloop_1` under `slip_enabled`, reserved Reverb slot, patterned crossfader cuts for 1-2 bars before a phrase boundary |
| [djaystayhigh-7692047131015777550](djaystayhigh-7692047131015777550/README.md) | **5-level scratch drill**: baby scratch, catch and drop, hot-cue scratch, crossfader (forward) scratch, speed up; "every release lands on the beat" | `scratch2` brakes and spinbacks, hotcue juggling, `snare_align` timing discipline | Grid-quantized *release* scheduling for scratch gestures; a "catch-and-drop" entry; a graded scratch test ladder for the Rust hands |
| [lilianbilottaa-7712002557551398151](lilianbilottaa-7712002557551398151/README.md) | **BPM ramping**: speed a looped, rhythmically gated source from 136 to 165 BPM and bring in an instrumental cue | Bridge tempo, loops and `transformer_cut` | Test a smaller tempo ramp on a clean drum bed, then land at a stable BPM with a verified beat-1 cue and backbeat. |
| [deejaypryme-7711411588380642573](deejaypryme-7711411588380642573/README.md) | **Scratch out of a mix**: preview the incoming intro for four bars, rewind and re-drop, then ride four bars and use the next four for outgoing scratches | Phrase alignment, spinback, and an optional echo-out | Audition a verified eight-bar intro, with a four-bar blend and a four-bar scratch window. Add the preview/reset in a separate pass. |

## Related track selection research

[Liora's three track-digging websites](itslioramusic-7707375157072973087/README.md)
covers seed similarity, harmonic filters and discovery by vibe. The workflow
uses those results to shortlist candidates for a specific transition slot.

## Complementary evidence

The original three videos also have [caption-backed notes and media hashes](../tiktok/README.md) from `docs/tiktok-learning-intake`. Preserve both research passes; they are not six distinct sources. Each pass states its own transcription and visual-inspection limits. No implementation or human audition is implied by combining them.

Lessons from the original batch:

1. **Timing is defined by where the sound lands, not where the gesture
   starts:** drops land on drops, scratch releases land on beats. Schedule
   the landing point in the hands engine.
2. **Phrasing first:** every technique begins N bars (a phrase multiple)
   before the target moment. This is the existing `phrase_beats=32` math.
3. **Gradual EQ trades beat instant kills:** the drop swap trades MID, then
   LOW, over the build, which supports turning `bass_swap` into a ramp.
4. **Flourishes stay sparing:** loop chops and scratches are showcase moves.
   They stay under `flourish_every` and `no_flourish`, and never become an
   abrupt song ending.

October method: yt-dlp, faster-whisper `small`, transcript cue points plus ffmpeg
scene detection, frames reviewed by eye (OCR was unavailable). Marketing and
short-form videos from the same batch are in the private Monoclaw repo
(`docs/shortform/tiktok/`).

## Reuse this workflow for the next clip

1. Archive the original by creator and video ID in `Data/Public/tiktoks/`.
   Record its hash and duration. Preserve the supplied post caption when the
   public page is unavailable.
2. Extract a local PCM WAV and run timestamped ASR. Save raw output beside
   the MP4. For a performance with music or low-confidence words, annotate
   audible events by time and transcribe the instructional overlays.
3. Sample full frames around the action. Check the overlays against the hands
   and the waveforms. Use signal timing to test tempo or pulse changes where
   the clip supports it. Record which details still depend on inference.
4. Version the screenshots, transcript notes and technique analysis here.
   Identify one transferable beat or phrase decision, map it to existing
   Mixxx controls, and write a one-seam comparison with a clear musical
   success criterion. Use the [mini-experiment process](../../LIVE_MINI_EXPERIMENTS.md)
   when a candidate reaches audition.
