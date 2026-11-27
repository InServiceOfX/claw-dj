# Phil Harris — 16-bar EQ blending

**Status: parsed research reference, not a newly implemented mix policy.**

## Source and archive

- Creator: @djphilharris
- Source: https://www.tiktok.com/@djphilharris/video/7683561103367867670
- Original supplied file: `Download.mp4`, renamed without re-encoding to
  `djphilharris_7683561103367867670_eq-blending_16-bar-bass-swap.mp4`.
- Workspace video directory: `Data/Public/Videos/TikTok/`.
- Local archive/viewer: `Data/Public/Videos/TikTok/djphilharris_7683561103367867670_analysis/index.html`.
- Duration: 151.185011s; 576×1024, 30fps.
- Source SHA-256: `1c101835e5d5ed1599f25dbf4ad752e5fb3e32ec519b9e80f2228b7e5795aa53`.
- Timestamped `transcript.txt`, `.srt`, `.json` with word times; local cached
  mlx-whisper 0.4.3 / whisper-small-mlx, English, previous-text conditioning off.
  No upload or network inference. ASR is not human listening approval.
- `source.json` records individual frame hashes, sampling and source provenance.
  `build_archive.py` rebuilds clusters/contact sheets from the source and ASR.
- Media/screenshots remain outside the checkout; this portable research note
  preserves the interpretation and transcript in the repo.

## What he teaches

Assuming 4/4, aligned musical phrases and equal effective tempo:

1. Over the first **8 bars / 32 beats**, incoming bass is cut, its volume rises
   slowly to about “50%,” and outgoing highs may be reduced to avoid competing
   hats. The 50% reference is a fader position, NOT a calibrated loudness ratio.
2. On the **first beat of bar 9** (32 beats after the start), swap the bass:
   incoming lows return; outgoing lows are removed.
3. Through bars **9–16**, progressively remove outgoing mids/highs.
4. At the end of bar 16, remove the outgoing track; reset its EQ for reuse only
   once it is inaudible.

This is one EQ-blending recipe, not another set of the previous three combos.
It does not itself establish beat/backbeat alignment or vocal phrase compatibility.
The spoken “pretty perfect beat match every single time” is the creator's claim,
not our verified acceptance standard.

## Demonstration clusters

| Cluster | Sampling window | Focus |
|---|---|---|
| 01-bass-cut-fader-in | 35–40s + 30s context | first-half bass-cut/fader instruction |
| 02-outgoing-highs | 56–68s + 52s context | optional outgoing high reduction |
| 03-bar-nine-bass-swap | 78–88s + 72s context | bar-9 bass swap diagram/count and controls |
| 04-mids-highs-out | 99–107s + 94s context | physical mid/high knob removal |
| 05-exit-reset | 126–139s + 120s context | outgoing channel removal / EQ reset |

**106 full-resolution frames**, every 0.5s inside windows plus context; five
labeled contact sheets in the viewer. Overview and one full-resolution frame
from every cluster inspected (37,60,83,104,131s). Full original decoded through
ffmpeg without errors. These are instructional actions/diagrams, not a complete
audible two-song performance demonstrating universal success. No source audio
quality or musical result inferred from visual inspection.

## Genre claim: hypothesis, not verdict

Ernest supplied this comment attributed to **asplsn0**:

> This only works mostly for house music. Rnb and hiphop is a different for all u newcomers

The comment was supplied in chat, not independently retrieved. Neither the
comment nor the tutorial establishes a categorical genre rule. Plausible things
to test: longer house intros/outros vs vocal-heavy R&B, changing kick/bass
arrangements, harmonic/vocal clashes, half/double-time BPM labeling, and less
regular/live-drum phrases. A 16-bar overlap at 90 BPM is about 42.7 seconds;
it may be far too much vocal overlap on a particular recording.

A future EQ experiment should compare the same approved pairing with:
- normal gentle fader blend;
- the literal 32+32-beat tutorial recipe;
- a shorter *musical* overlap only if source phrases and gentle fader policy
  allow it (never simply accelerate a channel fader);
- selective bass-only/high-only variations, one variable per trial.

Measure timing/levels/overlap separately from Ernest's listening verdict.
Do not automatically cut vocals at bar16, wipe out musical mids, bypass source
restrictions or treat an EQ swap as proof that the snares align. Reset outgoing
EQ only when that channel is inaudible. Preserve all existing approved seams.

**This pass parses this new reference only.** Implementation concerns the
[previous three combos](PHIL_HARRIS_THREE_COMBOS.md); see
[their experiment guide](../EXPERIMENTAL_FX_COMBOS.md).

## Timestamped machine transcript

Unaltered ASR wording below; “base” is the machine's spelling for spoken bass.

```text
Machine transcript: local mlx-whisper, whisper-small-mlx. Not human listening approval.

[000.00–004.08] Okay, one of the most critical skills you need to learn as a new DJ is exactly what you do
[004.08–008.44] with your frequencies as you're blending from one track to the next.
[008.82–013.76] So when you first start DJing, the thing you're going to be doing is beat matching, where
[013.76–017.86] you are lined two beats at the same time and you mix from one track to the next.
[018.16–023.56] You will typically be doing this, the intro lined up over the outro playing at the same
[023.56–024.10] BPM.
[024.44–028.02] And this will happen typically over 16 bars.
[028.02–034.86] So I want you to think of it for your timeline being from here to here now in the first eight bars
[034.86–039.74] What you're gonna be focusing on is cutting the base so no base like this
[040.26–045.64] Then you're gonna be bringing the volume up. That's the main thing you're gonna do here to here
[045.64–051.64] We're gonna bring it to about 50% and we're just gonna bring that up very slowly over those eight bars
[051.64–055.10] As you're doing it, it's not the most critical thing
[055.10–060.98] but you can begin to cut the highs from the track that you're bringing it in over because
[060.98–062.78] you're going to be bringing in all the high hats here.
[062.96–067.14] Then you may not want the high hats clashing on both so you can take away some of the highs
[067.14–068.76] which will stop the high hats clashing.
[069.86–070.70] That'll happen there.
[071.18–077.18] Now, at the point of the end of the eighth bar, so essentially the beginning of the ninth
[077.18–081.00] bar, so you're going to go eight, two, three, four, bang.
[081.12–084.14] And on this phrase here, you're going to swap the bass.
[084.14–093.92] So you go 8, 2, 3, 4, bang. That happens at ninth bar. Now for the second half of the
[093.92–099.24] beatmatch, so from here to here, all we're doing is slowly removing the mids and the
[099.24–102.72] highs. So we're going to come to here and we're going to slowly just take these away.
[102.98–107.24] That little way, that bit away, that bit away, that bit away. Now as you get better at this,
[107.32–110.90] you might think, oh I need to cut the highs a bit more because the high hats might be
[110.90–114.60] clashing or maybe there's something going on in the mids, it sounds a bit clashing,
[114.86–119.66] but even if you don't really know what you're doing, you just take these away slowly, bit by bit,
[119.90–127.54] over these remaining eight bars, and then at the end of the 16th bar, 16, 2, 3, 4, bang, cut.
[128.12–134.44] This track is in full, this one's gone, and then of course just jump in and put all of these back
[134.44–139.90] to where they were, ready for the next beat match. If you follow this, you're going to have a pretty
[139.90–145.40] perfect beat match every single time. Hopefully this helps. Follow for daily
[145.40–146.34] DJ tricks and tips.

```
