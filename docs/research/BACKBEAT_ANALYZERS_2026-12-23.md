# Backbeat parity: analyzers, DJ software and the literature (checked 2026-12-23)

**Status: outside research. It informed the 2026-12-23 backbeat work; it is not
a listening result.** Version and date facts come from PyPI metadata, the
GitHub API and repository files fetched that day by a research agent. "Measured
here" means a scratch environment on the M4 Pro Mac mini with synthetic
kick/snare loops only, so those runs show that a tool installs and how fast it
is, not how accurate it is on real records. Inference is marked as inference.

The question: the Mixxx beat grid gives beat times but not which beat is the
bar's "1". For each record, in the 20 to 40 seconds where a blend happens, are
the snares on the even or the odd grid beats? Only the beat index modulo 2
matters, so a tracker that calls beat 3 the downbeat does no harm. A one-beat
shift or a tempo-octave error does.

## Recommendation

Add **Beat This!** as a second opinion and **madmom's grid-given bar tracker**
as a third. Both installed and ran on this Mac under Python 3.14. No Mixxx
version stores downbeats or syncs by bar, so the parity decision has to stay in
our code.

## A. Comparison

| Analyzer | Maintained? | Python 3.12 to 3.14, macOS arm64 | Licence: code / weights | Downbeats? | Reported accuracy | Speed | Notes |
|---|---|---|---|---|---|---|---|
| **Beat This!** 1.1.0 (CPJKU) | Yes. PyPI 2026-04-14; last commit 2026-05-28 | Pure-Python wheel plus torch. Installed and ran here on 3.14; resolves on 3.12 and 3.13 | MIT / MIT per README, with a caveat on training-data rights | Yes, plus framewise logits | GTZAN downbeat F1 78.3, CMLt 67.3, AMLt 79.1; with DBN 77.4, 73.3, 87.8. Harmonix (8-fold) 90.7 | Measured here, 40 s clip: 0.35 s CPU, 0.11 s MPS. Four minutes: 1.5 s CPU | 78 MB, about 20 M parameters; `small0` is 8 MB. No tempo constraint; output can be non-periodic |
| **madmom** git main (0.17.dev0) | Barely. Last release 0.16.1 (2018); last commit 2024-08-25 | The PyPI release does not work on current Python. Git main built and ran here on 3.12, 3.13 and 3.14 | BSD / CC BY-NC-SA 4.0 | Yes, and it can take a given beat grid | GTZAN downbeat F 51.4 (per the BeatNet paper). With true beats given: 87.5% of 160 drum and bass songs (Vande Veire) | Measured here, 40 s: 2.0 s; grid-given 0.7 s | The DBN assumes constant meter; the tempo range can be pinned |
| Explore This! (ISMIR 2026) | New. Repo pushed 2026-11-16 | Research fork of Beat This!, no PyPI package. Not install-tested | MIT / MIT | Yes | GTZAN downbeat F1 77.4, CMLt 72.7, AMLt 86.2 | Not reported | Weights by cloud link and notebook |
| All-In-One (`allin1` 1.1.0) | Stale. PyPI 2023-10-10 | Open issues report NATTEN breakage. Not install-tested | MIT / not stated | Yes | Harmonix downbeat F1 .915 | 10 songs in 73 s on an RTX 4090 | Runs Demucs first; needs madmom from git |
| BeatNet 1.1.3 | Low. PyPI 2023-11-28 | Fails to resolve on 3.10 and 3.12 | CC BY 4.0 | Yes | GTZAN beat / downbeat F 80.6 / 54.1 offline | Not checked | Not viable here |
| Beat Transformer | Stale | Research code. Not tested | MIT | Yes | GTZAN downbeat F .714 | Not checked | Needs Spleeter demixing |
| Essentia | Yes | Wheels for cp39 to cp314 | AGPL-3.0 | **No.** Beats, tempo and `Meter` only | n/a | n/a | |
| aubio, librosa | aubio 0.4.9 (2019); librosa active | librosa fine | aubio GPL-3 | **No** | n/a | n/a | |

Drum transcription and separation:

- **ADTOF** labels kick, snare, toms, hi-hat and cymbals. The original is
  TensorFlow, licence CC BY-NC-SA 4.0. Overall F is 0.85 on its own set but
  0.65 on an electronic-music set, and the training data leans to metal and rock.
- **Omnizart**: "incompatible for ARM-based MacOS". **MT3** is Colab-only.
  **ADTLib** last released in 2018.
- **Demucs 4.1.0** (PyPI 2026-07-11): the original repo is archived and the
  author is "not actively working on Demucs anymore". `uvx demucs
  --two-stems=drums FILE` is documented and MPS is used automatically. Code is
  MIT; "The license of the weights is not clear".
- **demucs-mlx 1.6.1** (MIT) reports 1.05 s for 120 s of audio on an M4 Max, so
  a 40 s clip should take roughly 1 to 6 s (inference, not measured here).
- **LarsNet** splits a drum stem into kick, snare, toms, hi-hat and cymbals.
  Weights are CC BY-NC 4.0 and were trained on synthesized kits.

## B. Using the two recommended analyzers

### Beat This! as the second opinion

Verified command on this machine:

```sh
uvx --python 3.13 --from beat-this --with soundfile beat_this in.wav -o out.beats
```

Output is one line per beat, `time<TAB>beat number`, where 1 is the downbeat.

Documented Python usage (README):

```python
from beat_this.inference import File2Beats
file2beats = File2Beats(checkpoint_path="final0", device="cuda", dbn=False)
beats, downbeats = file2beats(audio_path)
```

README: "If you already have an audio tensor loaded, instead of `File2Beats`,
use `Audio2Beats` and pass the tensor and its sample rate. We also provide
`Audio2Frames` for framewise logits". Here `device="cpu"` and `device="mps"`
both worked.

Why it fits:

- It is independent of our drum-band evidence. It learned from the full mix,
  and its training data includes the Harmonix Set, which has "strong emphasis
  on Pop, EDM, and Hip-Hop".
- The only hip-hop figure found is for the online variant (Beat This! Live,
  November 2026): GTZAN hip-hop F1 95.7 beats and 85.6 downbeats.
- It processes 30 s chunks, which matches the blend window.

Suggested use (the agent's inference, not documented): do not use the
peak-picked downbeat list. Call `Audio2Frames`, sample the downbeat logit at
each Mixxx grid beat in the window, sum by grid index modulo 4, and keep the
margin as the confidence. A beat-1 versus beat-3 confusion is harmless. In the
same pass, compare its beat spacing with the grid spacing to detect a
double-time grid.

What can go wrong:

- **Audio loading.** With torchaudio 2.11.1, `torchaudio.load` raises
  "TorchCodec is required". Beat This! then falls back to soundfile only if it
  is installed. soundfile reads WAV, FLAC and MP3 but not M4A. Decoding
  ourselves and passing arrays avoids this.
- **Checkpoint host.** It returned 503 during October 2026. Download once and
  pass a local path as `checkpoint_path`.
- **Non-periodic output.** On a synthetic swung 72 BPM loop, `final0` returned
  36 downbeats for 48 beats; `small0` was clean.
- **Device.** The CLI picks CUDA or CPU only; MPS needs the Python API. CPU is
  fast enough.
- **Coverage.** Tempo cannot be pinned, and there is no published offline
  figure for hip-hop or R&B.
- **Licence.** A commercial-use question about the weights is still open
  upstream.

### madmom bar tracking on the Mixxx grid as the third opinion

Install that worked here:

```sh
uv pip install setuptools wheel cython numpy scipy mido
uv pip install --no-build-isolation "git+https://github.com/CPJKU/madmom"
```

Documented usage (docstrings):

```python
proc = RNNBarProcessor()
downbeat_prob = proc((audio_path, beats))   # beats = our grid times
DBNBarTrackingProcessor(beats_per_bar=[3, 4])(downbeat_prob)   # (time, beat number)
```

It answers our exact question: "Retrieve a downbeat activation function from a
signal and pre-determined beat positions". On synthetic loops it numbered beats
correctly whether the supplied grid began on beat 1, 2 or 4. The free-running
pair chose 180 BPM for a 90 BPM loop, so use the grid-given form.

Risks: the models are non-commercial; it is unreleased code that needs a C
compiler; the DBN assumes constant meter, so run it per window.

## C. DJ software and Mixxx

**Mixxx** (manual and engine source, branches 2.6 and main):

- `beatsync`: "Syncs the tempo and phase (depending on quantize) to that of the
  other track". Manual: "Sync Lock will only make sure the rate sliders are set
  correctly. If you also want to make sure your beats are perfectly in sync,
  turn on the QUANTIZE button."
- Phase is nearest-beat only. `getNearestPositionInPhase`: "We want our beat
  fraction to be identical to theirs."
- No bar data is stored. `beats.proto` holds only beat positions, BPM and
  `first_beat`. There is no downbeat, bar or time-signature control in 2.6 or
  main.
- Unmerged upstream work: PR #16491 (downbeat display anchored on
  `intro_start`), #16581 (bar markers, display only). Open issue #15740
  "Downbeat estimation" points at Beat This!.
- Changelog: 2.5.6 "Beats: fix rare off-by-one beat issue with quantize and
  sync" (PR #16086, merged 2026-03-04). A build older than that could slip one
  beat inside the engine.
- Consequence (inference): a parity fix is a one-beat `beatjump` on the
  incoming deck. Sync will hold it because it only compares beat fractions.

**Other software:**

- **Engine DJ 5.4.0** aligns bars: Sync Mode "Bar: ... the downbeats of each
  bar will be aligned".
- **djay** aligns bars optionally: "Choose 1 Beat for smaller adjustments, or 4
  Beats to align tracks by full bars."
- **rekordbox 7.2.18** marks "The first beat of bar" in red; the manual does
  not say Beat Sync aligns bars.
- **Traktor Pro 4**: "Traktor's playback is not automatically synchronized to
  the first downbeat of a bar (beat 1 of 4), you may have to correct this
  manually."
- **VirtualDJ**: the BPM editor's Downbeat control "Shifts the downbeat forward
  or backward by 1 beat".
- **DJ.Studio**: "Beat 1 may not be correctly identified as Beat 1, which can
  cause alignment issues"; the fix is "Set Downbeat".

So the industry norm is the same as ours: the software needs to be told where
the 1 is, and the better ones then sync by bar.

## D. Verification ideas from the literature

- **Kick on strong beats, snare on weak beats (Goto 2001).** Half-note level
  correct in 39 of 39 songs with drums.
- **Kick minus snare per beat, and pattern match per beat shift (AutoMashUpper,
  2014).** Build kick and snare onset functions after harmonic/percussive
  separation, add the kick and subtract the snare at each beat, and score every
  beat shift. For us (inference): correlate the two overlapped windows'
  patterns at lag 0 and at lag one beat, and flag the seam if lag one wins.
- **Sum weak per-beat votes (Vande Veire and De Bie 2018).** Per-beat accuracy
  was 75.4%; per-song accuracy 95.3% and 98.1%, by summing the votes. The intro
  and outro take the result by extrapolation, which is the documented answer to
  drumless intros.
- **Error split by beat position (Hockman et al. 2012).** Downbeat on beat 1 in
  74.7% of pieces, beat 2 in 2.3%, beat 3 in 5.8%, beat 4 in 2.0%. One-beat
  errors are rarer than half-bar errors but not negligible.
- **Drum separation first helps a little.** Beat Transformer GTZAN downbeat F
  .714 with demixing against .686 without.
- Mid-song flips stay hard: the best changing-meter downbeat score found is
  46.9. Check each blend window locally and compare it with the whole-song vote
  (inference).

## E. What could not be verified

- Real-music accuracy. Every run used synthetic loops. No source gives offline
  accuracy for hip-hop or R&B, or a one-beat versus two-beat split for modern
  neural trackers.
- Serato's support site returned 403.
- Not install-tested: All-In-One, Explore This!, Beat Transformer, ADTOF,
  Demucs, demucs-mlx.
- No paper was found reporting parity accuracy for "separate drums, then
  classify kick versus snare".

## Sources

- Mixxx: <https://manual.mixxx.org/2.6/en/chapters/appendix/mixxx_controls.html>,
  <https://manual.mixxx.org/2.6/en/chapters/djing_with_mixxx.html>,
  <https://github.com/mixxxdj/mixxx/blob/main/src/engine/controls/bpmcontrol.cpp>,
  <https://github.com/mixxxdj/mixxx/blob/main/src/proto/beats.proto>,
  <https://github.com/mixxxdj/mixxx/blob/main/CHANGELOG.md>,
  <https://github.com/mixxxdj/mixxx/pull/16581>,
  <https://github.com/mixxxdj/mixxx/pull/16491>,
  <https://github.com/mixxxdj/mixxx/issues/15740>
- Engine DJ 5.4.0 user guide:
  <https://cdn.inmusicbrands.com/engine/54/Engine%20DJ%20-%20User%20Guide%20-%20v5.4.0.pdf>
- djay: <https://help.algoriddim.com/topic/using-djay/how-does-sync-work>
- rekordbox 7.2.18 manual:
  <https://cdn.rekordbox.com/files/20260807093645/rekordbox7.2.18_manual_EN.pdf>
- Traktor Pro 4 manual:
  <https://native-instruments.com/fileadmin/ni_media/downloads/manuals/traktor/Traktor-Pro-4-Manual-English-170724.pdf>
- VirtualDJ: <https://www.virtualdj.com/manuals/virtualdj/editors/bpmeditor.html>
- DJ.Studio: <https://help.dj.studio/en/articles/8867579-fixing-beat-grid-issues>
- Goto 2001: <https://staff.aist.go.jp/m.goto/PAPER/JNMR2001goto.pdf>
- AutoMashUpper 2014: <https://staff.aist.go.jp/m.goto/PAPER/IEEETASLP201412davies.pdf>
- Vande Veire and De Bie 2018:
  <https://asmp-eurasipjournals.springeropen.com/articles/10.1186/s13636-018-0134-8>
- Hockman et al. 2012: <https://ismir2012.ismir.net/event/papers/169_ISMIR_2012.pdf>
- mir_eval beat metrics: <https://github.com/mir-evaluation/mir_eval/blob/main/mir_eval/beat.py>
- Beat Transformer: <https://arxiv.org/abs/2209.07140>; All-In-One:
  <https://arxiv.org/abs/2307.16425>; Explore This!: <https://arxiv.org/abs/2610.14817>
- Bittner et al. 2017: <https://archives.ismir.net/ismir2017/paper/000086.pdf>
